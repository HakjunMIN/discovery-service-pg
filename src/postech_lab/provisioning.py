import argparse
import copy
import hashlib
import json
import re
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

import httpx

from .auth import token_provider
from .contracts import (
    ApprovalMismatch,
    DeploymentManifest,
    DeploymentPlan,
    ManagedResource,
    ResourceChange,
)
from .runs import save_json

DISCOVERY_API = "2026-06-01"
COST_CATEGORIES = {
    "bookshelf-search",
    "bookshelf-sql",
    "bookshelf-container-apps",
    "indexing-compute",
    "indexing-models",
    "runtime-compute",
    "storage-network-logs",
    "existing-workspace-models",
}
CHECKS = {
    "image_digest",
    "dedicated_search_subnet",
    "private_endpoint_capacity",
    "identity_region_and_blob_access",
    "indexing_vm_quota",
    "bookshelf_model_quota",
    "network_policy",
    "role_definitions",
    "managed_dependencies",
}
REFERENCE_TYPES = {
    "workspace_id": r"Microsoft\.Discovery/workspaces/[^/]+",
    "storage_account_id": r"Microsoft\.Storage/storageAccounts/[^/]+",
    "nodepool_id": r"Microsoft\.Discovery/supercomputers/[^/]+/nodePools/[^/]+",
    "chat_model_id": r"Microsoft\.Discovery/workspaces/[^/]+/chatModelDeployments/[^/]+",
    "private_endpoint_subnet_id": r"Microsoft\.Network/virtualNetworks/[^/]+/subnets/[^/]+",
    "search_subnet_id": r"Microsoft\.Network/virtualNetworks/[^/]+/subnets/[^/]+",
    "identity_id": r"Microsoft\.ManagedIdentity/userAssignedIdentities/[^/]+",
    "indexing_nodepool_id": r"Microsoft\.Discovery/supercomputers/[^/]+/nodePools/[^/]+",
}


def _decimal(value: object) -> Decimal:
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError("finite nonnegative amount required")
    return result


def _datetime(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError("timezone required")
    return result


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _costs(raw: dict[str, Any], blockers: list[str]) -> tuple[list[dict[str, Any]], str | None]:
    try:
        hours = (
            Decimal(
                str((_datetime(raw["cleanup_at"]) - _datetime(raw["starts_at"])).total_seconds())
            )
            / 3600
        )
        if hours <= 0:
            raise ValueError("cleanup must follow creation")
    except (KeyError, ValueError):
        blockers.append("retention: explicit creation and cleanup timestamps required")
        hours = None
    rows = copy.deepcopy(raw.get("costs", []))
    missing = COST_CATEGORIES - {row.get("category") for row in rows}
    if missing:
        blockers.append("cost categories missing: " + ", ".join(sorted(missing)))
    total = Decimal(0)
    complete = hours is not None and not missing
    for row in rows:
        try:
            if not all(
                row.get(key)
                for key in ("source", "observed_at", "sku", "billing_unit", "assumptions")
            ):
                raise ValueError("price provenance required")
            _datetime(row["observed_at"])
            duration = hours if row["hours"] == "retention" else _decimal(row["hours"])
            if duration is None:
                raise ValueError("retention unknown")
            amount = _decimal(row["rate_usd"]) * _decimal(row["quantity"]) * duration
            row.update(currency="USD", billed_hours=str(duration), estimated_usd=str(amount))
            total += amount
        except (KeyError, ValueError, InvalidOperation):
            complete = False
            blockers.append(f"cost unknown: {row.get('category', 'unnamed')}")
    try:
        budget = _decimal(raw["budget_usd"])
        if complete and total > budget:
            blockers.append("estimated cost exceeds approved budget")
    except (KeyError, ValueError, InvalidOperation):
        blockers.append("budget_usd: final additional Azure budget is undecided")
    return rows, str(total) if complete else None


def _api(resource_id: str) -> str:
    provider = re.split("/providers/", resource_id, flags=re.IGNORECASE)[-1].split("/")[0].lower()
    versions = {
        "microsoft.discovery": DISCOVERY_API,
        "microsoft.storage": "2025-06-01",
        "microsoft.network": "2024-05-01",
        "microsoft.managedidentity": "2023-01-31",
        "microsoft.authorization": "2022-04-01",
    }
    return versions[provider]


def _validate_id(resource_id: str) -> None:
    if not re.fullmatch(r"/[A-Za-z0-9._()/\-]+", resource_id) or any(
        part in {"", ".", ".."} for part in resource_id.split("/")[1:]
    ):
        raise ValueError("invalid ARM resource ID")


def collect_retail_price(
    region: str,
    meter_id: str,
    *,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    if not re.fullmatch(r"[a-z0-9-]+|Global", region) or not re.fullmatch(r"[a-z0-9-]+", meter_id):
        raise ValueError("explicit region and meter identifier required")
    source = "https://prices.azure.com/api/retail/prices"
    query = f"armRegionName eq '{region}' and meterId eq '{meter_id}'"
    with httpx.Client(transport=transport, timeout=30, follow_redirects=False) as http:
        response = http.get(source, params={"$filter": query, "currencyCode": "USD"})
        response.raise_for_status()
        data = response.json()
    if data.get("NextPageLink"):
        raise ValueError("price result is paginated; narrow the meter before estimating")
    rows = [
        row
        for row in data["Items"]
        if row.get("type") == "Consumption"
        and row.get("meterId") == meter_id
        and row.get("armRegionName") == region
        and row.get("currencyCode") == "USD"
    ]
    prices = {(str(_decimal(row["retailPrice"])), row["unitOfMeasure"]) for row in rows}
    if len(prices) != 1:
        raise ValueError("price missing or ambiguous; never treated as zero")
    rate, unit = next(iter(prices))
    return {
        "rate_usd": rate,
        "billing_unit": unit,
        "currency": "USD",
        "source": str(response.request.url),
        "observed_at": datetime.now(UTC).isoformat(),
        "meter_id": meter_id,
        "region": region,
        "records": rows,
    }


def _local_json(config_path: Path, relative_path: str) -> Any:
    path = (config_path.parent / relative_path).resolve()
    if not path.is_relative_to(config_path.parent.resolve()):
        raise ValueError("local inputs must be beside the ignored instructor config")
    return json.loads(path.read_text(encoding="utf-8"))


def plan_deployment(inventory: Mapping[str, object], config_path: Path) -> DeploymentPlan:
    with config_path.open("rb") as stream:
        raw = tomllib.load(stream)
    UUID(raw["tenant_id"])
    prefix = raw["prefix"]
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,13}", prefix):
        raise ValueError("prefix: 3-14 lowercase name characters required")
    teams = raw["teams"]
    if (
        not teams
        or len(set(teams)) != len(teams)
        or any(
            not isinstance(team, str) or not re.fullmatch(r"[a-z0-9]{1,8}", team) for team in teams
        )
    ):
        raise ValueError("teams: distinct 1-8 character names required")
    image = raw["image_uri"]
    if not re.fullmatch(r"[a-z0-9]+\.azurecr\.io/[a-z0-9._/-]+@sha256:[a-f0-9]{64}", image):
        raise ValueError("verified digest-pinned ACR image required")
    refs = raw["references"]
    workspace = refs["workspace_id"]
    match = re.fullmatch(
        r"(/subscriptions/[^/]+/resourceGroups/[^/]+)/providers/Microsoft.Discovery/workspaces/[^/]+",
        workspace,
        re.IGNORECASE,
    )
    if not match:
        raise ValueError("workspace ARM resource ID required")
    root = match[1]
    resources = inventory.get("resources")
    checks = inventory.get("checks")
    if not isinstance(resources, dict) or not isinstance(checks, dict):
        raise ValueError("inventory.resources and inventory.checks must be objects")
    blockers: list[str] = []
    changes: list[ResourceChange] = []
    prerequisites = {item["resource_id"]: item for item in raw.get("prerequisites", [])}
    allowed_prerequisites = {refs["search_subnet_id"], refs["indexing_nodepool_id"]}
    if not set(prerequisites).issubset(allowed_prerequisites):
        raise ValueError("only a dedicated Search subnet/indexing nodepool may be added")
    for key, resource_type in REFERENCE_TYPES.items():
        resource_id = refs[key]
        _validate_id(resource_id)
        if not re.fullmatch(
            re.escape(root) + "/providers/" + resource_type, resource_id, re.IGNORECASE
        ):
            raise ValueError(f"{key}: existing same-resource-group reference required")
        current = resources.get(resource_id)
        if resource_id in prerequisites:
            if current is not None:
                raise ValueError("prerequisite already exists; reuse it instead of updating it")
            body = _local_json(config_path, prerequisites[resource_id]["body_file"])
            if not isinstance(body, dict) or not isinstance(body.get("properties"), dict):
                raise ValueError("explicit prerequisite ARM body required")
            changes.append(ResourceChange("create", resource_id, _api(resource_id), body))
            continue
        if not isinstance(current, dict):
            blockers.append(f"missing existing resource: {key}")
            continue
        changes.append(
            ResourceChange("reuse", resource_id, _api(resource_id), copy.deepcopy(current))
        )
    for key in sorted(CHECKS):
        check = checks.get(key)
        if (
            not isinstance(check, dict)
            or check.get("passed") is not True
            or not check.get("evidence")
        ):
            blockers.append(f"prerequisite not verified: {key}")
    rows, total = _costs(raw, blockers)
    tags = {"discovery-workshop": prefix, "discovery-start": raw.get("starts_at", "")}
    location = raw["location"]

    def create(resource_id: str, properties: dict[str, Any], *, tagged: bool = True) -> None:
        body: dict[str, Any] = {"properties": properties}
        if tagged:
            body.update(location=location, tags=copy.deepcopy(tags))
        changes.append(ResourceChange("create", resource_id, _api(resource_id), body))

    def storage(name: str, asset: str) -> str:
        create(
            refs["storage_account_id"] + "/blobServices/default/containers/" + name,
            {
                "publicAccess": "None",
                "metadata": {
                    "discovery_workshop": prefix,
                    "discovery_start": raw.get("starts_at", ""),
                },
            },
            tagged=False,
        )
        container_id = root + "/providers/Microsoft.Discovery/storageContainers/" + name
        create(
            container_id,
            {
                "storageStore": {
                    "kind": "AzureStorageBlob",
                    "storageAccountId": refs["storage_account_id"],
                    "mountProtocol": "BlobfuseCaching",
                }
            },
        )
        create(
            container_id + "/storageAssets/" + asset,
            {"description": "Discovery workshop " + asset, "path": name},
        )
        return container_id

    common = storage(prefix + "-common", "inputs")
    create(
        common + "/storageAssets/corpus",
        {"description": "Discovery Bookshelf corpus only", "path": prefix + "-common/corpus"},
    )
    for team in teams:
        name = prefix + "-" + team
        output = storage(name, "runs")
        create(workspace + "/projects/" + name, {"storageContainerIds": [common, output]})
    definition = json.loads(
        (Path(__file__).parents[2] / "tools/md/tool.json").read_text(encoding="utf-8")
    )
    definition["name"] = prefix
    definition["infra"][0]["image"]["acr"] = image
    create(
        root + "/providers/Microsoft.Discovery/tools/" + prefix,
        {"definitionContent": definition, "version": definition["version"]},
    )
    if raw["public_network_access"] not in {"Enabled", "Disabled"}:
        raise ValueError("explicit public_network_access required")
    if raw["customer_managed_keys"] != "Disabled":
        raise ValueError("CMK requires a separate complete key-vault/identity deployment plan")
    create(
        root + "/providers/Microsoft.Discovery/bookshelves/" + prefix,
        {
            "publicNetworkAccess": raw["public_network_access"],
            "customerManagedKeys": raw["customer_managed_keys"],
            "privateEndpointSubnetId": refs["private_endpoint_subnet_id"],
            "searchSubnetId": refs["search_subnet_id"],
            "workloadIdentities": {refs["identity_id"]: {}},
        },
    )
    changes[-1].body["tags"]["indexSize"] = "small"
    if raw.get("groups_file"):
        groups = _local_json(config_path, raw["groups_file"])
        if (
            not isinstance(groups, dict)
            or set(groups) != set(teams)
            or len(set(groups.values())) != len(teams)
        ):
            raise ValueError("one distinct Entra group per configured team required")
        for team, principal in groups.items():
            if UUID(principal).int == 0:
                raise ValueError("real group object ID required")
            scopes = [
                (
                    workspace + "/projects/" + prefix + "-" + team,
                    "c883607b-5c40-4930-b09a-19f58ae1c538",
                ),
                (
                    root + "/providers/Microsoft.Discovery/tools/" + prefix,
                    "84c36cf8-7fcd-4453-af30-5f5b52b86732",
                ),
                (refs["chat_model_id"], "5e523d62-66de-4912-99be-6b009b7839cc"),
                (refs["nodepool_id"], "acdd72a7-3385-48ef-bd42-f606fba81ae7"),
                (
                    root + "/providers/Microsoft.Discovery/bookshelves/" + prefix,
                    "8ec773c5-7ce6-4b78-91d1-182f8faa536d",
                ),
                (common, "a51eacd1-6976-43ce-b6b6-83585e3639f0"),
                (
                    root
                    + "/providers/Microsoft.Discovery/storageContainers/"
                    + prefix
                    + "-"
                    + team,
                    "a51eacd1-6976-43ce-b6b6-83585e3639f0",
                ),
                (
                    refs["storage_account_id"]
                    + "/blobServices/default/containers/"
                    + prefix
                    + "-common",
                    "2a2b9908-6ea1-4ae2-8e65-a410df84e7d1",
                ),
                (
                    refs["storage_account_id"]
                    + "/blobServices/default/containers/"
                    + prefix
                    + "-"
                    + team,
                    "ba92f5b4-2d11-453d-a403-e96b0029c9fe",
                ),
            ]
            for scope, role in scopes:
                name = str(uuid5(NAMESPACE_URL, scope.lower() + principal + role))
                create(
                    scope + "/providers/Microsoft.Authorization/roleAssignments/" + name,
                    {
                        "principalId": principal,
                        "principalType": "Group",
                        "roleDefinitionId": root.split("/resourceGroups/")[0]
                        + "/providers/Microsoft.Authorization/roleDefinitions/"
                        + role,
                        "description": prefix + " workshop; " + raw.get("starts_at", ""),
                    },
                    tagged=False,
                )
    return DeploymentPlan(
        "deploy",
        raw["tenant_id"],
        prefix,
        str(config_path.parent / (prefix + "-manifest.json")),
        tuple(changes),
        tuple(rows),
        copy.deepcopy(checks),
        raw.get("starts_at", ""),
        raw.get("cleanup_at", ""),
        str(raw.get("budget_usd", "")),
        total,
        tuple(blockers),
    )


def _arm_key(value: object) -> object:
    if isinstance(value, str) and value.lower().startswith("/subscriptions/"):
        return value.lower()
    return value


def _subset(actual: Any, expected: Any) -> bool:
    # ARM resource IDs are case-insensitive; RPs may echo them in canonical casing.
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        keys = {_arm_key(key): value for key, value in actual.items()}
        return all(
            _arm_key(key) in keys and _subset(keys[_arm_key(key)], value)
            for key, value in expected.items()
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(_subset(item, want) for item, want in zip(actual, expected, strict=True))
        )
    if isinstance(actual, str) and isinstance(expected, str):
        return _arm_key(actual) == _arm_key(expected)
    return bool(actual == expected)


def save_manifest(manifest: DeploymentManifest) -> None:
    save_json(Path(manifest.plan.manifest_path), asdict(manifest))


def load_manifest(path: Path) -> DeploymentManifest:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_plan = data["plan"]
    raw_plan["changes"] = tuple(ResourceChange(**change) for change in raw_plan["changes"])
    raw_plan["costs"] = tuple(raw_plan["costs"])
    raw_plan["blockers"] = tuple(raw_plan["blockers"])
    return DeploymentManifest(
        DeploymentPlan(**raw_plan), [ManagedResource(**entry) for entry in data["entries"]]
    )


def _file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _verify_export(receipt: dict[str, Any]) -> None:
    if receipt.get("quiescent") is not True or not receipt.get("files"):
        raise ValueError("export: quiescent workshop and nonempty export receipt required")
    for file in receipt["files"]:
        path = Path(file["path"])
        if not path.is_file() or _file_hash(path) != file["sha256"]:
            raise ValueError("export: file missing or hash changed")


def _validate_write_target(plan: DeploymentPlan, change: ResourceChange) -> None:
    prefix = re.escape(plan.workshop_id)
    root = r"/subscriptions/[^/]+/resourceGroups/[^/]+/providers/"
    project = rf"Microsoft\.Discovery/workspaces/[^/]+/projects/{prefix}-[a-z0-9]+"
    container = rf"Microsoft\.Discovery/storageContainers/{prefix}-[a-z0-9]+"
    blob = (
        r"Microsoft\.Storage/storageAccounts/[^/]+/blobServices/default/"
        rf"containers/{prefix}-[a-z0-9]+"
    )
    tool = rf"Microsoft\.Discovery/tools/{prefix}"
    bookshelf = rf"Microsoft\.Discovery/bookshelves/{prefix}"
    nodepool = r"Microsoft\.Discovery/supercomputers/[^/]+/nodePools/[^/]+"
    model = r"Microsoft\.Discovery/workspaces/[^/]+/chatModelDeployments/[^/]+"
    allowed = [
        project,
        container,
        container + r"/storageAssets/(inputs|runs|corpus)",
        blob,
        tool,
        bookshelf,
        nodepool,
        r"Microsoft\.Network/virtualNetworks/[^/]+/subnets/[^/]+",
    ]
    if "/roleassignments/" in change.resource_id.lower():
        role = change.body["properties"]["roleDefinitionId"].rsplit("/", 1)[-1]
        scopes = {
            "c883607b-5c40-4930-b09a-19f58ae1c538": project,
            "84c36cf8-7fcd-4453-af30-5f5b52b86732": tool,
            "5e523d62-66de-4912-99be-6b009b7839cc": model,
            "acdd72a7-3385-48ef-bd42-f606fba81ae7": nodepool,
            "8ec773c5-7ce6-4b78-91d1-182f8faa536d": bookshelf,
            "a51eacd1-6976-43ce-b6b6-83585e3639f0": container,
            "2a2b9908-6ea1-4ae2-8e65-a410df84e7d1": blob,
            "ba92f5b4-2d11-453d-a403-e96b0029c9fe": blob,
        }
        scope = re.split(
            "/providers/Microsoft.Authorization/", change.resource_id, flags=re.IGNORECASE
        )[0]
        if role not in scopes or not re.fullmatch(root + scopes[role], scope, re.IGNORECASE):
            raise ValueError("protected role/scope: broad role assignment is not supported")
    elif not any(
        re.fullmatch(root + pattern, change.resource_id, re.IGNORECASE) for pattern in allowed
    ):
        raise ValueError("protected shared resource is not a supported write target")


def apply_deployment(
    plan: DeploymentPlan,
    approved_plan_hash: str,
    *,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> DeploymentManifest:
    if plan.sha256 != approved_plan_hash:
        raise ApprovalMismatch("exact current plan hash approval required")
    if plan.blockers:
        raise ValueError("deployment blocked: " + "; ".join(plan.blockers))
    if plan.purpose not in {"deploy", "cleanup"}:
        raise ValueError("unsupported deployment purpose")
    if plan.purpose == "deploy":
        if _utcnow() >= _datetime(plan.cleanup_at):
            raise ValueError("deployment approval expired at the cleanup deadline")
        if _utcnow() < _datetime(plan.starts_at):
            raise ValueError("deployment would precede the approved cost window")
    for change in plan.changes:
        _validate_id(change.resource_id)
        if change.action not in ({"create", "reuse"} if plan.purpose == "deploy" else {"delete"}):
            raise ValueError("unsupported deployment action")
        if change.action != "reuse":
            _validate_write_target(plan, change)
    if plan.purpose == "cleanup":
        _verify_export(plan.export_receipt)
        source = Path(plan.checks["source_manifest_path"])
        if _file_hash(source) != plan.checks["source_manifest_sha256"]:
            raise ValueError("deployment manifest changed after cleanup approval")
        original = load_manifest(source)
        owned_ids = {entry.resource_id for entry in original.entries if entry.owned}
        expected = tuple(
            ResourceChange("delete", change.resource_id, change.api_version, change.body)
            for change in reversed(original.plan.changes)
            if change.action == "create" and change.resource_id in owned_ids
        )
        if plan.changes != expected:
            raise ValueError("cleanup cannot expand beyond manifest-owned creates")
    path = Path(plan.manifest_path)
    manifest = load_manifest(path) if path.exists() else DeploymentManifest(plan)
    if manifest.plan.sha256 != plan.sha256:
        raise ApprovalMismatch("existing manifest belongs to a different plan")
    if token is None:
        token = token_provider(plan, "arm")
    entries = {entry.resource_id: entry for entry in manifest.entries}
    with httpx.Client(transport=transport, timeout=60, follow_redirects=False) as http:

        def get(change: ResourceChange) -> dict[str, Any] | None:
            response = http.get(
                "https://management.azure.com" + change.resource_id,
                params={"api-version": change.api_version},
                headers={"Authorization": "Bearer " + token()},
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict):
                raise ValueError("ARM response must be an object")
            return body

        observed = {}
        for change in plan.changes:
            actual = get(change)
            observed[change.resource_id] = actual
            if change.action == "reuse":
                if actual is None or not _subset(actual, change.body):
                    raise ValueError("existing resource drift: " + change.resource_id)
            elif actual is not None:
                if plan.purpose == "deploy" and change.resource_id not in entries:
                    raise ValueError("unowned resource name collision: " + change.resource_id)
                if not _subset(actual, change.body):
                    raise ValueError("owned resource drift: " + change.resource_id)
            elif (
                plan.purpose == "deploy"
                and change.resource_id in entries
                and entries[change.resource_id].owned
            ):
                raise ValueError("owned resource missing; not recreated: " + change.resource_id)
        for change in plan.changes:
            entry = entries.get(change.resource_id)
            if change.action == "delete":
                actual = observed[change.resource_id]
                if entry is None:
                    entry = ManagedResource(change.resource_id, "delete-requested", True, actual)
                    manifest.entries.append(entry)
                    save_manifest(manifest)
                    if actual is not None:
                        headers = {"Authorization": "Bearer " + token()}
                        if actual.get("etag"):
                            headers["If-Match"] = actual["etag"]
                        response = http.delete(
                            "https://management.azure.com" + change.resource_id,
                            params={"api-version": change.api_version},
                            headers=headers,
                        )
                        response.raise_for_status()
                if get(change) is not None:
                    raise RuntimeError("deletion unresolved; resume GET without reissuing DELETE")
                entry.state = "deleted"
                save_manifest(manifest)
                continue
            if entry is not None and entry.state in {"created", "reused"}:
                continue
            if change.action == "reuse":
                manifest.entries.append(
                    ManagedResource(
                        change.resource_id, "reused", False, observed[change.resource_id]
                    )
                )
                save_manifest(manifest)
                continue
            if entry is None:
                entry = ManagedResource(change.resource_id, "requested", False)
                manifest.entries.append(entry)
                entries[change.resource_id] = entry
                save_manifest(manifest)
                try:
                    response = http.put(
                        "https://management.azure.com" + change.resource_id,
                        params={"api-version": change.api_version},
                        json=change.body,
                        headers={"Authorization": "Bearer " + token(), "If-None-Match": "*"},
                    )
                    response.raise_for_status()
                    entry.accepted_async = response.status_code == 202
                    save_manifest(manifest)
                except httpx.HTTPError:
                    entry.state = "uncertain"
                    save_manifest(manifest)
                    raise
            actual = get(change)
            if actual is None or not _subset(actual, change.body):
                raise RuntimeError("creation unresolved; do not resubmit: " + change.resource_id)
            entry.owned = True
            entry.result_state = actual
            state = actual.get("properties", {}).get("provisioningState")
            if state is None and entry.accepted_async:
                state = "pending (no terminal provisioning state)"
            if state not in {None, "Succeeded"}:
                entry.state = "failed" if state in {"Failed", "Canceled"} else "pending"
                save_manifest(manifest)
                raise RuntimeError(
                    f"creation {state}; inspect/resume the same plan: " + change.resource_id
                )
            entry.state = "created"
            save_manifest(manifest)
    return manifest


def plan_cleanup(
    manifest: DeploymentManifest,
    *,
    export_receipt: Path | None = None,
) -> DeploymentPlan:
    owned = {entry.resource_id for entry in manifest.entries if entry.owned}
    protected = {change.resource_id for change in manifest.plan.changes if change.action == "reuse"}
    if owned.intersection(protected):
        raise ValueError("protected existing resource cannot become workshop-owned")
    if any(entry.state in {"requested", "uncertain", "pending"} for entry in manifest.entries):
        raise ValueError("resolve pending/uncertain creations before cleanup")
    changes = tuple(
        ResourceChange("delete", change.resource_id, change.api_version, change.body)
        for change in reversed(manifest.plan.changes)
        if change.resource_id in owned
    )
    receipt: dict[str, Any] = {}
    blockers = [
        "export: verified results/Engine export receipt and quiescence required before deletion"
    ]
    if export_receipt is not None:
        receipt = json.loads(export_receipt.read_text(encoding="utf-8"))
        if (
            receipt["deployment_plan_hash"] != manifest.plan.sha256
            or set(receipt["resource_ids"]) != owned
        ):
            raise ValueError("export: receipt must cover this exact deployment and all owned IDs")
        for file in receipt["files"]:
            path = (export_receipt.parent / file["path"]).resolve()
            if not path.is_relative_to(export_receipt.parent.resolve()):
                raise ValueError("export: files must be inside the export directory")
            file["path"] = str(path)
        _verify_export(receipt)
        blockers = []
    return DeploymentPlan(
        "cleanup",
        manifest.plan.tenant_id,
        manifest.plan.workshop_id,
        str(Path(manifest.plan.manifest_path).with_suffix(".cleanup.json")),
        changes,
        (),
        {
            "source_manifest_path": manifest.plan.manifest_path,
            "source_manifest_sha256": _file_hash(Path(manifest.plan.manifest_path)),
        },
        manifest.plan.starts_at,
        manifest.plan.cleanup_at,
        "0",
        "0",
        tuple(blockers),
        receipt,
    )


def instructor_main(*, cleanup: bool = False) -> int:
    parser = argparse.ArgumentParser(
        description="Preview first; exact plan-hash approval to apply."
    )
    if cleanup:
        parser.add_argument("--manifest", type=Path, required=True)
        parser.add_argument("--export-receipt", type=Path)
    else:
        parser.add_argument("--config", type=Path)
        parser.add_argument("--inventory", type=Path)
        parser.add_argument("--price-region")
        parser.add_argument("--price-meter")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--apply", metavar="APPROVED_PLAN_HASH")
    args = parser.parse_args()
    try:
        if not cleanup and args.price_meter:
            if not args.price_region or args.apply:
                parser.error("--price-region required; pricing never applies deployments")
            quote = collect_retail_price(args.price_region, args.price_meter)
            if args.out:
                save_json(args.out, quote)
            print(json.dumps(quote, ensure_ascii=False, indent=2))
            return 0
        if args.out is None:
            parser.error("--out is required")
        if cleanup:
            plan = plan_cleanup(load_manifest(args.manifest), export_receipt=args.export_receipt)
        else:
            if args.config is None or args.inventory is None:
                parser.error("--config and --inventory are required")
            plan = plan_deployment(
                json.loads(args.inventory.read_text(encoding="utf-8")), args.config
            )
        if args.apply:
            manifest = apply_deployment(plan, args.apply)
            print(json.dumps({"complete": manifest.complete, "manifest": plan.manifest_path}))
        else:
            save_json(args.out, {"plan_hash": plan.sha256, "plan": asdict(plan)})
            print(
                json.dumps(
                    {"plan_hash": plan.sha256, "blockers": plan.blockers}, ensure_ascii=False
                )
            )
    except (ValueError, KeyError, OSError, RuntimeError, httpx.HTTPError) as error:
        parser.exit(2, f"{type(error).__name__}: {error}\n")
    return 0
