from pathlib import Path

import pytest

from postech_lab import config

RESOURCE_PREFIX = (
    "/subscriptions/22222222-2222-2222-2222-222222222222/resourceGroups/rg-lab"
    "/providers/Microsoft.Discovery"
)
CONFIG = f"""
tenant_id = "11111111-1111-1111-1111-111111111111"
subscription_id = "22222222-2222-2222-2222-222222222222"
workspace_id = "{RESOURCE_PREFIX}/workspaces/ws-lab"
workspace_endpoint = "https://ws-lab.workspace.discovery.azure.com"
project = "postech-md-team1"
"""


def write_config(tmp_path: Path, content: str = CONFIG) -> Path:
    path = tmp_path / "workshop.toml"
    path.write_text(content, encoding="utf-8")
    return path


def test_rejects_cross_subscription_resource_ids(tmp_path: Path) -> None:
    other_prefix = RESOURCE_PREFIX.replace(
        "22222222-2222-2222-2222-222222222222", "33333333-3333-3333-3333-333333333333"
    )
    path = write_config(tmp_path, CONFIG + f'\ntool_id = "{other_prefix}/tools/md"\n')
    with pytest.raises(ValueError, match="subscription"):
        config.load_config(path)


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://ws-lab.workspace.discovery.azure.com",
        "https://ws-lab.workspace.discovery.azure.com.attacker.example",
        "https://user:password@ws-lab.workspace.discovery.azure.com",
        "https://ws-lab.workspace.discovery.azure.com/redirect",
    ],
)
def test_rejects_non_https_or_unapproved_endpoint(tmp_path: Path, endpoint: str) -> None:
    path = write_config(
        tmp_path, CONFIG.replace("https://ws-lab.workspace.discovery.azure.com", endpoint)
    )
    with pytest.raises(ValueError, match="endpoint"):
        config.load_config(path)


def test_missing_project_has_actionable_error(tmp_path: Path) -> None:
    path = write_config(tmp_path, CONFIG.replace('project = "postech-md-team1"', ""))
    with pytest.raises(ValueError, match="project"):
        config.load_config(path)


def test_valid_config_resolves_scope_without_enabling_writes(tmp_path: Path) -> None:
    loaded = config.load_config(write_config(tmp_path))
    assert loaded.resource_group == "rg-lab"
    assert loaded.workspace_name == "ws-lab"
    assert loaded.project == "postech-md-team1"
    assert loaded.allow_writes is False
