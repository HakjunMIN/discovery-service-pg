import json
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Any
from uuid import uuid4

import httpx

from .auth import token_provider
from .config import validate_scope
from .contracts import WorkshopConfig
from .discovery import request_digest
from .runs import save_json


def require_writes(config: WorkshopConfig) -> None:
    validate_scope(config)
    if not config.allow_writes:
        raise ValueError("allow_writes=false: Azure 변경·과금 작업은 비활성화되어 있습니다.")


def _contains_tags(actual: object, expected: list[object]) -> bool:
    if not isinstance(actual, list) or any(
        not isinstance(tag, dict)
        or not isinstance(tag.get("key"), str)
        or not isinstance(tag.get("value"), str)
        for tag in [*actual, *expected]
    ):
        return False
    observed = {tag["key"]: tag["value"] for tag in actual}
    return len(observed) == len(actual) and all(tag in actual for tag in expected)


def contains_fields(actual: object, expected: object) -> bool:
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            key in actual
            and (
                _contains_tags(actual[key], value)
                if key == "tags" and isinstance(value, list)
                else contains_fields(actual[key], value)
            )
            for key, value in expected.items()
        )
    return actual == expected


class ServiceClient:
    """GA data-plane requests with durable one-shot writes, not a retrying SDK."""

    def __init__(
        self,
        config: WorkshopConfig,
        *,
        bookshelf: bool = False,
        token: Callable[[], str] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        validate_scope(config)
        self.config = config
        self.endpoint = (
            config.bookshelf_endpoint if bookshelf else config.workspace_endpoint
        ).rstrip("/")
        if not self.endpoint:
            raise ValueError("verified service endpoint is required")
        self.token = token or token_provider(config, "discovery")
        self.http = httpx.Client(transport=transport, timeout=30, follow_redirects=False)

    def __enter__(self) -> "ServiceClient":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.http.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        body: Mapping[str, object] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        if not path.startswith("/") or "?" in path or "#" in path:
            raise ValueError("service requests require a scoped path")
        return self.http.request(
            method,
            self.endpoint + path,
            params={"api-version": self.config.api_version},
            headers={"Authorization": f"Bearer {self.token()}", **(headers or {})},
            json=dict(body) if body is not None else None,
        )

    def get(self, path: str) -> dict[str, Any] | None:
        response = self.request("GET", path)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("service response must be an object")
        return data

    def journal(
        self, path: Path, method: str, route: str, body: Mapping[str, object]
    ) -> dict[str, Any] | None:
        if not path.exists():
            return None
        state = json.loads(path.read_text(encoding="utf-8"))
        expected = {
            "method": method,
            "url": self.endpoint + route,
            "api_version": self.config.api_version,
            "body": dict(body),
        }
        if not isinstance(state, dict) or state.get("request_digest") != request_digest(expected):
            raise ValueError(f"journal request/scope mismatch: {path}")
        return state

    def submit_once(
        self,
        method: str,
        route: str,
        body: Mapping[str, object],
        journal: Path,
        *,
        content_type: str = "application/json",
    ) -> dict[str, Any]:
        require_writes(self.config)
        existing = self.journal(journal, method, route, body)
        if existing is not None:
            if existing.get("state") == "accepted":
                return existing
            raise RuntimeError(f"uncertain or rejected request; inspect {journal}; not resubmitted")
        request = {
            "method": method,
            "url": self.endpoint + route,
            "api_version": self.config.api_version,
            "body": dict(body),
        }
        state: dict[str, Any] = {
            "request": request,
            "request_digest": request_digest(request),
            "request_id": str(uuid4()),
            "submitted_at": datetime.now(UTC).isoformat(),
            "state": "uncertain",
        }
        journal.parent.mkdir(parents=True, exist_ok=True)
        journal.touch(exist_ok=False)
        save_json(journal, state)
        try:
            response = self.request(
                method,
                route,
                body=body,
                headers={
                    "Content-Type": content_type,
                    "x-ms-client-request-id": state["request_id"],
                },
            )
        except httpx.TransportError:
            raise RuntimeError(f"uncertain request: {journal}; not resubmitted") from None
        if response.status_code >= 500 or response.status_code in {408, 429}:
            raise RuntimeError(f"uncertain request HTTP {response.status_code}: {journal}")
        if not response.is_success:
            save_json(journal, {**state, "state": "rejected", "http_status": response.status_code})
            response.raise_for_status()
        try:
            data = response.json() if response.content else {}
            if not isinstance(data, dict):
                raise ValueError("response must be an object")
        except ValueError:
            raise RuntimeError(f"uncertain response: {journal}") from None
        accepted = {
            **state,
            "state": "accepted",
            "response": data,
            "http_status": response.status_code,
            "operation_url": response.headers.get("Operation-Location", ""),
        }
        save_json(journal, accepted)
        return accepted

    def check_owned(
        self,
        existing: dict[str, Any] | None,
        journal: Path,
        method: str,
        route: str,
        body: Mapping[str, object],
    ) -> None:
        state = self.journal(journal, method, route, body)
        if existing is not None and (state is None or not contains_fields(existing, dict(body))):
            raise ValueError(f"unowned resource or changed definition: {route}")
        if existing is None and state is not None:
            raise RuntimeError(f"uncertain or missing previously requested resource: {journal}")

    def ensure_named(
        self,
        read_route: str,
        method: str,
        route: str,
        body: Mapping[str, object],
        journal: Path,
        *,
        content_type: str = "application/json",
    ) -> dict[str, Any]:
        existing = self.get(read_route)
        self.check_owned(existing, journal, method, route, body)
        if existing is not None:
            return existing
        self.submit_once(method, route, body, journal, content_type=content_type)
        observed = self.get(read_route)
        if observed is None or not contains_fields(observed, dict(body)):
            raise RuntimeError(f"resource not yet observed with requested definition: {read_route}")
        return observed
