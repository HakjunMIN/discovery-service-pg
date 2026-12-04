import argparse
import copy
import io
import json
import sys
from pathlib import Path
from typing import TextIO

from .auth import AuthenticationError
from .config import load_config
from .contracts import WorkshopConfig
from .mcp import PROTOCOL_VERSION, JsonObject, McpError, McpSession

READ_TOOLS = {
    "GetWorkspace",
    "GetProject",
    "ListAgents",
    "GetAgent",
    "ListInvestigations",
    "GetInvestigation",
    "ListTasks",
    "GetTask",
    "GetDiscoveryEngine",
    "GetDiscoveryEngineMemory",
    "GetToolRunStatus",
    "ListToolRuns",
    "GetComputeUsage",
    "ListConversations",
    "GetConversation",
    "ListResponses",
    "GetResponse",
    "GetResponseInputs",
    "GetKnowledgeBase",
    "GetIndexingOperationStatus",
}
WRITE_TOOLS = {
    "CreateOrUpdateInvestigation",
    "CreateTask",
    "UpdateTask",
    "AddTaskComment",
    "UpdateDiscoveryEngine",
    "StartDiscoveryEngine",
    "StopDiscoveryEngine",
    "StartTask",
    "CreateConversation",
    "CreateResponse",
    "CancelResponse",
    "SubmitResponseUserInput",
    "SearchKnowledgeBase",
    "CancelToolRun",
}
CONFIRM_FIELD = "confirmWorkshopExecution"


def _bound_arguments(config: WorkshopConfig) -> dict[str, str]:
    arguments = config.scope_arguments()
    if config.bookshelf_name:
        arguments["bookshelfName"] = config.bookshelf_name
    if config.knowledge_base_name:
        arguments["knowledgeBaseName"] = config.knowledge_base_name
    return arguments


def _student_tools(config: WorkshopConfig, originals: list[JsonObject]) -> dict[str, JsonObject]:
    allowed = READ_TOOLS | (WRITE_TOOLS if config.allow_writes else set())
    bound = _bound_arguments(config)
    tools: dict[str, JsonObject] = {}
    for original in originals:
        name = original["name"]
        if name not in allowed:
            continue
        tool = copy.deepcopy(original)
        schema = tool["inputSchema"]
        properties = schema.get("properties", {})
        if any(
            key in properties and key not in bound for key in ("bookshelfName", "knowledgeBaseName")
        ):
            continue
        for key in bound:
            properties.pop(key, None)
        required = [key for key in schema.get("required", []) if key not in bound]
        if name in WRITE_TOOLS:
            properties[CONFIRM_FIELD] = {
                "type": "boolean",
                "description": (
                    "변경·Azure 비용 발생 내용을 사용자에게 설명하고 승인받은 경우만 true."
                ),
            }
            required.append(CONFIRM_FIELD)
        schema["properties"] = properties
        schema["required"] = required
        tool["annotations"] = {
            "readOnlyHint": name in READ_TOOLS,
            "destructiveHint": name in WRITE_TOOLS,
            "openWorldHint": True,
        }
        tools[name] = tool
    return tools


def serve(config: WorkshopConfig, reader: TextIO, writer: TextIO, remote: McpSession) -> None:
    originals: dict[str, JsonObject] = {}
    exposed: dict[str, JsonObject] = {}
    bound = _bound_arguments(config)
    initialized = False
    for line in reader:
        if not line.strip():
            continue
        request_id: object = None
        method = ""
        try:
            message = json.loads(line)
            if not isinstance(message, dict):
                raise ValueError("JSON-RPC object가 필요합니다.")
            if "id" not in message:
                continue
            request_id = message["id"]
            method = message.get("method", "")
            params = message.get("params", {})
            if not isinstance(params, dict):
                raise ValueError("params object가 필요합니다.")
            if method == "initialize":
                remote.initialize()
                originals = {tool["name"]: tool for tool in remote.list_tools()}
                exposed = _student_tools(config, list(originals.values()))
                initialized = True
                result: JsonObject = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "postech-discovery-connection", "version": "0.1.0"},
                    "instructions": (
                        "실제 Azure Discovery 서비스 연결입니다. 지정된 팀 프로젝트를 사용합니다. "
                        "변경·과금 요청 전 사용자 승인과 실행 후 서비스 상태 확인이 필요합니다."
                    ),
                }
            elif not initialized:
                raise McpError("먼저 MCP initialize를 실행하세요.")
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": list(exposed.values())}
            elif method == "tools/call":
                name = params.get("name")
                if name not in exposed:
                    raise McpError("이 실습 연결에서 허용하지 않은 도구입니다.")
                arguments = params.get("arguments", {})
                if not isinstance(arguments, dict):
                    raise ValueError("arguments object가 필요합니다.")
                arguments = dict(arguments)
                confirmed = arguments.pop(CONFIRM_FIELD, False) is True
                if name in WRITE_TOOLS and not confirmed:
                    raise McpError("변경·비용 발생에 대한 명시적 승인이 필요합니다.")
                properties = originals[name]["inputSchema"]["properties"]
                for key, value in bound.items():
                    if key in arguments and arguments[key] != value:
                        raise McpError(f"{key}: 지정된 실습 범위를 벗어난 요청입니다.")
                    if key in properties:
                        arguments[key] = value
                result = remote.call_tool(name, arguments, execute=confirmed)
            else:
                raise McpError(f"지원하지 않는 MCP method: {method}")
            response = {"jsonrpc": "2.0", "id": request_id, "result": result}
        except (McpError, AuthenticationError, ValueError, TypeError) as error:
            if method == "tools/call":
                response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "isError": True,
                        "content": [{"type": "text", "text": str(error)}],
                    },
                }
            else:
                response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32603,
                        "message": str(error),
                    },
                }
        writer.write(json.dumps(response, ensure_ascii=False) + "\n")
        writer.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description="Personal Entra connection to Discovery MCP")
    parser.add_argument("--config", type=Path, required=True)
    arguments = parser.parse_args()
    try:
        config = load_config(arguments.config)
        with McpSession(config) as remote:
            serve(config, sys.stdin, sys.stdout, remote)
    except (OSError, ValueError, AuthenticationError, McpError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    if isinstance(sys.stdin, io.TextIOWrapper):
        sys.stdin.reconfigure(encoding="utf-8")
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
