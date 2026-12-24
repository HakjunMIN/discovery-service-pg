import json
import os
import re
import shutil
import tempfile
from contextlib import nullcontext
from pathlib import Path

from .config import load_config
from .contracts import WorkshopConfig
from .mcp import McpError, McpSession, tool_json


def configure_copilot(root: Path, config_path: Path, uv_executable: str | None = None) -> Path:
    load_config(config_path)
    uv = uv_executable or os.environ.get("UV") or shutil.which("uv")
    if not uv:
        raise ValueError("uv를 찾을 수 없습니다. README의 uv 설치·환경 준비 절차를 따르세요.")
    target = root / ".mcp.json"
    content = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
    if not isinstance(content, dict):
        raise ValueError(".mcp.json: JSON object가 필요합니다.")
    servers = content.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError(".mcp.json: mcpServers object가 필요합니다.")
    if "discoveryLab" in servers and "postechDiscovery" in servers:
        raise ValueError("discoveryLab과 postechDiscovery가 모두 있습니다. 설정을 확인하세요.")
    legacy = "postechDiscovery" in servers
    name = "postechDiscovery" if legacy else "discoveryLab"
    server = {
        "type": "stdio",
        "command": uv,
        "args": [
            "--directory",
            str(root.resolve()),
            "run",
            "--no-sync",
            "python",
            "-m",
            "postech_lab.mcp_proxy" if legacy else "discovery_lab.mcp_proxy",
            "--config",
            str(config_path.resolve()),
        ],
        "tools": ["*"],
    }
    if name in servers:
        if servers[name] != server:
            raise ValueError(f"기존 {name} 설정을 덮어쓰지 않습니다. 먼저 직접 확인하세요.")
        return target
    servers[name] = server
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=root, prefix=".mcp-", suffix=".tmp", delete=False
    ) as stream:
        temporary = Path(stream.name)
        json.dump(content, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    try:
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


def discover_environment(
    config: WorkshopConfig, *, session: McpSession | None = None, agent_name: str | None = None
) -> dict[str, object]:
    if agent_name is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", agent_name):
        raise ValueError("--agent: 프로젝트 안의 에이전트 이름을 지정하세요.")
    scope = config.scope_arguments()
    agent_check = (
        ("agent", "GetAgent", {**scope, "agentName": agent_name})
        if agent_name is not None
        else ("agents", "ListAgents", scope)
    )
    evidence: dict[str, object] = {"read_only": True}
    errors: dict[str, str] = {}
    context = nullcontext(session) if session is not None else McpSession(config)
    with context as remote:
        for key, method, args in (
            ("project", "GetProject", scope),
            agent_check,
            ("compute", "GetComputeUsage", scope),
        ):
            try:
                body = tool_json(remote.call_tool(method, args))
                if key == "agent":
                    if body.get("name") != agent_name:
                        raise McpError("응답의 에이전트 이름이 요청과 일치하지 않습니다.")
                    body = {k: body[k] for k in ("name", "provisioningState") if k in body}
                evidence[key] = body
            except McpError as error:
                errors[method] = str(error)
    if errors:
        evidence["errors"] = errors
    return evidence
