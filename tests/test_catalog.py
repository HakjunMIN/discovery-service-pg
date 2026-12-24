import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from test_config import CONFIG as TOML_CONFIG
from test_runs import CONFIG

from postech_lab import catalog

ROOT = Path(__file__).resolve().parents[1]


def test_render_command_creates_only_local_confirmed_definitions(tmp_path):
    config = tmp_path / "workshop.toml"
    config.write_text(TOML_CONFIG + f'\ntool_id = "{CONFIG.tool_id}"\n')
    destination = tmp_path / "agent preview"
    assert (
        catalog.main(
            [
                "render",
                "--config",
                str(config),
                "--model",
                "gpt-5-4",
                "--knowledge-base",
                "/bookshelves/md/knowledgeBases/lab",
                "--output",
                str(destination),
            ]
        )
        == 0
    )
    files = sorted(destination.glob("*.json"))
    assert len(files) == 4
    for path in files:
        definition = json.loads(path.read_text())
        assert definition["discoveryExtensions"]["humanInTheLoop"] == "Enabled"
        assert definition["name"].startswith(CONFIG.project + "-")
        assert "POSTECH" not in definition["displayName"]
        assert "POSTECH" not in definition["instructions"]
    assert (
        catalog.main(
            [
                "render",
                "--config",
                str(config),
                "--model",
                "gpt-5-4",
                "--knowledge-base",
                "/bookshelves/md/knowledgeBases/lab",
                "--output",
                str(destination),
            ]
        )
        == 2
    )


def test_official_runner_is_reused_with_workshop_confirmations():
    source = ROOT / "vendor/discovery/agents/lammps/agent.yaml"
    before = source.read_bytes()
    original = yaml.safe_load(before)
    agent = catalog.render_agent(
        "runner", name="postech-runner", model="gpt-5-4", tool_id=CONFIG.tool_id
    )
    assert original["instructions"] in agent["instructions"]
    assert agent["model"]["id"] == "gpt-5-4"
    assert agent["discoveryExtensions"]["humanInTheLoop"] == "Enabled"
    assert agent["discoveryExtensions"]["tools"] == [
        {"toolId": CONFIG.tool_id, "confirmation": "Enabled"}
    ]
    assert source.read_bytes() == before


@pytest.mark.parametrize("knowledge", ["", "/bookshelves/md/knowledgeBases/lab/versions/1"])
def test_literature_rejects_missing_or_preview_only_knowledge_binding(knowledge):
    with pytest.raises(ValueError, match="knowledge"):
        catalog.render_agent(
            "literature",
            name="postech-literature",
            model="gpt-5-4",
            knowledge_base_id=knowledge,
        )


def test_literature_preserves_source_and_binds_ga_bookshelf():
    agent = catalog.render_agent(
        "literature",
        name="postech-literature",
        model="gpt-5-4",
        knowledge_base_id="/bookshelves/md/knowledgeBases/lab",
    )
    assert agent["discoveryExtensions"]["knowledgeBases"] == [
        {"knowledgeBaseId": "/bookshelves/md/knowledgeBases/lab"}
    ]
    assert agent["discoveryExtensions"]["tools"] == []
    assert "BookshelfResearcher" in agent["instructions"]


def test_critic_reuses_principles_without_claiming_an_undeployed_stats_tool():
    agent = catalog.render_agent("critic", name="postech-critic", model="gpt-5-4")
    assert "Check assumptions (normality, homoscedasticity," in agent["instructions"]
    assert "statagent_utils" not in agent["instructions"]
    assert agent["discoveryExtensions"]["tools"] == []
    assert "insufficient_evidence" in agent["instructions"]


def test_changed_upstream_file_is_rejected_before_render(tmp_path):
    (tmp_path / "config").mkdir()
    shutil.copyfile(
        ROOT / "config/discovery-catalog.lock.json", tmp_path / "config/discovery-catalog.lock.json"
    )
    source = "vendor/discovery/agents/lammps/agent.yaml"
    target = tmp_path / source
    target.parent.mkdir(parents=True)
    target.write_bytes((ROOT / source).read_bytes() + b"\n# modified\n")
    with pytest.raises(ValueError, match="SHA-256"):
        catalog.verified_source("agents/lammps/agent.yaml", root=tmp_path)


def test_official_dashboard_builds_and_verifies_without_reimplementation(tmp_path):
    script = catalog.verified_source(
        "skills/evidence-comparison-dashboard/scripts/build_dashboard.py"
    )
    lock = json.loads((ROOT / "config/discovery-catalog.lock.json").read_text())
    entry = next(
        item
        for item in lock["files"]
        if item["source"] == "skills/evidence-comparison-dashboard/scripts/build_dashboard.py"
    )
    assert hashlib.sha256(script.read_bytes()).hexdigest() == entry["sha256"]
    source = tmp_path / "evidence.json"
    source.write_text(
        json.dumps(
            {
                "dataset": {"synthetic": True},
                "records": [
                    {
                        "id": "offline",
                        "source_url": "https://example.org/offline-fixture",
                        "fields": {"drift": 0, "uncertainty": None},
                    }
                ],
            }
        )
    )
    page = tmp_path / "dashboard.html"
    subprocess.run(
        [sys.executable, str(script), "build", str(source), "--out", str(page)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [sys.executable, str(script), "verify", str(source), str(page)],
        check=True,
        capture_output=True,
    )
    assert 'data-missing="true">not reported' in page.read_text()
    source.write_text(source.read_text().replace('"drift": 0', '"drift": 0.1'))
    result = subprocess.run(
        [sys.executable, str(script), "verify", str(source), str(page)], capture_output=True
    )
    assert result.returncode == 1
