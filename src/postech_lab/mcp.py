import json
from collections.abc import Callable, Mapping
from types import TracebackType
from typing import Any, Self

import httpx

from .auth import token_provider
from .contracts import WorkshopConfig

MCP_ENDPOINT = "https://mcp.discovery.azure.com/mcp"
PROTOCOL_VERSION = "2025-03-26"
JsonObject = dict[str, Any]


class McpError(RuntimeError):
    pass


class McpSession:
    def __init__(
        self,
        config: WorkshopConfig,
        token: Callable[[], str] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.config = config
        self._token = token or token_provider(config, "discovery")
        self._client = httpx.Client(transport=transport, timeout=60, follow_redirects=False)
        self._session_id: str | None = None
        self._initialized = False
        self._request_id = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._client.close()

    def _send(
        self, method: str, params: Mapping[str, object] | None = None, *, notify: bool = False
    ) -> JsonObject:
        self._request_id += 1
        request_id = self._request_id
        message: JsonObject = {"jsonrpc": "2.0", "method": method}
        if not notify:
            message["id"] = request_id
        if params is not None:
            message["params"] = params
        headers = {
            "Authorization": f"Bearer {self._token()}",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": PROTOCOL_VERSION,
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        try:
            response = self._client.post(MCP_ENDPOINT, headers=headers, json=message)
        except httpx.RequestError:
            raise McpError(
                "Discovery MCP 응답을 확인하지 못했습니다. "
                "변경 요청은 반영되었을 수 있으므로 재제출하지 말고 상태를 조회하세요."
            ) from None
        if not response.is_success:
            request_reference = response.headers.get("x-ms-request-id", "unavailable")
            raise McpError(
                f"Discovery MCP HTTP {response.status_code}; request-id={request_reference}. "
                "개인 Azure 로그인과 지정 리소스 권한을 확인하세요."
            )
        if session_id := response.headers.get("Mcp-Session-Id"):
            self._session_id = session_id
        if notify:
            return {}
        payloads: list[JsonObject] = []
        try:
            if "text/event-stream" in response.headers.get("content-type", ""):
                for event in response.text.replace("\r\n", "\n").split("\n\n"):
                    data = "\n".join(
                        line[5:].lstrip() for line in event.splitlines() if line.startswith("data:")
                    )
                    if data:
                        payloads.append(_object(json.loads(data)))
            else:
                payloads.append(_object(response.json()))
        except (ValueError, TypeError):
            raise McpError("Discovery MCP 응답이 올바른 JSON/SSE 형식이 아닙니다.") from None
        for payload in payloads:
            if payload.get("id") != request_id:
                continue
            if "error" in payload:
                error = _object(payload["error"])
                raise McpError(f"Discovery MCP protocol error: code={error.get('code')}")
            return _object(payload.get("result"))
        raise McpError("현재 요청 ID에 대응하는 Discovery MCP 응답이 없습니다.")

    def initialize(self) -> JsonObject:
        result = self._send(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "postech-discovery-lab", "version": "0.1.0"},
            },
        )
        if result.get("protocolVersion") != PROTOCOL_VERSION:
            raise McpError("지원되지 않는 MCP protocol version입니다.")
        self._send("notifications/initialized", notify=True)
        self._initialized = True
        return result

    def list_tools(self) -> list[JsonObject]:
        if not self._initialized:
            self.initialize()
        tools: list[JsonObject] = []
        cursors: set[str] = set()
        params: JsonObject = {}
        while True:
            result = self._send("tools/list", params)
            items = result.get("tools")
            if not isinstance(items, list):
                raise McpError("Discovery MCP tools 목록이 없습니다.")
            tools.extend(_object(item) for item in items)
            cursor = result.get("nextCursor")
            if cursor is None:
                return tools
            if not isinstance(cursor, str) or cursor in cursors:
                raise McpError("Discovery MCP 페이지 cursor가 잘못되었습니다.")
            cursors.add(cursor)
            params = {"cursor": cursor}

    def call_tool(
        self, name: str, arguments: Mapping[str, object], *, execute: bool = False
    ) -> JsonObject:
        for key, expected in self.config.scope_arguments().items():
            if key in arguments and arguments[key] != expected:
                raise McpError(f"{key}: 지정된 실습 범위를 벗어난 요청입니다.")
        read_only = name.startswith(("Get", "List")) or name == "Ping"
        if not read_only and not (self.config.allow_writes and execute):
            raise McpError("변경·과금 요청에는 allow_writes=true와 명시적 실행 승인이 필요합니다.")
        if not self._initialized:
            self.initialize()
        result = self._send("tools/call", {"name": name, "arguments": dict(arguments)})
        if result.get("isError"):
            raise McpError(f"Discovery {name} 도구가 실패했습니다 (isError=true).")
        if isinstance(result.get("structuredContent"), dict):
            _service_result(result["structuredContent"])
        for item in result.get("content", []):
            if not isinstance(item, dict) or item.get("type") != "text":
                continue
            try:
                body = json.loads(item["text"])
            except json.JSONDecodeError:
                continue
            if isinstance(body, dict):
                _service_result(body)
        return result


def _object(value: object) -> JsonObject:
    if not isinstance(value, dict):
        raise McpError("Discovery MCP JSON object가 필요합니다.")
    return value


def _service_result(value: object) -> JsonObject:
    result = _object(value)
    if result.get("error") is True or (
        isinstance(result.get("statusCode"), int) and result["statusCode"] >= 400
    ):
        raise McpError(
            f"Discovery service error: HTTP {result.get('statusCode', 'unknown')}; "
            f"{result.get('message', 'request failed')}"
        )
    return result


def tool_json(result: JsonObject) -> JsonObject:
    if result.get("isError"):
        raise McpError("Discovery 도구 실행에 실패했습니다 (isError=true).")
    if isinstance(result.get("structuredContent"), dict):
        return _service_result(result["structuredContent"])
    content = result.get("content")
    if not isinstance(content, list):
        raise McpError("Discovery 도구 결과 content가 없습니다.")
    for item in content:
        if isinstance(item, dict) and item.get("type") == "text":
            try:
                return _service_result(json.loads(item["text"]))
            except (json.JSONDecodeError, KeyError, TypeError):
                raise McpError("Discovery 도구 결과를 JSON으로 해석할 수 없습니다.") from None
    raise McpError("Discovery 도구 결과에 JSON text가 없습니다.")
