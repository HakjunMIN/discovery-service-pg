import re
import tomllib
from dataclasses import fields
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from .contracts import WorkshopConfig


def validate_scope(config: WorkshopConfig) -> None:
    UUID(config.tenant_id)
    UUID(config.subscription_id)
    prefix = f"/subscriptions/{config.subscription_id}/resourceGroups/"
    resource_types = {
        "workspace_id": r"workspaces/[^/]+",
        "tool_id": r"tools/[^/]+",
        "nodepool_id": r"supercomputers/[^/]+/nodePools/[^/]+",
        "input_asset_id": r"storageContainers/[^/]+/storageAssets/[^/]+",
        "output_container_id": r"storageContainers/[^/]+",
        "output_asset_id": r"storageContainers/[^/]+/storageAssets/[^/]+",
        "corpus_asset_id": r"storageContainers/[^/]+/storageAssets/[^/]+",
        "indexing_nodepool_id": r"supercomputers/[^/]+/nodePools/[^/]+",
    }
    for field, resource_type in resource_types.items():
        value = getattr(config, field)
        if not value and field != "workspace_id":
            continue
        if not value.lower().startswith(prefix.lower()):
            raise ValueError(f"{field}: configured subscription 범위를 벗어났습니다.")
        pattern = re.escape(prefix) + r"[^/]+/providers/Microsoft\.Discovery/" + resource_type
        if not re.fullmatch(pattern, value, re.IGNORECASE) or any(
            part in (".", "..") for part in value.split("/")
        ):
            raise ValueError(f"{field}: 올바른 Discovery ARM resource ID가 필요합니다.")
    endpoint = urlsplit(config.workspace_endpoint)
    if (
        endpoint.scheme != "https"
        or endpoint.username is not None
        or endpoint.password is not None
        or endpoint.port is not None
        or endpoint.query
        or endpoint.fragment
        or endpoint.path not in ("", "/")
        or not re.fullmatch(
            r"[a-z0-9][a-z0-9-]*\.workspace\.discovery\.azure\.com", endpoint.hostname or ""
        )
    ):
        raise ValueError(
            "workspace_endpoint: ARM에서 확인한 Discovery HTTPS endpoint가 필요합니다."
        )
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{2,23}", config.project):
        raise ValueError("project: 3~24자의 영문·숫자·하이픈 프로젝트 이름이 필요합니다.")
    if config.api_version != "2026-06-01":
        raise ValueError("api_version: 검증된 2026-06-01만 지원합니다.")
    if config.output_asset_id and (
        not config.output_container_id
        or config.output_asset_id.rsplit("/storageAssets/", 1)[0].lower()
        != config.output_container_id.lower()
    ):
        raise ValueError("output_asset_id: 승인된 output container의 asset이 필요합니다.")
    if config.image_uri and not re.fullmatch(
        r"[a-z0-9]+\.azurecr\.io/[a-z0-9][a-z0-9._/-]*@sha256:[a-f0-9]{64}",
        config.image_uri,
    ):
        raise ValueError("image_uri: 진행자가 검증한 ACR image@sha256 digest가 필요합니다.")
    for name in ("bookshelf_name", "knowledge_base_name"):
        value = getattr(config, name)
        if value and not re.fullmatch(r"[a-zA-Z0-9-]{1,24}", value):
            raise ValueError(f"{name}: 1~24자의 영문·숫자·하이픈 이름이 필요합니다.")
    if config.bookshelf_endpoint:
        bookshelf = urlsplit(config.bookshelf_endpoint)
        if (
            bookshelf.scheme != "https"
            or bookshelf.netloc != f"{config.bookshelf_name}.bookshelf.discovery.azure.com"
            or bookshelf.path not in ("", "/")
            or bookshelf.query
            or bookshelf.fragment
        ):
            raise ValueError("bookshelf_endpoint: 확인한 Bookshelf HTTPS endpoint가 필요합니다.")
    if config.bookshelf_identity_id and not re.fullmatch(
        re.escape(prefix)
        + r"[^/]+/providers/Microsoft\.ManagedIdentity/userAssignedIdentities/[a-zA-Z0-9_-]+",
        config.bookshelf_identity_id,
        re.IGNORECASE,
    ):
        raise ValueError("bookshelf_identity_id: 같은 구독의 managed identity가 필요합니다.")


def load_config(path: Path) -> WorkshopConfig:
    with path.open("rb") as stream:
        raw = tomllib.load(stream)
    required = ("tenant_id", "subscription_id", "workspace_id", "workspace_endpoint", "project")
    for key in required:
        if not isinstance(raw.get(key), str) or not raw[key].strip():
            raise ValueError(f"{key}: 진행자가 제공한 설정을 확인하세요.")
    known = {field.name for field in fields(WorkshopConfig)}
    for key, value in raw.items():
        if key not in known:
            raise ValueError(f"알 수 없는 설정: {key}")
        if key == "allow_writes":
            if not isinstance(value, bool):
                raise ValueError("allow_writes: true 또는 false가 필요합니다.")
        elif not isinstance(value, str):
            raise ValueError(f"{key}: 문자열이 필요합니다.")
    result = WorkshopConfig(**raw)
    validate_scope(result)
    return result
