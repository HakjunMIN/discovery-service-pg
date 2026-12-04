import json
from dataclasses import asdict, replace
from pathlib import Path

import httpx
import pytest
from test_agents import approved_inputs, service_cloud
from test_config import write_config
from test_runs import OPERATION, REQUEST, receipt, response
from test_storage import OfflineBlobs

from postech_lab import agents, cli, connection, discovery, experiments, mcp, runs, storage


@pytest.fixture
def student_files(tmp_path, service_config_factory, spec):
    root = tmp_path / "실습 자료 with spaces"
    root.mkdir()
    config = service_config_factory()
    config_path = root / "팀 설정.toml"
    config_path.write_text(
        "\n".join(f"{key} = {json.dumps(value)}" for key, value in asdict(config).items()),
        encoding="utf-8",
    )
    restart = root / "공통 초기 상태.restart"
    restart.write_bytes(spec.initial_state.path.read_bytes())
    spec_path = root / "실험 계획.json"
    spec_path.write_text(
        json.dumps(
            {
                "initial_state": {**asdict(spec.initial_state), "path": restart.name},
                "timesteps": ["0.0025", "0.005"],
                "duration": "2",
            }
        ),
        encoding="utf-8",
    )
    run_dir = root / "실행 결과"
    run_dir.mkdir()
    run_receipt = replace(
        receipt(),
        workspace_id=config.workspace_id,
        project=config.project,
        output_uri=discovery.asset_uri(config, REQUEST, "outputs"),
    )
    (run_dir / "receipt.json").write_text(json.dumps(asdict(run_receipt)), encoding="utf-8")
    return config_path, spec_path, run_dir


def test_setup_uses_uv_without_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_path = write_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("UV", str(tmp_path / "uv"))
    assert cli.main(["setup", "--config", str(config_path)]) == 0
    content = json.loads((tmp_path / ".mcp.json").read_text(encoding="utf-8"))
    assert content["mcpServers"]["postechDiscovery"]["type"] == "stdio"


def test_config_failure_is_actionable_nonzero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["doctor", "--config", str(tmp_path / "missing.toml")]) != 0
    assert "missing.toml" in capsys.readouterr().err


def test_run_without_execute_does_not_submit(student_files, monkeypatch, capsys):
    config_path, spec_path, _ = student_files
    monkeypatch.setattr(
        httpx.Client,
        "send",
        lambda *args, **kwargs: pytest.fail("preview must not use the network"),
    )
    assert cli.main(["run", "--config", str(config_path), "--spec", str(spec_path)]) == 0
    assert "실행하지 않음" in capsys.readouterr().out


def test_failure_exit_code_preserves_operation_id(student_files, monkeypatch, capsys):
    config_path, _, run_dir = student_files
    original = discovery.DiscoveryClient
    monkeypatch.setattr(
        runs,
        "DiscoveryClient",
        lambda config, token: original(
            config,
            lambda: "offline",
            httpx.MockTransport(lambda request: httpx.Response(200, json=response("Failed"))),
        ),
    )
    assert cli.main(["status", "--config", str(config_path), "--run-dir", str(run_dir)]) == 2
    output = capsys.readouterr()
    assert OPERATION in output.out + output.err
    assert "Failed" in output.out + output.err


def test_all_paths_accept_spaces_and_unicode(student_files, capsys):
    config_path, spec_path, run_dir = student_files
    output = run_dir.parent / "생성한 입력 묶음"
    assert (
        cli.main(
            [
                "plan",
                "--config",
                str(config_path),
                "--spec",
                str(spec_path),
                "--output",
                str(output),
                "--json",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["data"]["steps"] == [800, 400]
    assert (output / "initial.restart").is_file()
    assert (output / "bundle-manifest.json").is_file()


def test_doctor_is_read_only(student_files, monkeypatch, capsys):
    config_path, _, _ = student_files
    methods = []

    def handle(request):
        body = json.loads(request.content)
        if body["method"] == "notifications/initialized":
            return httpx.Response(202)
        if body["method"] == "initialize":
            result = {"protocolVersion": "2025-03-26", "capabilities": {}}
        else:
            methods.append(body["params"]["name"])
            result = {"content": [{"type": "text", "text": '{"value": []}'}]}
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": result})

    monkeypatch.setattr(
        connection,
        "McpSession",
        lambda config: mcp.McpSession(
            config, token=lambda: "offline", transport=httpx.MockTransport(handle)
        ),
    )
    assert cli.main(["doctor", "--config", str(config_path), "--json"]) == 0
    assert methods == ["GetProject", "ListAgents", "GetComputeUsage"]
    assert json.loads(capsys.readouterr().out)["data"]["read_only"] is True


def test_engine_start_is_not_run_during_create(student_files, monkeypatch):
    config_path, _, run_dir = student_files
    inputs = run_dir / "엔진 입력.json"
    inputs.write_text(json.dumps(approved_inputs()), encoding="utf-8")
    _, writes, tasks, transport = service_cloud()
    original = agents.ServiceClient
    monkeypatch.setattr(
        agents,
        "ServiceClient",
        lambda config, **kwargs: original(config, token=lambda: "offline", transport=transport),
    )
    monkeypatch.setattr(
        agents, "start_engine", lambda *args, **kwargs: pytest.fail("create must not start Engine")
    )
    assert (
        cli.main(
            [
                "engine",
                "create",
                "--config",
                str(config_path),
                "--name",
                "md-rehearsal",
                "--inputs",
                str(inputs),
                "--journal",
                str(run_dir / "engine"),
                "--execute",
            ]
        )
        == 0
    )
    assert len(tasks) == 4
    assert all(not path.endswith(":start") for _, path, _ in writes)


@pytest.mark.parametrize("command", ["knowledge", "engine-start", "engine-stop", "cancel"])
def test_billable_or_mutating_commands_require_execute(student_files, monkeypatch, capsys, command):
    config_path, _, run_dir = student_files
    monkeypatch.setattr(
        httpx.Client,
        "send",
        lambda *args, **kwargs: pytest.fail("preview must not use the network"),
    )
    if command == "knowledge":
        args = ["knowledge", "query", "--question", "가정과 한계는?"]
    elif command == "cancel":
        args = ["cancel", "--run-dir", str(run_dir)]
    else:
        args = ["engine", command.removeprefix("engine-"), "--name", "md-rehearsal"]
    assert cli.main([*args, "--config", str(config_path)]) == 0
    assert "실행하지 않음" in capsys.readouterr().out


def test_engine_fetch_recomputes_science_instead_of_trusting_positive_agent_text(
    student_files, service_config_factory, spec, monkeypatch, capsys
):
    config_path, _, run_dir = student_files
    config = service_config_factory()
    bundle = run_dir / "bundle"
    digest = experiments.build_worker_bundle(spec, bundle)
    inputs = {
        **approved_inputs(),
        "bundle_sha256": digest,
        "initial_state_sha256": spec.initial_state.sha256,
    }
    inputs_path = run_dir / "engine-inputs.json"
    inputs_path.write_text(json.dumps(inputs), encoding="utf-8")
    asset = config.output_container_id + "/storageAssets/shared-results"
    tasks = [
        {
            "name": "runner-result",
            "status": "Complete",
            "assignedTo": {"id": config.project + "-runner", "type": "Application"},
            "taskResult": {"text": "platform complete", "storageAssetIds": [asset]},
        },
        {
            "name": "critic-result",
            "status": "Complete",
            "assignedTo": {"id": config.project + "-critic", "type": "Application"},
            "taskResult": {
                "text": json.dumps(
                    {
                        "scientific_verdict": "supported",
                        "numeric_valid": True,
                        "issues": [],
                        "evidence_assets": [asset],
                        "limitations": ["synthetic positive claim"],
                    }
                ),
                "storageAssetIds": [],
            },
        },
    ]
    original = agents.ServiceClient
    monkeypatch.setattr(
        agents,
        "ServiceClient",
        lambda config, **kwargs: original(
            config,
            token=lambda: "offline",
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"value": tasks})
            ),
        ),
    )
    blobs = OfflineBlobs(
        {
            "engine-output/inputs/" + path.relative_to(bundle).as_posix(): path.read_bytes()
            for path in bundle.rglob("*")
            if path.is_file()
        }
    )
    # Missing raw logs deliberately contradict the model's positive text.
    blobs.content["engine-output/report/validation.json"] = b'{"numeric_valid":true}'
    monkeypatch.setattr(storage, "_connect", lambda config: (blobs, "engine-output"))
    output = run_dir / "engine-results"
    assert (
        cli.main(
            [
                "engine",
                "fetch",
                "--config",
                str(config_path),
                "--name",
                "md-rehearsal",
                "--asset-id",
                asset,
                "--inputs",
                str(inputs_path),
                "--output",
                str(output),
                "--json",
            ]
        )
        == 2
    )
    result = json.loads(capsys.readouterr().out)["data"]
    assert result["numeric_valid"] is False
    assert result["scientific_verdict"] == "insufficient_evidence"
    assert result["agent_assessment"]["scientific_verdict"] == "supported"
    assert (output / "verified-report/validation.json").is_file()


def test_engine_invalid_duration_reports_input_error_without_traceback(student_files, capsys):
    config_path, _, run_dir = student_files
    inputs = run_dir / "invalid-engine-inputs.json"
    inputs.write_text(json.dumps({**approved_inputs(), "duration": "invalid"}), encoding="utf-8")
    assert (
        cli.main(
            [
                "engine",
                "create",
                "--config",
                str(config_path),
                "--name",
                "md-rehearsal",
                "--inputs",
                str(inputs),
                "--json",
            ]
        )
        == 2
    )
    assert "duration" in json.loads(capsys.readouterr().err)["error"]
