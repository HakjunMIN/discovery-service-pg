import io
import json
from pathlib import Path

import httpx
from test_config import write_config

from postech_lab import config, mcp, mcp_proxy

PROJECT_TOOL = {
    "name": "GetProject",
    "description": "Get the assigned project.",
    "inputSchema": {
        "type": "object",
        "properties": {
            key: {"type": "string"}
            for key in ("subscriptionId", "resourceGroupName", "workspaceName", "projectName")
        },
        "required": ["subscriptionId", "resourceGroupName", "workspaceName", "projectName"],
    },
}


def test_stdio_uses_live_tools_binds_scope_and_hides_admin_tools(tmp_path: Path) -> None:
    calls: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        message = json.loads(request.content)
        if message["method"] == "notifications/initialized":
            return httpx.Response(202)
        if message["method"] == "initialize":
            result = {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}}
        elif message["method"] == "tools/list":
            result = {"tools": [PROJECT_TOOL, {**PROJECT_TOOL, "name": "DeleteAgent"}]}
        else:
            calls.append(message["params"])
            result = {"content": [{"type": "text", "text": '{"name":"postech-md-team1"}'}]}
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": message["id"], "result": result})

    incoming = io.StringIO(
        "\n".join(
            json.dumps(message)
            for message in [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {"protocolVersion": "2025-03-26", "capabilities": {}},
                },
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "GetProject", "arguments": {}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "GetProject", "arguments": {"projectName": "other-team"}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {"name": "DeleteAgent", "arguments": {}},
                },
            ]
        )
        + "\n"
    )
    output = io.StringIO()
    loaded = config.load_config(write_config(tmp_path))
    with mcp.McpSession(
        loaded, token=lambda: "test", transport=httpx.MockTransport(handler)
    ) as remote:
        mcp_proxy.serve(loaded, incoming, output, remote)
    responses = [json.loads(line) for line in output.getvalue().splitlines()]
    assert responses[0]["result"]["serverInfo"]["name"] == "discoveryLab"
    tools = responses[1]["result"]["tools"]
    assert [tool["name"] for tool in tools] == ["GetProject"]
    assert "projectName" not in tools[0]["inputSchema"]["properties"]
    assert calls == [{"name": "GetProject", "arguments": loaded.scope_arguments()}]
    assert responses[2]["result"]["content"][0]["text"] == '{"name":"postech-md-team1"}'
    assert responses[3]["result"]["isError"] is True
    assert responses[4]["result"]["isError"] is True
