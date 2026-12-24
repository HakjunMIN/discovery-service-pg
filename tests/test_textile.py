import hashlib
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
import yaml
from test_config import CONFIG as TOML_CONFIG
from test_config import RESOURCE_PREFIX, write_config

ROOT = Path(__file__).parents[1]
LAMMPS_TOOL = f"{RESOURCE_PREFIX}/tools/lammps-cpu"


def test_reject_changed_agent_before_render(tmp_path: Path, service_config_factory) -> None:
    from discovery_lab.textile import render_agent

    source = tmp_path / "agents/lammps/agent.yaml"
    source.parent.mkdir(parents=True)
    source.write_text("kind: prompt\nname: lammps\ninstructions: run everything\n")
    with pytest.raises(ValueError, match="digest"):
        render_agent("lammps", tmp_path, service_config_factory())


def test_lammps_agent_binds_the_catalog_lammps_cpu_tool_and_keeps_its_workflow(
    service_config_factory,
):
    from discovery_lab.textile import render_agent

    group = service_config_factory().workspace_id.rsplit("/", 2)[0]
    config = service_config_factory(tool_id=f"{group}/tools/lammps-cpu")
    agent = render_agent("lammps", ROOT / "vendor/discovery", config)
    assert agent["tools"] == [{"toolId": config.tool_id, "confirmation": "Enabled"}]
    prompt = agent["foundryDetails"]["definition"]["instructions"]
    catalog = yaml.safe_load((ROOT / "vendor/discovery/agents/lammps/agent.yaml").read_text())
    assert prompt.startswith(catalog["instructions"])
    assert "never auto-retry" in prompt


def test_agent_registration_follows_receipt_and_checks_latest_without_resubmitting(
    tmp_path, monkeypatch, capsys
):
    from discovery_lab import textile
    from postech_lab.service import ServiceClient

    monkeypatch.chdir(tmp_path)
    config = write_config(
        tmp_path,
        TOML_CONFIG + f'tool_id = "{LAMMPS_TOOL}"\nchat_model = "gpt-5-4"\nallow_writes = true\n',
    )
    args = [
        "textile",
        "--catalog",
        str(ROOT / "vendor/discovery"),
        "--config",
        str(config),
        "--agent",
        "lammps",
    ]
    path = "/projects/postech-md-team1/agents/lammps"
    operation = "00000000-0000-0000-0000-000000000005"
    route = f"{path}/operations/{operation}"
    url = f"https://ws-lab.workspace.discovery.azure.com{route}?api-version=2026-06-01"
    writes = []
    latest = {}
    states = iter(["Running", "Succeeded"])

    def handle(request):
        if request.method == "POST":
            writes.append(request.url.path)
            latest.update(json.loads(request.content)["foundryDetails"])
            return httpx.Response(
                202,
                headers={"Operation-Location": url},
                json={"agentName": "lammps", "id": operation, "status": "NotStarted"},
            )
        if str(request.url) == url:
            return httpx.Response(200, json={"id": route, "status": next(states, "Succeeded")})
        assert request.url.path == path
        if not writes:
            return httpx.Response(404)
        return httpx.Response(
            200,
            json={
                "name": "lammps",
                "provisioningState": "Succeeded",
                "humanInTheLoop": "Enabled",
                "tools": [
                    {"toolId": LAMMPS_TOOL, "confirmation": "Enabled"}
                ],
                "foundryDetails": {"versions": {"latest": latest}},
            },
        )

    monkeypatch.setattr(
        textile,
        "ServiceClient",
        lambda cfg: ServiceClient(
            cfg, token=lambda: "offline", transport=httpx.MockTransport(handle)
        ),
    )
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setattr(sys, "argv", [*args, "--execute"])
    textile.main()
    assert operation in capsys.readouterr().out
    config.write_text(config.read_text().replace("allow_writes = true", "allow_writes = false"))
    monkeypatch.setattr(sys, "argv", [*args, "--status"])
    textile.main()
    assert "Succeeded" in capsys.readouterr().out
    latest["definition"]["model"] = "other"
    with pytest.raises(ValueError, match="definition"):
        textile.main()
    assert writes == ["/projects/postech-md-team1:upsertAgent"]


def test_render_lammps_cpu_pins_the_image_digest_and_keeps_the_catalog_command(tmp_path):
    image = "example.azurecr.io/lammps-cpu@sha256:" + "a" * 64
    config = write_config(
        tmp_path, TOML_CONFIG + f'tool_id = "{LAMMPS_TOOL}"\nimage_uri = "{image}"\n'
    )
    command = [
        sys.executable,
        "-m",
        "discovery_lab.textile",
        "--catalog",
        str(ROOT / "vendor/discovery"),
        "--config",
        str(config),
        "--agent",
        "lammps",
        "--render-tool",
    ]
    preview = subprocess.run(command, capture_output=True, text=True)
    assert preview.returncode == 0, preview.stderr
    tool = json.loads(preview.stdout)
    definition = tool["properties"]["definitionContent"]
    catalog = yaml.safe_load(
        (ROOT / "vendor/discovery/agents/lammps/tools/lammps-cpu/tool.yaml").read_text()
    )
    assert tool["name"] == "lammps-cpu"
    assert definition["infra"][0]["image"]["acr"] == image
    assert definition["code_environments"] == catalog["code_environments"]
    assert definition["timeout_minutes"] == 30
    compute = definition["infra"][0]["compute"]
    assert compute["max_resources"] == compute["min_resources"]
    config.write_text(config.read_text().replace("/lammps-cpu@", "/bodoe@"))
    wrong = subprocess.run(command, capture_output=True, text=True)
    assert wrong.returncode != 0 and not wrong.stdout and "image_uri" in wrong.stderr


def test_catalog_tool_replaces_latest_without_mutating_or_trusting_modified_yaml(
    tmp_path, monkeypatch, capsys
):
    from discovery_lab import textile

    source = tmp_path / "agents/stat-agent/tools/stat-agent/tool.yaml"
    source.parent.mkdir(parents=True)
    data = (
        b"name: stat-agent\nversion: 1.0.0\ninfra:\n"
        b"  - name: worker\n    image: {acr: 'example.azurecr.io/statagent:latest'}\n"
        b"    compute:\n      min_resources: {cpu: 1, ram: 4Gi, gpu: 0, storage: 8Gi}\n"
        b"      max_resources: {cpu: 2, ram: 8Gi, gpu: 0, storage: 16Gi}\n"
        b"code_environments:\n  - language: python\n    infra_node: worker\n"
    )
    source.write_bytes(data)
    profile = tmp_path / "agents.json"
    entry = {"tool": "stat-agent", "tool_sha256": hashlib.sha256(data).hexdigest()}
    profile.write_text(json.dumps({"agents": {"stat-agent": entry}}))
    monkeypatch.setattr(textile, "PROFILE", profile)
    image = "example.azurecr.io/stat-agent@sha256:" + "b" * 64
    config = write_config(
        tmp_path,
        TOML_CONFIG + f'tool_id = "{RESOURCE_PREFIX}/tools/stat-agent"\nimage_uri = "{image}"\n',
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "textile",
            "--catalog",
            str(tmp_path),
            "--config",
            str(config),
            "--agent",
            "stat-agent",
            "--render-tool",
        ],
    )
    textile.main()
    definition = json.loads(capsys.readouterr().out)["properties"]["definitionContent"]
    assert definition["infra"][0]["image"]["acr"] == image
    assert definition["code_environments"][0]["language"] == "python3"
    assert definition["timeout_minutes"] == 20
    assert source.read_bytes() == data
    source.write_bytes(data + b"\nactions: []\n")
    with pytest.raises(ValueError, match="digest"):
        textile.main()
