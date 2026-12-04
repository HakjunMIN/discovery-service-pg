import hashlib
from decimal import Decimal
from pathlib import Path

import pytest

from postech_lab.contracts import ExperimentSpec, InitialState, WorkshopConfig


@pytest.fixture
def service_config_factory():
    def create(**changes):
        prefix = (
            "/subscriptions/00000000-0000-0000-0000-000000000001"
            "/resourceGroups/rg-test/providers/Microsoft.Discovery"
        )
        values = {
            "tenant_id": "00000000-0000-0000-0000-000000000002",
            "subscription_id": "00000000-0000-0000-0000-000000000001",
            "workspace_id": prefix + "/workspaces/ws-test",
            "workspace_endpoint": "https://ws-test.workspace.discovery.azure.com",
            "project": "postech-md-team1",
            "tool_id": prefix + "/tools/postech-md",
            "nodepool_id": prefix + "/supercomputers/sc-test/nodePools/cpu",
            "input_asset_id": prefix + "/storageContainers/postech-md-common/storageAssets/inputs",
            "output_container_id": prefix + "/storageContainers/postech-md-team1",
            "output_asset_id": prefix + "/storageContainers/postech-md-team1/storageAssets/runs",
            "blob_container": "postech-md-team1",
            "image_uri": "test.azurecr.io/lammps@sha256:" + "a" * 64,
            "bookshelf_name": "postech-md",
            "knowledge_base_name": "md-knowledge",
            "bookshelf_endpoint": "https://postech-md.bookshelf.discovery.azure.com",
            "corpus_asset_id": prefix + "/storageContainers/postech-md-common/storageAssets/corpus",
            "indexing_nodepool_id": prefix + "/supercomputers/sc-test/nodePools/indexing",
            "bookshelf_identity_id": prefix.split("/providers/")[0]
            + "/providers/Microsoft.ManagedIdentity/userAssignedIdentities/mi",
            "chat_model": "gpt-5-4",
            "allow_writes": True,
        }
        return WorkshopConfig(**{**values, **changes})

    return create


@pytest.fixture
def spec(tmp_path: Path) -> ExperimentSpec:
    restart = tmp_path / "offline-fixture.restart"
    restart.write_bytes(b"synthetic restart for input-generation tests; not a simulation")
    state = InitialState(
        restart,
        hashlib.sha256(restart.read_bytes()).hexdigest(),
        20261210,
        256,
        "lj",
        "lj/smooth/linear",
        3.0,
        "offline-test",
        "sha256:" + "a" * 64,
    )
    return ExperimentSpec(state, (Decimal("0.0025"), Decimal("0.005")), Decimal("2.0"))
