import copy
import hashlib
import importlib
import json
import os
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

PREFIX = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-test"
DISCOVERY = PREFIX + "/providers/Microsoft.Discovery"
WORKSPACE = DISCOVERY + "/workspaces/ws-test"
STORAGE = PREFIX + "/providers/Microsoft.Storage/storageAccounts/sttest"


def provisioning_api():
    spec = importlib.util.find_spec("postech_lab.provisioning")
    assert spec is not None, "deployment approval/ownership implementation is missing"
    return importlib.import_module("postech_lab.provisioning")


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.setattr(
        provisioning_api(),
        "_utcnow",
        lambda: datetime(2026, 12, 2, 8, tzinfo=UTC),
        raising=False,
    )


@pytest.fixture
def inputs(tmp_path):
    references = {
        "workspace_id": WORKSPACE,
        "storage_account_id": STORAGE,
        "nodepool_id": DISCOVERY + "/supercomputers/sc-test/nodePools/cpu",
        "chat_model_id": WORKSPACE + "/chatModelDeployments/model-test",
        "private_endpoint_subnet_id": PREFIX
        + "/providers/Microsoft.Network/virtualNetworks/vnet/subnets/pe",
        "search_subnet_id": PREFIX
        + "/providers/Microsoft.Network/virtualNetworks/vnet/subnets/search",
        "identity_id": PREFIX + "/providers/Microsoft.ManagedIdentity/userAssignedIdentities/mi",
        "indexing_nodepool_id": DISCOVERY + "/supercomputers/sc-test/nodePools/indexing",
    }
    inventory = {
        "resources": {
            resource_id: {
                "id": resource_id,
                "location": "swedencentral",
                "properties": {"provisioningState": "Succeeded"},
            }
            for resource_id in references.values()
        },
        "checks": {
            name: {"passed": True, "evidence": "offline fixture; not a live check"}
            for name in (
                "image_digest",
                "dedicated_search_subnet",
                "private_endpoint_capacity",
                "identity_region_and_blob_access",
                "indexing_vm_quota",
                "bookshelf_model_quota",
                "network_policy",
                "role_definitions",
                "managed_dependencies",
            )
        },
    }
    inventory["resources"][references["nodepool_id"]]["properties"]["maxNodeCount"] = 1
    config = tmp_path / "instructor.toml"
    text = f"""
tenant_id = "00000000-0000-0000-0000-000000000002"
prefix = "postech-md"
location = "swedencentral"
starts_at = "2026-12-02T08:00:00+00:00"
cleanup_at = "2026-12-10T08:00:00+00:00"
budget_usd = "2000"
image_uri = "test.azurecr.io/lammps@sha256:{"a" * 64}"
public_network_access = "Disabled"
customer_managed_keys = "Disabled"
teams = ["team1", "team2", "team3"]

[references]
"""
    text += "\n".join(f'{name} = "{value}"' for name, value in references.items())
    # Synthetic rates exercise lifetime billing, not an Azure price quotation.
    for category in (
        "bookshelf-search",
        "bookshelf-sql",
        "bookshelf-container-apps",
        "indexing-compute",
        "indexing-models",
        "runtime-compute",
        "storage-network-logs",
        "existing-workspace-models",
    ):
        text += f"""

[[costs]]
category = "{category}"
sku = "offline-test-only"
rate_usd = "1"
quantity = "1"
billing_unit = "hour"
hours = "retention"
source = "https://prices.azure.com/api/retail/prices"
observed_at = "2026-12-02T07:00:00+00:00"
assumptions = "Synthetic unit-test price; no live cost evidence."
"""
    config.write_text(text)
    return inventory, config


def cloud():
    resources = {}
    writes = []

    def handle(request):
        resource_id = request.url.path
        if request.method == "GET":
            if resource_id not in resources:
                return httpx.Response(404)
            return httpx.Response(200, json=resources[resource_id])
        writes.append((request.method, resource_id))
        if request.method == "PUT":
            assert request.headers["If-None-Match"] == "*"
            body = json.loads(request.content)
            body["id"] = resource_id
            body.setdefault("properties", {})["provisioningState"] = "Succeeded"
            resources[resource_id] = body
            return httpx.Response(201, json=body)
        if request.method == "DELETE":
            resources.pop(resource_id)
            return httpx.Response(204)
        raise AssertionError(request.method)

    return resources, writes, httpx.MockTransport(handle)


def test_unowned_name_collision_stops_apply(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, writes, transport = cloud()
    resources.update(inventory["resources"])
    collision = next(change for change in plan.changes if change.action == "create")
    resources[collision.resource_id] = {"id": collision.resource_id, "tags": {}}
    with pytest.raises(ValueError, match="collision"):
        provisioning.apply_deployment(plan, plan.sha256, transport=transport, token=lambda: "test")
    assert writes == []


def test_plan_change_invalidates_approval(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    approved = plan.sha256
    changed = replace(plan, budget_usd="3000")
    _, writes, transport = cloud()
    with pytest.raises(provisioning.ApprovalMismatch):
        provisioning.apply_deployment(changed, approved, transport=transport)
    assert writes == []


@pytest.mark.parametrize(
    "line", ['budget_usd = "2000"', 'cleanup_at = "2026-12-10T08:00:00+00:00"', 'rate_usd = "1"']
)
def test_unknown_cost_or_retention_blocks_bookshelf_creation(inputs, line):
    provisioning = provisioning_api()
    inventory, config = inputs
    config.write_text(config.read_text().replace(line, ""))
    plan = provisioning.plan_deployment(inventory, config)
    _, writes, transport = cloud()
    with pytest.raises(ValueError, match="blocked"):
        provisioning.apply_deployment(plan, plan.sha256, transport=transport)
    assert writes == []


def test_existing_workspace_model_and_node_limit_are_unchanged(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    original = copy.deepcopy(inventory)
    plan = provisioning.plan_deployment(inventory, config)
    resources, writes, transport = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))
    manifest = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    assert manifest.complete
    assert Path(plan.manifest_path).is_file()
    assert all(resource_id not in original["resources"] for _, resource_id in writes)
    assert {key: resources[key] for key in original["resources"]} == original["resources"]
    assert inventory == original
    before = len(writes)
    resumed = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    assert resumed.complete
    assert len(writes) == before


def test_corpus_asset_excludes_executable_input_bundles(inputs):
    inventory, config = inputs
    plan = provisioning_api().plan_deployment(inventory, config)
    corpus = [
        change for change in plan.changes if change.resource_id.endswith("/storageAssets/corpus")
    ]
    assert len(corpus) == 1
    assert corpus[0].body["properties"]["path"] == "postech-md-common/corpus"


def test_custom_workshop_does_not_inherit_institutional_tags(inputs):
    inventory, config = inputs
    config.write_text(config.read_text().replace("postech-md", "summer-md"))
    plan = provisioning_api().plan_deployment(inventory, config)
    created = {
        change.resource_id: change.body for change in plan.changes if change.action == "create"
    }
    project = created[WORKSPACE + "/projects/summer-md-team1"]
    container = created[STORAGE + "/blobServices/default/containers/summer-md-team1"]
    assert project["tags"]["discovery-workshop"] == "summer-md"
    assert container["properties"]["metadata"]["discovery_workshop"] == "summer-md"
    assert "postech" not in json.dumps(created).lower()


def test_cleanup_contains_only_manifest_owned_ids(inputs, tmp_path):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, writes, transport = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))
    manifest = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    cleanup = provisioning.plan_cleanup(manifest)
    owned_ids = {entry.resource_id for entry in manifest.entries if entry.owned}
    assert {change.resource_id for change in cleanup.changes} == owned_ids
    assert not owned_ids.intersection(inventory["resources"])
    before = len(writes)
    with pytest.raises(provisioning.ApprovalMismatch):
        provisioning.apply_deployment(cleanup, plan.sha256, transport=transport)
    with pytest.raises(ValueError, match="export"):
        provisioning.apply_deployment(cleanup, cleanup.sha256, transport=transport)
    assert len(writes) == before


def test_team_storage_scopes_are_distinct(inputs):
    provisioning = provisioning_api()
    plan = provisioning.plan_deployment(*inputs)
    projects = [change for change in plan.changes if "/projects/" in change.resource_id]
    assert len(projects) == 3
    bindings = [change.body["properties"]["storageContainerIds"] for change in projects]
    assert len({binding[0] for binding in bindings}) == 1
    assert len({binding[1] for binding in bindings}) == 3
    outputs = [
        change.body["properties"]["path"]
        for change in plan.changes
        if change.resource_id.endswith("/storageAssets/runs")
    ]
    assert set(outputs) == {"postech-md-team1", "postech-md-team2", "postech-md-team3"}


def test_costs_cover_entire_lifetime_not_only_class_hours(inputs):
    provisioning = provisioning_api()
    plan = provisioning.plan_deployment(*inputs)
    # Eight categories x $1/hour x eight days, from independent fixture values.
    assert Decimal(plan.estimated_usd) == Decimal("1536")
    assert not plan.blockers


def test_missing_dependency_check_is_not_treated_as_success(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    del inventory["checks"]["bookshelf_model_quota"]
    plan = provisioning.plan_deployment(inventory, config)
    assert any("bookshelf_model_quota" in blocker for blocker in plan.blockers)


def test_group_roles_bind_blob_access_to_team_not_account(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    groups = {
        "team1": "00000000-0000-0000-0000-000000000003",
        "team2": "00000000-0000-0000-0000-000000000004",
        "team3": "00000000-0000-0000-0000-000000000005",
    }
    (config.parent / "groups.json").write_text(json.dumps(groups))
    config.write_text('groups_file = "groups.json"\n' + config.read_text())
    plan = provisioning.plan_deployment(inventory, config)
    roles = [change for change in plan.changes if "/roleAssignments/" in change.resource_id]
    assert roles
    for team, principal in groups.items():
        team_roles = [
            change for change in roles if change.body["properties"]["principalId"] == principal
        ]
        writable = [
            change.resource_id.rsplit("/providers/Microsoft.Authorization/", 1)[0]
            for change in team_roles
            if change.body["properties"]["roleDefinitionId"].endswith(
                "/ba92f5b4-2d11-453d-a403-e96b0029c9fe"
            )
        ]
        assert writable == [STORAGE + "/blobServices/default/containers/postech-md-" + team]
        assert all(
            "/resourceGroups/rg-test/providers/Microsoft.Authorization/" not in change.resource_id
            for change in team_roles
        )


def export_receipt(tmp_path, manifest):
    exported = tmp_path / "offline-results.json"
    exported.write_text('{"notice":"synthetic export fixture; not a live result"}')
    receipt = tmp_path / "export-receipt.json"
    receipt.write_text(
        json.dumps(
            {
                "deployment_plan_hash": manifest.plan.sha256,
                "resource_ids": [entry.resource_id for entry in manifest.entries if entry.owned],
                "quiescent": True,
                "files": [
                    {
                        "path": exported.name,
                        "sha256": hashlib.sha256(exported.read_bytes()).hexdigest(),
                    }
                ],
            }
        )
    )
    return receipt


def test_cleanup_after_export_preserves_original_resources(inputs, tmp_path):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, writes, transport = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))
    manifest = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    receipt = export_receipt(tmp_path, manifest)
    cleanup = provisioning.plan_cleanup(manifest, export_receipt=receipt)
    assert not cleanup.blockers
    cleaned = provisioning.apply_deployment(
        cleanup, cleanup.sha256, transport=transport, token=lambda: "test"
    )
    assert cleaned.complete
    assert resources == inventory["resources"]
    before = len(writes)
    provisioning.apply_deployment(
        cleanup, cleanup.sha256, transport=transport, token=lambda: "test"
    )
    assert len(writes) == before


def test_changed_export_blocks_delete_after_plan_approval(inputs, tmp_path):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, writes, transport = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))
    manifest = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    cleanup = provisioning.plan_cleanup(manifest, export_receipt=export_receipt(tmp_path, manifest))
    (tmp_path / "offline-results.json").write_text("changed")
    before = len(writes)
    with pytest.raises(ValueError, match="export"):
        provisioning.apply_deployment(
            cleanup, cleanup.sha256, transport=transport, token=lambda: "test"
        )
    assert len(writes) == before


def test_manifest_cannot_reclassify_reused_workspace_as_owned(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, _, transport = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))
    manifest = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    next(entry for entry in manifest.entries if entry.resource_id == WORKSPACE).owned = True
    with pytest.raises(ValueError, match="protected"):
        provisioning.plan_cleanup(manifest)


def test_ambiguous_put_is_reconciled_without_resubmission(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, writes, normal = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))
    dropped = False

    def handle(request):
        nonlocal dropped
        response = normal.handle_request(request)
        if request.method == "PUT" and not dropped:
            dropped = True
            raise httpx.ReadTimeout("response lost after server accepted", request=request)
        return response

    transport = httpx.MockTransport(handle)
    with pytest.raises(httpx.ReadTimeout):
        provisioning.apply_deployment(plan, plan.sha256, transport=transport, token=lambda: "test")
    result = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    assert result.complete
    write_ids = [resource_id for method, resource_id in writes if method == "PUT"]
    assert len(write_ids) == len(set(write_ids))


def _bookshelf_echo(identity_key):
    resources, writes, normal = cloud()

    def handle(request):
        response = normal.handle_request(request)
        if request.method == "PUT" and "/bookshelves/" in request.url.path:
            properties = resources[request.url.path]["properties"]
            properties["workloadIdentities"] = {
                identity_key(key): {"principalId": "p"} for key in properties["workloadIdentities"]
            }
            for name in ("privateEndpointSubnetId", "searchSubnetId"):
                properties[name] = properties[name].replace("/resourceGroups/", "/resourcegroups/")
        if request.method == "PUT" and "/projects/" in request.url.path:
            properties = resources[request.url.path]["properties"]
            properties["storageContainerIds"] = [
                value.replace("/resourceGroups/", "/resourcegroups/")
                for value in properties["storageContainerIds"]
            ]
        return response

    return resources, writes, httpx.MockTransport(handle)


def test_created_resource_echoing_arm_ids_in_canonical_case_is_owned(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, _, transport = _bookshelf_echo(
        lambda key: key.replace("/resourceGroups/", "/resourcegroups/")
    )
    resources.update(copy.deepcopy(inventory["resources"]))
    manifest = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    assert manifest.complete
    assert all(entry.owned for entry in manifest.entries if "/bookshelves/" in entry.resource_id)


def test_created_resource_echoing_different_identity_is_unresolved(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, _, transport = _bookshelf_echo(lambda key: key + "-other")
    resources.update(copy.deepcopy(inventory["resources"]))
    with pytest.raises(RuntimeError, match="creation unresolved"):
        provisioning.apply_deployment(plan, plan.sha256, transport=transport, token=lambda: "test")


def test_deleted_owned_resource_does_not_report_complete(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, writes, transport = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))
    manifest = provisioning.apply_deployment(
        plan, plan.sha256, transport=transport, token=lambda: "test"
    )
    owned = next(entry for entry in manifest.entries if entry.owned)
    del resources[owned.resource_id]
    before = len(writes)
    with pytest.raises(ValueError, match="missing"):
        provisioning.apply_deployment(plan, plan.sha256, transport=transport, token=lambda: "test")
    assert len(writes) == before


def test_scope_escape_in_existing_reference_is_rejected(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    config.write_text(config.read_text().replace("/nodePools/cpu", "/nodePools/../../outside"))
    with pytest.raises(ValueError, match="resource ID"):
        provisioning.plan_deployment(inventory, config)


def test_missing_dedicated_subnet_is_explicit_create_not_vnet_update(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    subnet = PREFIX + "/providers/Microsoft.Network/virtualNetworks/vnet/subnets/search"
    del inventory["resources"][subnet]
    body = {"properties": {"addressPrefix": "10.0.10.0/27"}}
    (config.parent / "search-subnet.json").write_text(json.dumps(body))
    config.write_text(
        config.read_text()
        + f"""

[[prerequisites]]
resource_id = "{subnet}"
body_file = "search-subnet.json"
"""
    )
    plan = provisioning.plan_deployment(inventory, config)
    assert not plan.blockers
    change = next(change for change in plan.changes if change.resource_id == subnet)
    assert change.action == "create"
    assert change.body == body
    assert all(not change.resource_id.endswith("/virtualNetworks/vnet") for change in plan.changes)


def test_retail_price_lookup_keeps_evidence_and_does_not_double_count():
    provisioning = provisioning_api()
    row = {
        "meterId": "test-meter",
        "armRegionName": "swedencentral",
        "type": "Consumption",
        "currencyCode": "USD",
        "retailPrice": 0.336,
        "unitOfMeasure": "1 Hour",
        "skuName": "S1",
        "productName": "Azure AI Search",
        "effectiveStartDate": "2026-01-01",
    }
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"Items": [row, row.copy()], "NextPageLink": None})
    )
    quote = provisioning.collect_retail_price("swedencentral", "test-meter", transport=transport)
    assert quote["rate_usd"] == "0.336"
    assert quote["billing_unit"] == "1 Hour"
    assert quote["currency"] == "USD"
    assert quote["source"].startswith("https://prices.azure.com/")


def test_unpriced_meter_does_not_become_free():
    provisioning = provisioning_api()
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"Items": [], "NextPageLink": None})
    )
    with pytest.raises(ValueError, match="price"):
        provisioning.collect_retail_price("swedencentral", "unknown", transport=transport)


def test_global_sql_license_preserves_case_sensitive_region():
    provisioning = provisioning_api()
    meter = "5fb02b75-1418-4fd0-8c07-dd5949d007dd"
    row = {
        "meterId": meter,
        "armRegionName": "Global",
        "type": "Consumption",
        "currencyCode": "USD",
        "retailPrice": 0.099966,
        "unitOfMeasure": "1 Hour",
        "skuName": "vCore",
        "productName": "SQL Database SingleDB/Elastic Pool Hyperscale - SQL License",
        "effectiveStartDate": "2025-02-01T00:00:00Z",
    }

    def handle(request):
        assert request.url.params["$filter"] == (
            "armRegionName eq 'Global' and meterId eq '5fb02b75-1418-4fd0-8c07-dd5949d007dd'"
        )
        return httpx.Response(200, json={"Items": [row], "NextPageLink": None})

    quote = provisioning.collect_retail_price(
        "Global", meter, transport=httpx.MockTransport(handle)
    )
    assert quote["rate_usd"] == "0.099966"
    assert quote["region"] == "Global"
    assert quote["records"] == [row]


def test_instructor_cli_previews_blocked_plan_without_azure(inputs, tmp_path):
    inventory, config = inputs
    inventory["checks"]["image_digest"]["evidence"] = "오프라인 예시; 실제 검증 아님"
    config.write_text(config.read_text().replace('budget_usd = "2000"', ""))
    inventory_file = tmp_path / "inventory.json"
    inventory_file.write_text(json.dumps(inventory, ensure_ascii=False), encoding="utf-8")
    output = tmp_path / "plan.json"
    script = Path(__file__).parents[1] / "scripts/instructor/prepare.py"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            "--config",
            str(config),
            "--inventory",
            str(inventory_file),
            "--out",
            str(output),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        env={
            **os.environ,
            "LC_ALL": "C",
            "PYTHONUTF8": "0",
            "PYTHONCOERCECLOCALE": "0",
        },
    )
    assert result.returncode == 0, result.stderr
    preview = json.loads(output.read_text(encoding="utf-8"))
    assert any("budget_usd" in blocker for blocker in preview["plan"]["blockers"])
    assert len(preview["plan_hash"]) == 64
    assert not (tmp_path / "postech-md-manifest.json").exists()


def test_approval_expires_at_cleanup_deadline(inputs, monkeypatch):
    provisioning = provisioning_api()
    plan = provisioning.plan_deployment(*inputs)
    monkeypatch.setattr(provisioning, "_utcnow", lambda: datetime(2026, 12, 11, tzinfo=UTC))
    _, writes, transport = cloud()
    with pytest.raises(ValueError, match="expired"):
        provisioning.apply_deployment(plan, plan.sha256, transport=transport, token=lambda: "test")
    assert writes == []


def test_shared_workspace_is_not_a_supported_write_target(inputs):
    provisioning = provisioning_api()
    plan = provisioning.plan_deployment(*inputs)
    protected = next(change for change in plan.changes if change.resource_id == WORKSPACE)
    altered = replace(plan, changes=(replace(protected, action="create"),))
    _, writes, transport = cloud()
    with pytest.raises(ValueError, match="protected"):
        provisioning.apply_deployment(
            altered, altered.sha256, transport=transport, token=lambda: "test"
        )
    assert writes == []


def test_async_acceptance_without_terminal_state_does_not_claim_creation(inputs):
    provisioning = provisioning_api()
    inventory, config = inputs
    plan = provisioning.plan_deployment(inventory, config)
    resources, _, normal = cloud()
    resources.update(copy.deepcopy(inventory["resources"]))

    def handle(request):
        response = normal.handle_request(request)
        if request.method == "PUT":
            resources[request.url.path]["properties"].pop("provisioningState")
            return httpx.Response(202)
        return response

    with pytest.raises(RuntimeError, match="pending"):
        provisioning.apply_deployment(
            plan, plan.sha256, transport=httpx.MockTransport(handle), token=lambda: "test"
        )
    assert not provisioning.load_manifest(Path(plan.manifest_path)).complete
