import re
from collections.abc import Callable, Iterable
from dataclasses import replace
from pathlib import Path
from typing import Protocol
from uuid import uuid4

import httpx
from azure.identity import AzureCliCredential
from azure.storage.blob import ContainerClient

from .auth import token_provider
from .config import validate_scope
from .contracts import RunReceipt, WorkshopConfig
from .discovery import asset_uri, validate_receipt


class BlobStore(Protocol):
    def names(self, prefix: str) -> Iterable[str]: ...

    def read(self, name: str) -> Iterable[bytes]: ...

    def write(self, name: str, source: Path) -> None: ...


class AzureBlobs:
    def __init__(self, client: ContainerClient) -> None:
        self.client = client

    def names(self, prefix: str) -> Iterable[str]:
        return (
            item.name
            for item in self.client.list_blobs(name_starts_with=prefix, include=["metadata"])
            if (item.metadata or {}).get("hdi_isfolder") != "true"
        )

    def read(self, name: str) -> Iterable[bytes]:
        return self.client.download_blob(name).chunks()

    def write(self, name: str, source: Path) -> None:
        with source.open("rb") as stream:
            self.client.upload_blob(name, stream, overwrite=False)


def safe_relative(value: str) -> str:
    parts = value.split("/")
    if not parts or any(
        not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", part)
        or part.endswith(".")
        or re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?", part, re.IGNORECASE)
        for part in parts
    ):
        raise ValueError("unsafe relative storage path")
    return "/".join(parts)


def resolve_location(
    config: WorkshopConfig,
    token: Callable[[], str],
    transport: httpx.BaseTransport | None = None,
) -> tuple[str, str, str]:
    validate_scope(config)
    if not config.output_asset_id or not config.blob_container:
        raise ValueError("output asset와 blob container 설정이 필요합니다.")
    with httpx.Client(transport=transport, timeout=30, follow_redirects=False) as client:
        responses = []
        for resource_id in (config.output_container_id, config.output_asset_id):
            response = client.get(
                "https://management.azure.com" + resource_id,
                params={"api-version": config.api_version},
                headers={"Authorization": "Bearer " + token()},
            )
            response.raise_for_status()
            responses.append(response.json())
    store = responses[0]["properties"]["storageStore"]
    if store["kind"] != "AzureStorageBlob":
        raise ValueError("Only AzureStorageBlob is supported for this workshop.")
    account_id = store["storageAccountId"]
    match = re.fullmatch(
        r"/subscriptions/"
        + re.escape(config.subscription_id)
        + r"/resourceGroups/[^/]+/providers/Microsoft\.Storage/storageAccounts/([a-z0-9]{3,24})",
        account_id,
        re.IGNORECASE,
    )
    if not match:
        raise ValueError("Storage account가 승인된 subscription 범위를 벗어났습니다.")
    path = safe_relative(responses[1]["properties"]["path"].rstrip("/"))
    container, _, prefix = path.partition("/")
    if container != config.blob_container:
        raise ValueError("Asset blob container가 승인된 container와 다릅니다.")
    return f"https://{match.group(1).lower()}.blob.core.windows.net", container, prefix


def _connect(config: WorkshopConfig) -> tuple[AzureBlobs, str]:
    endpoint, container, prefix = resolve_location(config, token_provider(config, "arm"))
    client = ContainerClient(
        endpoint,
        container,
        credential=AzureCliCredential(tenant_id=config.tenant_id),
        retry_total=0,
    )
    return AzureBlobs(client), prefix


def upload_inputs(
    config: WorkshopConfig,
    source: Path,
    *,
    request_id: str | None = None,
    connection: tuple[BlobStore, str] | None = None,
) -> str:
    validate_scope(config)
    if not config.allow_writes:
        raise ValueError("allow_writes=false: 업로드가 비활성화되어 있습니다.")
    request_id = request_id or str(uuid4())
    uri = asset_uri(config, request_id, "inputs")
    files = sorted(source.rglob("*"))
    total = 0
    selected = []
    for path in files:
        if path.is_symlink():
            raise ValueError("symlink inputs are not permitted")
        if path.is_file():
            relative = safe_relative(path.relative_to(source).as_posix())
            total += path.stat().st_size
            selected.append((path, relative))
    if not selected or len(selected) > 100 or total > 32 * 1024 * 1024:
        raise ValueError("input bundle exceeds 100 files/32 MiB or is empty")
    store, prefix = connection if connection is not None else _connect(config)
    try:
        root = "/".join(filter(None, (prefix, request_id, "inputs")))
        for path, relative in selected:
            store.write(root + "/" + relative, path)
    finally:
        if connection is None and isinstance(store, AzureBlobs):
            store.client.close()
    return uri


def download_outputs(
    config: WorkshopConfig,
    receipt: RunReceipt,
    destination: Path,
    *,
    connection: tuple[BlobStore, str] | None = None,
) -> list[Path]:
    validate_scope(config)
    validate_receipt(config, receipt)
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite outputs: {destination}")
    store, prefix = connection if connection is not None else _connect(config)
    root = "/".join(filter(None, (prefix, receipt.request_id, "outputs"))) + "/"
    try:
        return _download_prefix(store, root, destination)
    finally:
        if connection is None and isinstance(store, AzureBlobs):
            store.client.close()


def download_asset(config: WorkshopConfig, asset_id: str, destination: Path) -> list[Path]:
    scoped = replace(config, output_asset_id=asset_id)
    validate_scope(scoped)
    safe_relative(asset_id.rsplit("/", 1)[-1])
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite outputs: {destination}")
    store, prefix = _connect(scoped)
    try:
        return _download_prefix(store, prefix.rstrip("/") + "/" if prefix else "", destination)
    finally:
        if isinstance(store, AzureBlobs):
            store.client.close()


def _download_prefix(store: BlobStore, root: str, destination: Path) -> list[Path]:
    written = []
    total = 0
    names = []
    for name in store.names(root):
        if not name.startswith(root):
            raise ValueError("Blob escaped approved run prefix")
        relative = safe_relative(name[len(root) :])
        names.append((name, relative))
        if len(names) > 100:
            raise ValueError("output exceeds 100 files")
    if not names:
        raise ValueError("Discovery output prefix에 결과 파일이 없습니다.")
    destination.mkdir(parents=True)
    for name, relative in names:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            for chunk in store.read(name):
                total += len(chunk)
                if total > 64 * 1024 * 1024:
                    raise ValueError("output exceeds 64 MiB")
                stream.write(chunk)
        written.append(target)
    return written
