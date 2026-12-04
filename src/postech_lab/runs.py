import json
import os
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .analysis import analyze_output, write_report
from .auth import token_provider
from .contracts import (
    AnalysisResult,
    ExperimentSpec,
    RunReceipt,
    RunStatus,
    SubmissionUncertain,
    ValidationIssue,
    WorkshopConfig,
)
from .discovery import DiscoveryClient, asset_uri, build_payload, request_digest, validate_receipt
from .experiments import build_worker_bundle
from .storage import download_outputs, upload_inputs


def save_json(path: Path, value: object) -> None:
    temporary = path.with_name(path.name + "." + str(uuid4()) + ".tmp")
    with temporary.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def execute_run(
    config: WorkshopConfig,
    spec: ExperimentSpec,
    destination: Path,
    *,
    client: DiscoveryClient | None = None,
    upload: Callable[..., str] = upload_inputs,
) -> RunReceipt:
    if not config.allow_writes:
        raise ValueError("allow_writes=false: 제출이 비활성화되어 있습니다.")
    if not config.image_uri.endswith("@" + spec.initial_state.image_digest):
        raise ValueError("초기 상태와 실행 image digest가 다릅니다.")
    destination.mkdir(parents=True)
    request_id = str(uuid4())
    source = destination / "inputs"
    build_worker_bundle(spec, source)
    input_uri = upload(config, source, request_id=request_id)
    payload = build_payload(config, request_id, input_uri)
    manifest = {
        "state": "prepared",
        "request_id": request_id,
        "request_digest": request_digest(payload),
        "workspace_id": config.workspace_id,
        "project": config.project,
        "prepared_at": datetime.now(UTC).isoformat(),
        "payload": payload,
    }
    save_json(destination / "request.json", manifest)
    context = (
        nullcontext(client)
        if client is not None
        else DiscoveryClient(config, token_provider(config, "discovery"))
    )
    with context as active:
        try:
            receipt = active.submit(payload, request_id)
        except SubmissionUncertain:
            save_json(destination / "request.json", {**manifest, "state": "unknown"})
            raise
    save_json(destination / "receipt.json", asdict(receipt))
    save_json(destination / "request.json", {**manifest, "state": "accepted"})
    return receipt


def resume_run(
    config: WorkshopConfig, receipt: RunReceipt, *, client: DiscoveryClient | None = None
) -> RunStatus:
    context = (
        nullcontext(client)
        if client is not None
        else DiscoveryClient(config, token_provider(config, "discovery"))
    )
    with context as active:
        return active.status(receipt)


def reconcile_run(
    config: WorkshopConfig,
    destination: Path,
    operation_id: str,
    *,
    client: DiscoveryClient | None = None,
) -> RunReceipt:
    if (destination / "receipt.json").exists():
        raise FileExistsError("이미 receipt가 있습니다. 기존 operation을 조회하세요.")
    manifest = json.loads((destination / "request.json").read_text(encoding="utf-8"))
    if (
        manifest["state"] not in {"prepared", "unknown"}
        or request_digest(manifest["payload"]) != manifest["request_digest"]
    ):
        raise ValueError("대조할 수 없는 request manifest입니다.")
    receipt = RunReceipt(
        operation_id,
        manifest["request_id"],
        manifest["request_digest"],
        manifest["workspace_id"],
        manifest["project"],
        asset_uri(config, manifest["request_id"], "outputs"),
        manifest["prepared_at"],
    )
    status = resume_run(config, receipt, client=client)
    if not any(
        item.get("storageUri") == receipt.output_uri
        for item in status.details.get("result", {}).get("outputData", [])
        if isinstance(item, dict)
    ):
        raise ValueError(
            "operation output asset 일치를 확인하지 못했습니다. "
            "진행자의 추가 대조가 필요하며 재제출하지 마세요."
        )
    save_json(destination / "receipt.json", asdict(receipt))
    save_json(destination / "request.json", {**manifest, "state": "reconciled"})
    return receipt


def collect_run(
    config: WorkshopConfig,
    receipt: RunReceipt,
    destination: Path,
    *,
    client: DiscoveryClient | None = None,
    download: Callable[..., list[Path]] = download_outputs,
) -> AnalysisResult:
    validate_receipt(config, receipt)
    manifest = json.loads((destination / "request.json").read_text(encoding="utf-8"))
    if (
        manifest["request_id"] != receipt.request_id
        or manifest["request_digest"] != receipt.request_digest
        or request_digest(manifest["payload"]) != receipt.request_digest
    ):
        raise ValueError("request manifest와 receipt가 일치하지 않습니다.")
    status = resume_run(config, receipt, client=client)
    save_json(destination / "status.json", asdict(status))
    if not status.terminal:
        raise RuntimeError(
            f"작업이 아직 {status.state} 상태입니다. 재제출하지 말고 다시 조회하세요."
        )
    raw = destination / "raw"
    download(config, receipt, raw)
    metadata = json.loads((destination / "inputs/experiment.json").read_text(encoding="utf-8"))
    issues = []
    if status.state != "Succeeded":
        issues.append(
            ValidationIssue("platform_status", status.state, str(destination / "status.json"))
        )
    combined = analyze_output(metadata, raw, issues)
    write_report(combined, destination / "report")
    return combined
