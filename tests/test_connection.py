import json
import shutil
from pathlib import Path

import httpx
import pytest
from test_config import write_config

from postech_lab import cli, config, connection, mcp


def test_setup_preserves_other_servers_and_uses_uv_project_environment(tmp_path: Path) -> None:
    config_path = write_config(tmp_path)
    target = tmp_path / ".mcp.json"
    target.write_text('{"mcpServers":{"other":{"command":"keep"}}}', encoding="utf-8")
    uv = str(tmp_path / "\ub3c4\uad6c with spaces" / "uv.exe")
    connection.configure_copilot(tmp_path, config_path, uv)
    actual = json.loads(target.read_text(encoding="utf-8"))
    assert actual["mcpServers"]["other"] == {"command": "keep"}
    assert set(actual["mcpServers"]) == {"other", "discoveryLab"}
    server = actual["mcpServers"]["discoveryLab"]
    assert server["command"] == uv
    assert server["args"] == [
        "--directory",
        str(tmp_path.resolve()),
        "run",
        "--no-sync",
        "python",
        "-m",
        "discovery_lab.mcp_proxy",
        "--config",
        str(config_path.resolve()),
    ]
    assert "headers" not in server
    assert "env" not in server


@pytest.mark.parametrize(
    ("name", "module"),
    [("postechDiscovery", "postech_lab.mcp_proxy"), ("discoveryLab", "discovery_lab.mcp_proxy")],
)
def test_setup_leaves_matching_server_and_user_formatting_intact(tmp_path, name, module):
    config_path = write_config(tmp_path)
    server = {
        "type": "stdio",
        "command": "uv",
        "args": [
            "--directory",
            str(tmp_path.resolve()),
            "run",
            "--no-sync",
            "python",
            "-m",
            module,
            "--config",
            str(config_path.resolve()),
        ],
        "tools": ["*"],
    }
    target = tmp_path / ".mcp.json"
    original = json.dumps({"mcpServers": {name: server, "other": {"command": "keep"}}})
    target.write_text(original, encoding="utf-8")
    assert connection.configure_copilot(tmp_path, config_path, "uv") == target
    assert target.read_text(encoding="utf-8") == original


@pytest.mark.parametrize("name", ["postechDiscovery", "discoveryLab"])
def test_setup_does_not_replace_an_existing_different_server(tmp_path: Path, name: str) -> None:
    config_path = write_config(tmp_path)
    target = tmp_path / ".mcp.json"
    original = json.dumps({"mcpServers": {name: {"command": "not-ours"}}})
    target.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError, match=name):
        connection.configure_copilot(tmp_path, config_path, "uv")
    assert target.read_text(encoding="utf-8") == original


def test_setup_rejects_ambiguous_server_names(tmp_path):
    config_path = write_config(tmp_path)
    target = tmp_path / ".mcp.json"
    original = '{"mcpServers":{"postechDiscovery":{},"discoveryLab":{}}}'
    target.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError, match="discoveryLab.*postechDiscovery"):
        connection.configure_copilot(tmp_path, config_path, "uv")
    assert target.read_text(encoding="utf-8") == original


def test_setup_uses_the_running_uv_when_it_is_not_on_path(tmp_path, monkeypatch):
    config_path = write_config(tmp_path)
    uv = str(tmp_path / "\ub3c4\uad6c with spaces" / "uv")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("UV", uv)
    monkeypatch.setattr(shutil, "which", lambda command: None)
    assert cli.main(["setup", "--config", str(config_path)]) == 0
    server = json.loads((tmp_path / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"][
        "discoveryLab"
    ]
    assert server["command"] == uv


def test_setup_without_uv_reports_an_actionable_error_without_writing_config(
    tmp_path, monkeypatch, capsys
):
    config_path = write_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("UV", raising=False)
    monkeypatch.setattr(shutil, "which", lambda command: None)
    assert cli.main(["setup", "--config", str(config_path)]) == 2
    assert "uv" in capsys.readouterr().err
    assert not (tmp_path / ".mcp.json").exists()


def test_environment_discovery_uses_only_read_tools(tmp_path: Path) -> None:
    methods: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        message = json.loads(request.content)
        if message["method"] == "notifications/initialized":
            return httpx.Response(202)
        if message["method"] == "initialize":
            result = {"protocolVersion": "2025-03-26", "capabilities": {}}
        else:
            name = message["params"]["name"]
            methods.append(name)
            body = {"name": "postech-md-team1"} if name == "GetProject" else {"value": []}
            result = {"content": [{"type": "text", "text": json.dumps(body)}]}
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": message["id"], "result": result})

    loaded = config.load_config(write_config(tmp_path))
    with mcp.McpSession(
        loaded, token=lambda: "test", transport=httpx.MockTransport(handler)
    ) as session:
        result = connection.discover_environment(loaded, session=session)
    assert methods == ["GetProject", "ListAgents", "GetComputeUsage"]
    assert result["project"] == {"name": "postech-md-team1"}
    assert result["read_only"] is True


@pytest.mark.parametrize("agent_error", [True, False])
def test_doctor_checks_named_agent_without_losing_other_evidence(
    tmp_path, monkeypatch, capsys, agent_error
):
    seen = []

    def handler(request):
        msg = json.loads(request.content)
        if msg["method"] == "notifications/initialized":
            return httpx.Response(202)
        if msg["method"] == "initialize":
            result = {"protocolVersion": "2025-03-26"}
        else:
            name, args = msg["params"]["name"], msg["params"]["arguments"]
            seen.append((name, args["projectName"], args.get("agentName")))
            bodies = {
                "GetProject": {"name": "postech-md-team1"},
                "GetAgent": (
                    {"error": True, "statusCode": 500}
                    if agent_error
                    else {"name": "LammpsWaterAgent", "instructions": "private definition"}
                ),
                "GetComputeUsage": {"activeJobs": 0},
            }
            result = {"structuredContent": bodies[name]}
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": result})

    monkeypatch.setattr(
        connection,
        "McpSession",
        lambda cfg: mcp.McpSession(cfg, lambda: "offline", httpx.MockTransport(handler)),
    )
    rc = cli.main(
        ["doctor", "--config", str(write_config(tmp_path)), "--agent", "LammpsWaterAgent", "--json"]
    )
    assert rc == (2 if agent_error else 0)
    assert seen == [
        ("GetProject", "postech-md-team1", None),
        ("GetAgent", "postech-md-team1", "LammpsWaterAgent"),
        ("GetComputeUsage", "postech-md-team1", None),
    ]
    output = capsys.readouterr()
    if agent_error:
        checks = json.loads(output.err)["checks"]
        assert "500" in checks["errors"]["GetAgent"] and "agent" not in checks
    else:
        checks = json.loads(output.out)["data"]
        assert checks["agent"]["name"] == "LammpsWaterAgent"
        assert "private definition" not in output.out
    assert checks["project"] == {"name": "postech-md-team1"}
    assert checks["compute"] == {"activeJobs": 0}
