import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from .analysis import analyze_output, write_report
from .auth import token_provider
from .catalog import ROOT, render_agent
from .config import validate_scope
from .contracts import AnalysisResult, DeploymentManifest, EngineInputs, WorkshopConfig
from .discovery import request_digest
from .experiments import verify_engine_conditions, verify_worker_bundle
from .knowledge import require_indexed_corpus
from .runs import save_json
from .service import ServiceClient, contains_fields, require_writes
from .storage import download_asset

ROLES = ("literature", "planner", "runner", "critic")


def _project(config: WorkshopConfig) -> str:
    validate_scope(config)
    return f"/projects/{config.project}"


def _investigation(config: WorkshopConfig, name: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9-]{3,24}", name):
        raise ValueError("investigation name must be 3-24 alphanumeric/hyphen characters")
    return _project(config) + "/investigations/" + name


def _journal(config: WorkshopConfig, name: str, supplied: Path | None) -> Path:
    return supplied or Path(".local") / config.workspace_name / config.project / name


def _agent_payload(config: WorkshopConfig, role: str) -> dict[str, Any]:
    wrapper = json.loads((ROOT / "agents" / f"{role}.json").read_text(encoding="utf-8"))
    source = render_agent(
        wrapper["catalogRole"],
        name=f"{config.project}-{role}",
        model=config.chat_model,
        tool_id=config.tool_id,
        knowledge_base_id=f"/bookshelves/{config.bookshelf_name}/knowledgeBases/{config.knowledge_base_name}",
    )
    extensions = source["discoveryExtensions"]
    definition = {
        "kind": "prompt",
        "model": source["model"]["id"],
        "temperature": source["model"]["options"]["temperature"],
        "instructions": source["instructions"],
    }
    if "outputSchema" in wrapper:
        definition["text"] = {
            "format": {
                "type": "json_schema",
                "name": source["name"] + "Output",
                "schema": wrapper["outputSchema"],
                "strict": True,
            }
        }
    return {
        "name": source["name"],
        **{
            key: extensions[key]
            for key in ("humanInTheLoop", "tools", "knowledgeBases")
            if key in extensions
        },
        "discoveryExtensions": {
            key: value
            for key, value in extensions.items()
            if key not in {"humanInTheLoop", "tools", "knowledgeBases"}
        },
        "foundryDetails": {"definition": definition},
    }


def render_agents(config: WorkshopConfig, resources: DeploymentManifest) -> list[dict[str, Any]]:
    validate_scope(config)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", config.chat_model):
        raise ValueError("use an existing model deployment name, not an ARM ID")
    root = config.workspace_id.split("/workspaces/")[0]
    required = {
        config.workspace_id,
        config.workspace_id + "/projects/" + config.project,
        config.workspace_id + "/chatModelDeployments/" + config.chat_model,
        config.tool_id,
        config.nodepool_id,
        config.input_asset_id,
        config.output_container_id,
        config.output_asset_id,
        config.corpus_asset_id,
        root + "/bookshelves/" + config.bookshelf_name,
    }
    deployed = {
        entry.resource_id.lower()
        for entry in resources.entries
        if entry.state in {"created", "reused"}
    }
    planned = {change.resource_id.lower() for change in resources.plan.changes}
    if (
        not resources.complete
        or resources.plan.blockers
        or resources.plan.tenant_id != config.tenant_id
        or "" in required
        or not {item.lower() for item in required} <= deployed
        or deployed != planned
    ):
        raise ValueError("complete matching deployment manifest is required")
    project_id = config.workspace_id + "/projects/" + config.project
    if not any(
        entry.resource_id.lower() == project_id.lower() and entry.owned
        for entry in resources.entries
    ):
        raise ValueError("team project must be workshop-owned")
    rendered = []
    for role in ROLES:
        payload = _agent_payload(config, role)
        payload["foundryDetails"]["description"] = (
            f"Discovery {role}; official catalog plus workshop overlay. Deployment plan: "
            + resources.plan.sha256
        )
        rendered.append(payload)
    return rendered


def prepare_team_agents(
    config: WorkshopConfig,
    resources: DeploymentManifest,
    *,
    journal: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> list[str]:
    require_writes(config)
    definitions = render_agents(config, resources)
    journal = _journal(config, "agents", journal)
    route = _project(config) + ":upsertAgent"
    with ServiceClient(config, token=token, transport=transport) as client:
        for definition in definitions:
            name = definition["name"]
            existing = client.get(_project(config) + "/agents/" + name)
            client.check_owned(existing, journal / f"{name}.json", "POST", route, definition)
        for definition in definitions:
            name = definition["name"]
            observed = client.ensure_named(
                _project(config) + "/agents/" + name,
                "POST",
                route,
                definition,
                journal / f"{name}.json",
            )
            if observed.get("provisioningState") != "Succeeded":
                raise RuntimeError(f"agent provisioning not complete: {name}; inspect and resume")
    return [str(item["name"]) for item in definitions]


def validate_engine_inputs(config: WorkshopConfig, inputs: Mapping[str, object]) -> EngineInputs:
    if set(inputs) != {
        "input_bundle_uri",
        "initial_state_sha256",
        "bundle_sha256",
        "timesteps",
        "duration",
    }:
        raise ValueError("approved bundle URI/hashes/timesteps/duration are required")
    uri = inputs["input_bundle_uri"]
    if not isinstance(uri, str):
        raise ValueError("input bundle resource URI must be text")
    parsed = urlsplit(uri)
    container = config.input_asset_id.rsplit("/storageAssets/", 1)[0].rsplit("/", 1)[-1]
    if (
        not config.input_asset_id
        or parsed.scheme != "discovery"
        or parsed.netloc != "resources"
        or not parsed.path.startswith(f"/{container}/paths/")
        or not parsed.path.endswith("/")
        or not re.fullmatch(r"/[a-zA-Z0-9._/-]+/", parsed.path)
        or any(part in {".", ".."} for part in parsed.path.split("/"))
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("approved input bundle directory URI is outside scope")
    for key in ("initial_state_sha256", "bundle_sha256"):
        if not isinstance(inputs[key], str) or not re.fullmatch(r"[a-f0-9]{64}", str(inputs[key])):
            raise ValueError(f"{key}: verified SHA-256 required")
    timesteps = inputs["timesteps"]
    if not isinstance(timesteps, list) or timesteps not in (
        ["0.0025", "0.005"],
        ["0.0025", "0.005", "0.01"],
    ):
        raise ValueError("only the approved baseline timestep comparison is supported")
    duration = str(inputs["duration"])
    try:
        if Decimal(duration) != Decimal("2"):
            raise ValueError("the approved physical duration is 2")
    except InvalidOperation as error:
        raise ValueError("duration must be the approved physical time 2") from error
    if not all((config.tool_id, config.nodepool_id, config.image_uri, config.output_container_id)):
        raise ValueError("approved compute/output bindings are required")
    return EngineInputs(
        input_bundle_uri=uri,
        initial_state_sha256=str(inputs["initial_state_sha256"]),
        bundle_sha256=str(inputs["bundle_sha256"]),
        timesteps=[str(item) for item in timesteps],
        duration=duration,
    )


def create_investigation(
    config: WorkshopConfig,
    name: str,
    inputs: Mapping[str, object],
    *,
    journal: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> str:
    require_writes(config)
    base = _investigation(config, name)
    approved = validate_engine_inputs(config, inputs)
    journal = _journal(config, name, journal)
    template = json.loads(
        (ROOT / "scenarios/materials-md/prompts/engine-task.json").read_text(encoding="utf-8")
    )
    arguments = [
        "python3",
        "-B",
        "/inputs/driver.py",
        "run",
        "--input",
        "/inputs",
        "--output",
        "/outputs",
        "--timeout",
        "300",
        "--report",
        "--bundle-sha256",
        str(approved["bundle_sha256"]),
        "--initial-state-sha256",
        str(approved["initial_state_sha256"]),
        "--duration",
        approved["duration"],
        "--timesteps",
        *approved["timesteps"],
    ]
    execution = {
        "toolId": config.tool_id,
        "nodePool": config.nodepool_id,
        "imageUri": config.image_uri,
        "language": "python3",
        "command": " ".join(arguments),
        "code": (
            "import subprocess\n"
            f"raise SystemExit(subprocess.run({arguments!r}, check=False).returncode)\n"
        ),
        "inputMounts": [{"uri": approved["input_bundle_uri"], "mountPath": "/inputs"}],
        "outputMounts": ["/outputs"],
        "outputStorageContainerName": config.output_container_id.rsplit("/", 1)[-1],
    }
    contract = {
        "objective": template["objective"],
        "inputs": approved,
        "execution": execution,
        "constraints": template["constraints"],
        "validation": template["validation"],
    }
    body = {
        "displayName": "Discovery bounded MD comparison",
        "description": json.dumps(contract, sort_keys=True, ensure_ascii=False),
        "tags": [{"key": "discovery-contract", "value": request_digest(contract)}],
    }
    with ServiceClient(config, token=token, transport=transport) as client:
        client.ensure_named(base, "PUT", base, body, journal / "investigation.json")
        previous: list[str] = []
        for role in ROLES:
            task = {
                "title": f"Discovery {role}",
                "priority": "Medium",
                "description": json.dumps(
                    {**contract, "role": role, "instructions": template["roles"][role]},
                    sort_keys=True,
                    ensure_ascii=False,
                ),
                "assignedTo": {"id": f"{config.project}-{role}", "type": "Application"},
                "dependsOn": previous,
                "validationRequirements": template["validation"]["required_checks"]
                if role in {"runner", "critic"}
                else ["Stay within the supplied protocol and cite actual evidence."],
                "storageAssetIds": [config.input_asset_id],
            }
            accepted = client.submit_once("POST", base + "/tasks", task, journal / f"{role}.json")
            task_name = accepted["response"].get("name")
            if not isinstance(task_name, str) or not re.fullmatch(r"[a-zA-Z0-9-]{1,75}", task_name):
                raise RuntimeError(f"uncertain task identity; inspect {journal / f'{role}.json'}")
            observed = client.get(base + "/tasks/" + task_name)
            if observed is None or not contains_fields(observed, task):
                raise ValueError("created task is missing or differs from its approved contract")
            previous = [task_name]
    return name


def engine_status(
    config: WorkshopConfig,
    investigation_id: str,
    *,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> dict[str, Any]:
    with ServiceClient(config, token=token, transport=transport) as client:
        result = client.get(_investigation(config, investigation_id) + "/discoveryEngine")
    if result is None or result.get("discoveryEngineStatus") not in {"Active", "Inactive"}:
        raise ValueError("Engine state not observed")
    return result


def start_engine(
    config: WorkshopConfig,
    investigation_id: str,
    *,
    journal: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
    arm_token: Callable[[], str] | None = None,
) -> str:
    require_writes(config)
    base = _investigation(config, investigation_id)
    if config.chat_model != "gpt-5-4":
        raise ValueError("the guided Engine requires the existing default gpt-5-4 deployment")
    model_id = config.workspace_id + "/chatModelDeployments/gpt-5-4"
    acquire = arm_token or token_provider(config, "arm")
    with httpx.Client(transport=transport, timeout=30, follow_redirects=False) as http:
        response = http.get(
            "https://management.azure.com" + model_id,
            params={"api-version": config.api_version},
            headers={"Authorization": f"Bearer {acquire()}"},
        )
        if response.status_code == 404:
            raise ValueError("required Engine model gpt-5-4 is missing")
        response.raise_for_status()
        if response.json().get("properties", {}).get("provisioningState") != "Succeeded":
            raise ValueError("gpt-5-4 provisioning is not complete")
    journal = _journal(config, investigation_id, journal)
    require_indexed_corpus(config, transport=transport, token=token)
    with ServiceClient(config, token=token, transport=transport) as client:
        observed_engine = client.get(base + "/discoveryEngine")
        active = (
            observed_engine is not None and observed_engine.get("discoveryEngineStatus") == "Active"
        )
        for role in ROLES:
            record = json.loads((journal / f"{role}.json").read_text(encoding="utf-8"))
            name = record["response"]["name"]
            if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9-]{1,75}", name):
                raise ValueError("invalid prepared service task name")
            requested = record["request"]["body"]
            client.journal(journal / f"{role}.json", "POST", base + "/tasks", requested)
            observed = client.get(base + "/tasks/" + name)
            agent = client.get(_project(config) + "/agents/" + f"{config.project}-{role}")
            if observed is None or not contains_fields(observed, requested):
                raise ValueError("all four prepared service tasks are required")
            if not active and observed.get("status") != "New":
                raise ValueError("initial Engine tasks are not New; instructor review required")
            if (
                agent is None
                or agent.get("provisioningState") != "Succeeded"
                or not contains_fields(agent, _agent_payload(config, role))
            ):
                raise ValueError(f"required service agent is not ready or changed: {role}")
        if active:
            return "Active"
        if (journal / "start.json").exists():
            raise ValueError("Engine already requested once; inspect before restarting")
        template = json.loads(
            (ROOT / "scenarios/materials-md/prompts/engine-task.json").read_text(encoding="utf-8")
        )
        client.submit_once(
            "PATCH",
            base + "/discoveryEngine",
            {"systemPrompt": template["engine_system_prompt"]},
            journal / "engine-config.json",
            content_type="application/merge-patch+json",
        )
        client.submit_once("POST", base + "/discoveryEngine:start", {}, journal / "start.json")
    return str(
        engine_status(config, investigation_id, transport=transport, token=token)[
            "discoveryEngineStatus"
        ]
    )


def stop_engine(
    config: WorkshopConfig,
    investigation_id: str,
    *,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> dict[str, Any]:
    require_writes(config)
    route = _investigation(config, investigation_id) + "/discoveryEngine:stop"
    try:
        with ServiceClient(config, token=token, transport=transport) as client:
            response = client.request("POST", route)
            response.raise_for_status()
        return engine_status(config, investigation_id, transport=transport, token=token)
    except (httpx.HTTPError, ValueError) as error:
        raise RuntimeError(
            f"Engine stop unconfirmed: {investigation_id}; it may still be running and billable"
        ) from error


def shared_output_assets(config: WorkshopConfig, tasks: Sequence[Mapping[str, Any]]) -> list[str]:
    validate_scope(config)
    assets: set[str] = set()
    prefix = config.output_container_id + "/storageAssets/"
    for task in tasks:
        for asset in task.get("taskResult", {}).get("storageAssetIds", []):
            if (
                not config.output_container_id
                or not isinstance(asset, str)
                or not asset.lower().startswith(prefix.lower())
                or not re.fullmatch(r"[a-zA-Z0-9-]+", asset[len(prefix) :])
            ):
                raise ValueError("shared output asset is outside the team scope")
            assets.add(asset)
    if not assets:
        raise ValueError("no actual shared result asset IDs; chat claims are not result assets")
    return sorted(assets)


def investigation_tasks(config: WorkshopConfig, name: str) -> list[dict[str, Any]]:
    with ServiceClient(config) as client:
        response = client.get(_investigation(config, name) + "/tasks")
    if (
        response is None
        or response.get("nextLink")
        or not isinstance(response.get("value"), list)
        or not all(isinstance(item, dict) for item in response["value"])
    ):
        raise ValueError("complete bounded task list not available; inspect service pagination")
    return list(response["value"])


def collect_engine(
    config: WorkshopConfig,
    name: str,
    asset_id: str,
    inputs: Mapping[str, object],
    destination: Path,
) -> dict[str, object]:
    approved = validate_engine_inputs(config, inputs)
    tasks = investigation_tasks(config, name)
    runner_tasks = [
        task for task in tasks if task.get("assignedTo", {}).get("id") == config.project + "-runner"
    ]
    if asset_id not in shared_output_assets(config, runner_tasks):
        raise ValueError("selected asset was not shared by this investigation's Runner")
    download_asset(config, asset_id, destination)
    (destination / "source.json").touch(exist_ok=False)
    save_json(
        destination / "source.json",
        {
            "workspace_id": config.workspace_id,
            "project": config.project,
            "investigation_id": name,
            "asset_id": asset_id,
            "retrieved_at": datetime.now(UTC).isoformat(),
            "tasks": tasks,
        },
    )
    verify_worker_bundle(destination / "inputs", str(approved["bundle_sha256"]))
    metadata = json.loads((destination / "inputs/experiment.json").read_text(encoding="utf-8"))
    verify_engine_conditions(
        metadata, approved["initial_state_sha256"], approved["timesteps"], approved["duration"]
    )
    numeric = analyze_output(metadata, destination)
    write_report(numeric, destination / "verified-report")
    critics = [
        task
        for task in tasks
        if task.get("assignedTo", {}).get("id") == config.project + "-critic"
        and task.get("taskResult", {}).get("text")
    ]
    if len(critics) > 1:
        raise ValueError("multiple Critic results; explicit instructor reconciliation required")
    assessment = (
        json.loads(critics[0]["taskResult"]["text"])
        if critics
        else {"status": "not_available", "message": "Critic result has not been returned."}
    )
    if not isinstance(assessment, dict):
        raise ValueError("Critic structured output must be a JSON object")
    result = {
        **enforce_numeric_verdict(numeric, assessment),
        "asset_id": asset_id,
        "investigation_id": name,
        "report": str(destination / "verified-report"),
    }
    (destination / "verified-result.json").touch(exist_ok=False)
    save_json(destination / "verified-result.json", result)
    return result


def enforce_numeric_verdict(
    numeric: AnalysisResult, assessment: Mapping[str, object]
) -> dict[str, object]:
    return {
        "scientific_verdict": "insufficient_evidence"
        if numeric.issues
        else numeric.scientific_verdict,
        "numeric_valid": not numeric.issues,
        "issues": [asdict(issue) for issue in numeric.issues],
        "metrics": numeric.metrics,
        "agent_assessment": dict(assessment),
    }
