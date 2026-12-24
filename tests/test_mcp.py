import json
from dataclasses import replace
from pathlib import Path

import httpx
import pytest
from test_config import write_config

from postech_lab import config, mcp


def test_mcp_preserves_session_and_parses_sse(tmp_path: Path) -> None:
    requests: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        message = json.loads(request.content)
        requests.append(message)
        assert request.headers["Authorization"] == "Bearer test-token"
        if message["method"] == "initialize":
            return httpx.Response(
                200,
                headers={"Mcp-Session-Id": "session-1"},
                json={
                    "jsonrpc": "2.0",
                    "id": message["id"],
                    "result": {"protocolVersion": "2025-03-26", "capabilities": {}},
                },
            )
        assert request.headers["Mcp-Session-Id"] == "session-1"
        if message["method"] == "notifications/initialized":
            return httpx.Response(202)
        result = {
            "jsonrpc": "2.0",
            "id": message["id"],
            "result": {
                "content": [{"type": "text", "text": '{"name":"postech-md-team1"}'}],
                "isError": False,
            },
        }
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            text="event: message\ndata: " + json.dumps(result) + "\n\n",
        )

    loaded = config.load_config(write_config(tmp_path))
    with mcp.McpSession(
        loaded, token=lambda: "test-token", transport=httpx.MockTransport(handler)
    ) as session:
        result = session.call_tool("GetProject", loaded.scope_arguments())
    assert mcp.tool_json(result) == {"name": "postech-md-team1"}
    assert requests[0]["params"]["clientInfo"]["name"] == "discovery-lab"
    assert [r["method"] for r in requests] == [
        "initialize",
        "notifications/initialized",
        "tools/call",
    ]


def test_auth_failure_sends_no_http_request(tmp_path: Path) -> None:
    called: list[str] = []

    def fail() -> str:
        raise RuntimeError("no credential")

    def handler(request: httpx.Request) -> httpx.Response:
        called.append(request.url.path)
        return httpx.Response(500)

    with mcp.McpSession(
        config.load_config(write_config(tmp_path)),
        token=fail,
        transport=httpx.MockTransport(handler),
    ) as session:
        with pytest.raises(RuntimeError, match="no credential"):
            session.list_tools()
    assert called == []


def test_mcp_errors_are_not_success_results() -> None:
    with pytest.raises(mcp.McpError):
        mcp.tool_json({"isError": True, "content": [{"type": "text", "text": "denied"}]})


def test_nested_service_error_is_not_a_successful_tool_result() -> None:
    response = {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {
                        "error": True,
                        "statusCode": 500,
                        "message": "Data plane API returned InternalServerError",
                    }
                ),
            }
        ],
    }
    with pytest.raises(mcp.McpError, match="500"):
        mcp.tool_json(response)


def test_call_tool_surfaces_wrapped_service_error(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        message = json.loads(request.content)
        if message["method"] == "notifications/initialized":
            return httpx.Response(202)
        result = (
            {"protocolVersion": "2025-03-26", "capabilities": {}}
            if message["method"] == "initialize"
            else {"content": [{"type": "text", "text": '{"error":true,"statusCode":500}'}]}
        )
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": message["id"], "result": result})

    loaded = config.load_config(write_config(tmp_path))
    with mcp.McpSession(
        loaded, token=lambda: "test", transport=httpx.MockTransport(handler)
    ) as session:
        with pytest.raises(mcp.McpError, match="500"):
            session.call_tool("ListAgents", loaded.scope_arguments())


def test_redirect_does_not_forward_token(tmp_path: Path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        return httpx.Response(307, headers={"Location": "https://other.example/"})

    with mcp.McpSession(
        config.load_config(write_config(tmp_path)),
        token=lambda: "secret",
        transport=httpx.MockTransport(handler),
    ) as session:
        with pytest.raises(mcp.McpError, match="307"):
            session.list_tools()
    assert calls == ["mcp.discovery.azure.com"]


@pytest.mark.parametrize(
    ("allow_writes", "execute"),
    [
        (False, False),
        (False, True),
        (True, False),
    ],
)
def test_write_requires_configuration_and_explicit_approval(
    tmp_path: Path, allow_writes: bool, execute: bool
) -> None:
    loaded = replace(config.load_config(write_config(tmp_path)), allow_writes=allow_writes)
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        return httpx.Response(500)

    with mcp.McpSession(
        loaded, token=lambda: "test", transport=httpx.MockTransport(handler)
    ) as session:
        with pytest.raises(mcp.McpError, match="승인"):
            session.call_tool("CreateTask", loaded.scope_arguments(), execute=execute)
    assert calls == []


def test_conflicting_scope_never_reaches_network(tmp_path: Path) -> None:
    loaded = config.load_config(write_config(tmp_path))
    with mcp.McpSession(
        loaded, token=lambda: "test", transport=httpx.MockTransport(lambda r: httpx.Response(500))
    ) as session:
        with pytest.raises(mcp.McpError, match="projectName"):
            session.call_tool(
                "ListAgents", {**loaded.scope_arguments(), "projectName": "other-team"}
            )
