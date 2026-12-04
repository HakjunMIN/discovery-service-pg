import hashlib
import json
import math
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from types import TracebackType
from typing import Any
from uuid import UUID

import httpx

from .config import validate_scope
from .contracts import (
    CancellationUnconfirmed,
    RunReceipt,
    RunStatus,
    SubmissionUncertain,
    WorkshopConfig,
)

RUN_COMMAND = "python3 /inputs/driver.py run --input /inputs --output /outputs --timeout 300"
GEOMETRY_COMMAND = "python3 -I /inputs/geometry.py --input /inputs --output /outputs"
ALLOWED_COMMANDS = frozenset({RUN_COMMAND, GEOMETRY_COMMAND})


def asset_uri(config: WorkshopConfig, request_id: str, folder: str) -> str:
    if str(UUID(request_id)) != request_id or folder not in {"inputs", "outputs"}:
        raise ValueError("invalid run path")
    if not config.output_asset_id:
        raise ValueError("output_asset_id: 진행자의 실습 배포 설정이 필요합니다.")
    return f"discovery://storageassets{config.output_asset_id}/paths/{request_id}/{folder}"


def request_digest(payload: Mapping[str, object]) -> str:
    serialized = json.dumps(dict(payload), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(serialized.encode()).hexdigest()


def build_payload(
    config: WorkshopConfig, request_id: str, input_uri: str, command: str = RUN_COMMAND
) -> dict[str, object]:
    if command not in ALLOWED_COMMANDS:
        raise ValueError("승인되지 않은 실행 command입니다.")
    return {
        "toolId": config.tool_id,
        "command": command,
        "nodePoolIds": [config.nodepool_id],
        "infraOverrides": {
            "cpu": "2",
            "ram": "4Gi",
            "gpu": "0",
            "replicaCount": 1,
            "imageUri": config.image_uri,
        },
        "inputData": [{"mountPath": "/inputs", "storageUri": input_uri}],
        "outputData": [
            {"mountPath": "/outputs", "storageUri": asset_uri(config, request_id, "outputs")}
        ],
    }


def validate_receipt(config: WorkshopConfig, receipt: RunReceipt) -> None:
    UUID(receipt.operation_id)
    if receipt.workspace_id != config.workspace_id or receipt.project != config.project:
        raise ValueError("receipt가 현재 workspace/project와 다릅니다.")
    if receipt.output_uri != asset_uri(config, receipt.request_id, "outputs"):
        raise ValueError("receipt output container/asset/path가 승인 범위를 벗어났습니다.")


class DiscoveryClient:
    def __init__(
        self,
        config: WorkshopConfig,
        token: Callable[[], str],
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        validate_scope(config)
        self.config = config
        self.token = token
        self.http = httpx.Client(transport=transport, timeout=30, follow_redirects=False)
        self.base = config.workspace_endpoint.rstrip("/") + f"/tools/projects/{config.project}"

    def __enter__(self) -> "DiscoveryClient":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.http.close()

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token()}"}

    def submit(self, payload: Mapping[str, object], request_id: str) -> RunReceipt:
        if not self.config.allow_writes:
            raise ValueError("allow_writes=false: 제출이 비활성화되어 있습니다.")
        if not all((self.config.tool_id, self.config.nodepool_id, self.config.image_uri)):
            raise ValueError("실습 tool/nodepool/pinned image 설정이 필요합니다.")
        command = payload.get("command")
        if not isinstance(command, str) or command not in ALLOWED_COMMANDS:
            raise ValueError("승인된 bounded command만 제출할 수 있습니다.")
        expected = build_payload(
            self.config, request_id, asset_uri(self.config, request_id, "inputs"), command
        )
        if dict(payload) != expected:
            raise ValueError(
                "승인된 bounded MD command/resources/storage mounts만 제출할 수 있습니다."
            )
        digest = request_digest(payload)
        headers = {**self._headers(), "x-ms-client-request-id": request_id}
        submitted_at = datetime.now(UTC).isoformat()
        try:
            response = self.http.post(
                self.base + ":run",
                params={"api-version": self.config.api_version},
                headers=headers,
                json=dict(payload),
            )
        except httpx.TransportError:
            raise SubmissionUncertain(request_id, digest) from None
        if response.status_code >= 500 or response.status_code in {408, 429}:
            raise SubmissionUncertain(request_id, digest)
        response.raise_for_status()
        try:
            data = response.json()
            operation_id = data["id"]
            if not isinstance(operation_id, str):
                raise ValueError("operation ID must be a string")
            UUID(operation_id)
            if data["status"] not in {"NotStarted", "Running", "Succeeded", "Failed", "Canceled"}:
                raise ValueError("unknown state")
        except (ValueError, KeyError, TypeError, AttributeError):
            raise SubmissionUncertain(request_id, digest) from None
        return RunReceipt(
            operation_id,
            request_id,
            digest,
            self.config.workspace_id,
            self.config.project,
            asset_uri(self.config, request_id, "outputs"),
            submitted_at,
        )

    def _get(self, url: str, deadline: float) -> dict[str, Any]:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Discovery 상태 조회 기한 초과; 작업 중지를 의미하지 않습니다.")
            response = self.http.get(
                url,
                params={"api-version": self.config.api_version},
                headers=self._headers(),
                timeout=min(remaining, 30),
            )
            if response.status_code not in {429, 503}:
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict):
                    raise ValueError("Discovery 상태 응답이 JSON object가 아닙니다.")
                return data
            retry_after = response.headers.get("Retry-After", "1")
            try:
                delay = float(retry_after)
            except ValueError:
                delay = parsedate_to_datetime(retry_after).timestamp() - time.time()
            if not math.isfinite(delay):
                raise ValueError("invalid Retry-After")
            delay = max(0.1, delay)
            if delay >= deadline - time.monotonic():
                raise TimeoutError("Retry-After가 상태 조회 기한을 초과합니다.")
            time.sleep(delay)

    def status(self, receipt: RunReceipt, *, deadline: float | None = None) -> RunStatus:
        validate_receipt(self.config, receipt)
        data = self._get(
            self.base + f"/operations/{receipt.operation_id}",
            deadline if deadline is not None else time.monotonic() + 30,
        )
        state = data.get("status")
        if data.get("id") != receipt.operation_id or state not in {
            "NotStarted",
            "Running",
            "Succeeded",
            "Failed",
            "Canceled",
        }:
            raise ValueError("Discovery operation ID 또는 상태가 예상과 다릅니다.")
        return RunStatus(receipt.operation_id, str(state), data)

    def cancel(self, receipt: RunReceipt) -> RunStatus:
        validate_receipt(self.config, receipt)
        if not self.config.allow_writes:
            raise ValueError("allow_writes=false: 취소가 비활성화되어 있습니다.")
        try:
            response = self.http.post(
                self.base + f"/operations/{receipt.operation_id}:cancel",
                params={"api-version": self.config.api_version},
                headers=self._headers(),
                json={},
            )
            if response.status_code != 202:
                raise CancellationUnconfirmed(receipt.operation_id)
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                status = self.status(receipt, deadline=deadline)
                if status.terminal:
                    return status
                time.sleep(min(2, max(0, deadline - time.monotonic())))
        except (httpx.HTTPError, TimeoutError, ValueError):
            raise CancellationUnconfirmed(receipt.operation_id) from None
        raise CancellationUnconfirmed(receipt.operation_id)
