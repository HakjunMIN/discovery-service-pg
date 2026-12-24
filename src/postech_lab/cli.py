import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
from azure.core.exceptions import AzureError

from . import agents, geometry_runs, knowledge, runs
from .analysis import analyze_output, write_report
from .auth import AuthenticationError, token_provider
from .config import load_config
from .connection import configure_copilot, discover_environment
from .contracts import AnalysisResult, RunReceipt, ValidationIssue, WorkshopConfig
from .discovery import DiscoveryClient, request_digest, validate_receipt
from .experiments import build_worker_bundle, load_spec
from .mcp import McpError


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="GitHub Copilot + Azure Discovery 실습")
    commands = parser.add_subparsers(dest="command", required=True)

    def common(command: argparse.ArgumentParser, *, writes: bool = False) -> None:
        command.add_argument("--config", type=Path, required=True)
        command.add_argument("--json", action="store_true", help="구조화된 JSON 출력")
        if writes:
            command.add_argument(
                "--execute", action="store_true", help="명시적 승인 후 변경·과금 요청"
            )

    common(commands.add_parser("setup"))
    doctor = commands.add_parser("doctor")
    common(doctor)
    doctor.add_argument("--agent", help="목록 대신 기존 에이전트 한 개의 metadata만 조회")
    for name in ("plan", "run"):
        command = commands.add_parser(name)
        common(command, writes=name == "run")
        command.add_argument("--spec", type=Path, required=True)
        command.add_argument("--initial-state", type=Path)
        command.add_argument("--output", type=Path)
    for name in ("status", "cancel", "fetch", "analyze"):
        command = commands.add_parser(name)
        common(command, writes=name == "cancel")
        command.add_argument("--run-dir", type=Path, required=True)
        if name == "analyze":
            command.add_argument("--output", type=Path)
    kb = commands.add_parser("knowledge").add_subparsers(dest="action", required=True)
    prepare = kb.add_parser("prepare", help="전용 KB 등록만 수행, 인덱싱·검색 제외")
    common(prepare, writes=True)
    prepare.add_argument("--journal", type=Path)
    query = kb.add_parser("query")
    common(query, writes=True)
    query.add_argument("--question", required=True)
    query.add_argument("--journal", type=Path)
    engine = commands.add_parser("engine").add_subparsers(dest="action", required=True)
    for name in ("create", "start", "status", "stop", "fetch"):
        command = engine.add_parser(name)
        common(command, writes=name not in {"status", "fetch"})
        command.add_argument("--name", required=True, help="공유 세션(Investigation) 이름")
        command.add_argument("--journal", type=Path)
        if name in {"create", "fetch"}:
            command.add_argument("--inputs", type=Path, required=True)
        if name == "fetch":
            command.add_argument("--asset-id", required=True)
            command.add_argument("--output", type=Path, required=True)
    shapes = commands.add_parser("geometry").add_subparsers(dest="action", required=True)
    for name in ("plan", "run", "fetch", "verify", "bench"):
        command = shapes.add_parser(name)
        if name in {"plan", "run", "fetch"}:
            common(command, writes=name == "run")
        else:
            command.add_argument("--json", action="store_true", help="구조화된 JSON 출력")
        if name in {"plan", "run", "verify", "bench"}:
            command.add_argument("--spec", type=Path, required=True)
        if name in {"plan", "run"}:
            command.add_argument("--output", type=Path)
        if name == "fetch":
            command.add_argument("--run-dir", type=Path, required=True)
        if name == "verify":
            command.add_argument("--results", type=Path, required=True, help="results.json 폴더")
        if name == "bench":
            command.add_argument("--per-cell", type=int, default=20)
    return parser.parse_args(argv)


def _geometry_offline(args: argparse.Namespace) -> int:
    spec = geometry_runs.load_search_spec(args.spec)
    if args.action == "verify":
        outcome = geometry_runs.verify_directory(args.spec, args.results)
        message = (
            "독립 재계산 검증 통과. 반례 미발견은 증명이 아닙니다."
            if outcome["verified"]
            else "검증 실패: issues를 확인하세요."
        )
        _emit(message, outcome, json_output=args.json)
        return 0 if outcome["verified"] else 2
    report = geometry_runs.bench(spec, per_cell=args.per_cell)
    _emit("로컬 Shapely/GEOS 대조 완료. Azure 호출 없음.", report, json_output=args.json)
    return 0


def _object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON object가 필요합니다: {path}")
    return value


def _receipt(config: WorkshopConfig, directory: Path) -> RunReceipt:
    receipt = RunReceipt(**_object(directory / "receipt.json"))
    validate_receipt(config, receipt)
    return receipt


def _emit(message: str, data: Mapping[str, object], *, json_output: bool) -> None:
    if json_output:
        print(json.dumps({"message": message, "data": dict(data)}, ensure_ascii=False, indent=2))
    else:
        print(message)
        if data:
            print(json.dumps(dict(data), ensure_ascii=False, indent=2))


def _summary(result: AnalysisResult) -> dict[str, object]:
    return {
        "scientific_verdict": result.scientific_verdict,
        "numeric_valid": not result.issues,
        "issues": [asdict(issue) for issue in result.issues],
        "metrics": result.metrics,
    }


def _analyze_local(
    config: WorkshopConfig, directory: Path, output: Path, receipt: RunReceipt
) -> AnalysisResult:
    validate_receipt(config, receipt)
    request = _object(directory / "request.json")
    if (
        request["request_id"] != receipt.request_id
        or request["request_digest"] != receipt.request_digest
        or request_digest(request["payload"]) != receipt.request_digest
    ):
        raise ValueError("request manifest와 receipt가 일치하지 않습니다.")
    status = _object(directory / "status.json")
    if status["operation_id"] != receipt.operation_id:
        raise ValueError("저장된 상태와 operation_id가 다릅니다.")
    issues = (
        []
        if status["state"] == "Succeeded"
        else [ValidationIssue("platform_status", status["state"], str(directory / "status.json"))]
    )
    result = analyze_output(
        _object(directory / "inputs/experiment.json"), directory / "raw", issues
    )
    write_report(result, output)
    return result


def _engine(args: argparse.Namespace, config: WorkshopConfig) -> tuple[str, dict[str, object], int]:
    data: dict[str, object] = {"project": config.project, "investigation_id": args.name}
    if args.action == "fetch":
        result = agents.collect_engine(
            config,
            args.name,
            args.asset_id,
            _object(args.inputs),
            args.output,
        )
        return (
            "Engine 원시 산출물을 독립적으로 재검증했습니다. 모델의 판정과 구분하세요.",
            result,
            0 if result["numeric_valid"] else 2,
        )
    if args.action == "create":
        inputs = agents.validate_engine_inputs(config, _object(args.inputs))
        data["inputs"] = inputs
        if not args.execute:
            return "실행하지 않음: 서버 Task 생성 미리보기. Engine 시작은 별도입니다.", data, 0
        agents.create_investigation(config, args.name, inputs, journal=args.journal)
        return "서버 Task 생성 완료. Engine은 시작하지 않았습니다.", data, 0
    if args.action in {"start", "stop"} and not args.execute:
        return "실행하지 않음: Engine 변경 미리보기. 시작 시 Azure 과금이 발생합니다.", data, 0
    if args.action == "start":
        print(
            f"Azure 과금 동작: Engine 시작, project={config.project}, name={args.name}",
            file=sys.stderr,
        )
        state = agents.start_engine(config, args.name, journal=args.journal)
        data["discoveryEngineStatus"] = state
        return (
            "Engine 관측 상태. 작업 완료 후 중지 상태를 확인하세요.",
            data,
            0 if state == "Active" else 2,
        )
    observed = (
        agents.stop_engine(config, args.name)
        if args.action == "stop"
        else agents.engine_status(config, args.name)
    )
    data.update(observed)
    if args.action == "status":
        data["tasks"] = agents.investigation_tasks(config, args.name)
    if args.action == "stop" and observed["discoveryEngineStatus"] != "Inactive":
        return "Engine 중지 미확인: 계속 실행·과금될 수 있습니다.", data, 2
    return "Engine 상태 조회 완료. Task·수치 검증 완료를 뜻하지 않습니다.", data, 0


def _geometry(args: argparse.Namespace, config: WorkshopConfig, context: dict[str, object]) -> int:
    if args.action == "fetch":
        receipt = _receipt(config, args.run_dir)
        context["operation_id"] = receipt.operation_id
        outcome = geometry_runs.collect(config, receipt, args.run_dir)
        message = (
            "결과 회수 및 독립 재계산 검증 통과. 반례 미발견은 증명이 아닙니다."
            if outcome["verified"]
            else "결과를 회수했지만 검증에 실패했습니다: issues를 확인하세요."
        )
        _emit(message, outcome, json_output=args.json)
        return 0 if outcome["verified"] else 2
    spec = geometry_runs.load_search_spec(args.spec)
    if not all((config.tool_id, config.nodepool_id, config.image_uri)):
        raise ValueError("진행자가 제공한 tool/nodepool/image 설정이 필요합니다.")
    data = {**context, **geometry_runs.plan_summary(config, spec)}
    if args.action == "plan":
        if args.output is not None:
            data["bundle_sha256"] = geometry_runs.build_bundle(spec, args.output)
            data["output"] = str(args.output)
        _emit("로컬 계획 확인. Azure 계산은 실행하지 않음.", data, json_output=args.json)
        return 0
    if not args.execute:
        _emit(
            "실행하지 않음: --execute와 진행자 승인 설정이 필요합니다.", data, json_output=args.json
        )
        return 0
    target = args.output or Path(".local") / "geometry" / str(uuid4())
    print(
        f"Azure 과금 동작: 기하 탐색 제출, project={config.project}, run_dir={target}",
        file=sys.stderr,
    )
    receipt = geometry_runs.execute(config, spec, target)
    _emit(
        "제출 접수. 완료 확인은 status, 결과는 geometry fetch로 회수하세요.",
        {**asdict(receipt), "run_dir": str(target)},
        json_output=args.json,
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _arguments(argv)
    context: dict[str, object] = {}
    if args.command == "geometry" and args.action in {"verify", "bench"}:
        try:
            return _geometry_offline(args)
        except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
            print(f"오류: {error}", file=sys.stderr)
            return 1
    try:
        config = load_config(args.config)
        context["project"] = config.project
        if args.command == "setup":
            path = configure_copilot(Path.cwd(), args.config)
            _emit(
                "Copilot 연결 설정 확인. Azure 변경 없음. MCP 서버 신뢰·도구 승인을 확인하세요.",
                {"path": str(path)},
                json_output=args.json,
            )
            return 0
        if args.command == "doctor":
            environment = discover_environment(
                replace(config, allow_writes=False), agent_name=args.agent
            )
            if environment.get("errors"):
                context["checks"] = environment
                raise ValueError("연결 검사 실패. 성공한 조회와 실패한 도구를 구분해 확인하세요.")
            _emit(
                "읽기 전용 연결 조회 완료. 실습 배포·계산 검증은 별도입니다.",
                environment,
                json_output=args.json,
            )
            return 0
        if args.command in {"plan", "run"}:
            spec = load_spec(args.spec, args.initial_state)
            if not all((config.tool_id, config.nodepool_id, config.image_uri)):
                raise ValueError("진행자가 제공한 tool/nodepool/image 설정이 필요합니다.")
            if not config.image_uri.endswith("@" + spec.initial_state.image_digest):
                raise ValueError("초기 상태와 실행 image digest가 다릅니다.")
            data: dict[str, object] = {
                **context,
                "tool_id": config.tool_id,
                "nodepool_id": config.nodepool_id,
                "timesteps": [str(item) for item in spec.timesteps],
                "duration": str(spec.duration),
                "steps": [int(spec.duration / item) for item in spec.timesteps],
                "initial_state_sha256": spec.initial_state.sha256,
                "max_cpu": 2,
                "ram_gib": 4,
                "gpu": 0,
                "timeout_seconds": 300,
            }
            if args.command == "plan":
                if args.output is not None:
                    data["bundle_sha256"] = build_worker_bundle(spec, args.output)
                    data["output"] = str(args.output)
                _emit("로컬 계획 확인. Azure 계산은 실행하지 않음.", data, json_output=args.json)
                return 0
            if not args.execute:
                _emit(
                    "실행하지 않음: --execute와 진행자 승인 설정이 필요합니다.",
                    data,
                    json_output=args.json,
                )
                return 0
            target = args.output or Path(".local") / "runs" / str(uuid4())
            print(
                f"Azure 과금 동작: MD 제출, project={config.project}, run_dir={target}",
                file=sys.stderr,
            )
            receipt = runs.execute_run(config, spec, target)
            _emit(
                "제출 접수. 계산 완료는 status로 확인하세요.",
                {**asdict(receipt), "run_dir": str(target)},
                json_output=args.json,
            )
            return 0
        if args.command == "knowledge":
            if args.action == "prepare":
                data = {
                    **context,
                    "bookshelf": config.bookshelf_name,
                    "knowledge_base": config.knowledge_base_name,
                    "corpus_asset": config.corpus_asset_id,
                    "identity": config.bookshelf_identity_id,
                }
                if args.execute:
                    knowledge.prepare_knowledge(config, journal=args.journal)
                _emit(
                    "KB 등록 확인. 인덱싱·검색은 실행하지 않음."
                    if args.execute
                    else "실행하지 않음: KB 등록만 미리보기. 인덱싱·검색 제외.",
                    data,
                    json_output=args.json,
                )
                return 0
            journal = args.journal or Path(".local") / "searches" / f"{uuid4()}.json"
            data = {**context, "question": args.question, "journal": str(journal)}
            if not args.execute:
                _emit(
                    "실행하지 않음: Bookshelf 검색은 Azure 과금 동작입니다.",
                    data,
                    json_output=args.json,
                )
                return 0
            print(f"Azure 과금 동작: Bookshelf Search, journal={journal}", file=sys.stderr)
            answer = knowledge.query_knowledge(config, args.question, journal=journal)
            _emit(
                "Bookshelf 검색 완료. API 인용을 보존했으며 미제공 offset은 null입니다.",
                {**data, **asdict(answer)},
                json_output=args.json,
            )
            return 0
        if args.command == "geometry":
            return _geometry(args, config, context)
        if args.command == "engine":
            context["investigation_id"] = args.name
            message, data, code = _engine(args, config)
            _emit(message, data, json_output=args.json)
            return code
        receipt = _receipt(config, args.run_dir)
        context["operation_id"] = receipt.operation_id
        if args.command == "status":
            status = runs.resume_run(config, receipt)
            runs.save_json(args.run_dir / "status.json", asdict(status))
            _emit(
                f"계산 상태: {status.state}. Succeeded도 과학적 결론을 뜻하지 않습니다.",
                asdict(status),
                json_output=args.json,
            )
            return 2 if status.state in {"Failed", "Canceled"} else 0
        if args.command == "cancel":
            if not args.execute:
                _emit(
                    "실행하지 않음: 기존 operation 취소 미리보기.", context, json_output=args.json
                )
                return 0
            with DiscoveryClient(config, token_provider(config, "discovery")) as client:
                status = client.cancel(receipt)
            runs.save_json(args.run_dir / "status.json", asdict(status))
            _emit(
                "종료 상태 확인. Canceled만 취소 완료를 뜻합니다.",
                asdict(status),
                json_output=args.json,
            )
            return 2 if status.state == "Failed" else 0
        if args.command == "fetch":
            result = runs.collect_run(config, receipt, args.run_dir)
            output = args.run_dir / "report"
        else:
            output = args.output or args.run_dir / "analysis"
            result = _analyze_local(config, args.run_dir, output, receipt)
        _emit(
            "수치 검증 실패. 원시 로그와 실패 근거를 보존했습니다."
            if result.issues
            else "수치 검증 완료. 보고서의 해석 범위를 확인하세요.",
            {**context, **_summary(result), "report": str(output)},
            json_output=args.json,
        )
        return 2 if result.issues else 0
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        AuthenticationError,
        McpError,
        httpx.HTTPError,
        AzureError,
    ) as error:
        payload = {"error": str(error), **context}
        print(
            json.dumps(payload, ensure_ascii=False) if args.json else f"실패: {payload}",
            file=sys.stderr,
        )
        return 2
