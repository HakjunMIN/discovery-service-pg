import importlib
import json
import subprocess
from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest

from postech_lab.contracts import (
    AnalysisResult,
    DeploymentManifest,
    DeploymentPlan,
    ManagedResource,
    ResourceChange,
    ValidationIssue,
)


def api():
    assert importlib.util.find_spec("postech_lab.agents"), "service agent adapter is missing"
    return importlib.import_module("postech_lab.agents")


def deployment(config):
    root = config.workspace_id.split("/workspaces/")[0]
    ids = [
        config.workspace_id,
        config.workspace_id + "/projects/" + config.project,
        config.workspace_id + "/chatModelDeployments/gpt-5-4",
        config.tool_id,
        config.nodepool_id,
        config.input_asset_id,
        config.output_container_id,
        config.output_asset_id,
        config.corpus_asset_id,
        root + "/bookshelves/" + config.bookshelf_name,
    ]
    plan = DeploymentPlan(
        "deploy",
        config.tenant_id,
        "postech-md",
        "offline-manifest.json",
        tuple(ResourceChange("create", value, "2026-06-01", {}) for value in ids),
        (),
        {},
        "2026-12-02T00:00:00Z",
        "2026-12-10T08:00:00Z",
        "2000",
        "1000",
        (),
    )
    return DeploymentManifest(
        plan,
        [ManagedResource(value, "created", True, result_state={"id": value}) for value in ids],
    )


def approved_inputs():
    return {
        "input_bundle_uri": "discovery://resources/postech-md-common/paths/bundles/rehearsal/",
        "initial_state_sha256": "b" * 64,
        "bundle_sha256": "c" * 64,
        "timesteps": ["0.0025", "0.005"],
        "duration": "2",
    }


def service_cloud(*, lose_task_response=False):
    resources = {}
    writes = []
    tasks = []

    def handle(request):
        path = request.url.path
        if request.method == "GET":
            if path.endswith("/tasks"):
                return httpx.Response(200, json={"value": tasks})
            if path not in resources:
                return httpx.Response(404)
            return httpx.Response(200, json=resources[path])
        body = json.loads(request.content) if request.content else {}
        writes.append((request.method, path, body))
        if path.endswith(":upsertAgent"):
            target = path.removesuffix(":upsertAgent") + "/agents/" + body["name"]
            resources[target] = {**body, "provisioningState": "Succeeded"}
            return httpx.Response(200, json=resources[target])
        if path.endswith("/tasks"):
            task = {**body, "name": f"generated-task-{len(tasks)}", "status": "New"}
            tasks.append(task)
            resources[path + "/" + task["name"]] = task
            if lose_task_response:
                raise httpx.ReadTimeout("task created but response lost", request=request)
            return httpx.Response(200, json=task)
        if path.endswith("/discoveryEngine:start"):
            resources[path.removesuffix(":start")] = {"discoveryEngineStatus": "Active"}
            return httpx.Response(200, json={"discoveryEngineStatus": "Active"})
        resources[path] = body
        return httpx.Response(200, json=body)

    return resources, writes, tasks, httpx.MockTransport(handle)


def test_agent_payloads_use_deployment_name_and_approved_bindings(service_config_factory):
    agents = api()
    config = service_config_factory()
    rendered = agents.render_agents(config, deployment(config))
    by_role = {item["name"].rsplit("-", 1)[1]: item for item in rendered}
    assert {item["foundryDetails"]["definition"]["model"] for item in rendered} == {"gpt-5-4"}
    assert by_role["literature"]["knowledgeBases"] == [
        {"knowledgeBaseId": "/bookshelves/postech-md/knowledgeBases/md-knowledge"}
    ]
    assert by_role["runner"]["tools"] == [{"toolId": config.tool_id, "confirmation": "Enabled"}]
    assert all(item["humanInTheLoop"] == "Enabled" for item in rendered)
    critic = by_role["critic"]["foundryDetails"]["definition"]["text"]["format"]
    assert critic["strict"] is True
    assert {"invalid", "insufficient_evidence"} <= set(
        critic["schema"]["properties"]["scientific_verdict"]["enum"]
    )
    with pytest.raises(ValueError, match="deployment name"):
        agents.render_agents(
            replace(config, chat_model=config.workspace_id + "/chatModelDeployments/gpt-5-4"),
            deployment(config),
        )


def test_existing_foreign_agent_is_not_replaced(tmp_path, service_config_factory):
    agents = api()
    config = service_config_factory()
    resources, writes, _, transport = service_cloud()
    resources["/projects/postech-md-team1/agents/postech-md-team1-critic"] = {
        "name": "postech-md-team1-critic",
        "foundryDetails": {"description": "another person's existing agent"},
    }
    with pytest.raises(ValueError, match="unowned"):
        agents.prepare_team_agents(
            config,
            deployment(config),
            journal=tmp_path / "agents",
            transport=transport,
            token=lambda: "offline",
        )
    assert not writes


def test_owned_agent_preparation_does_not_create_new_versions(tmp_path, service_config_factory):
    agents = api()
    config = service_config_factory()
    _, writes, _, transport = service_cloud()
    for _ in range(2):
        result = agents.prepare_team_agents(
            config,
            deployment(config),
            journal=tmp_path / "agents",
            transport=transport,
            token=lambda: "offline",
        )
        assert len(result) == 4
    assert len(writes) == 4


def test_task_contains_inputs_constraints_and_validation_without_chat_context(
    tmp_path, service_config_factory
):
    agents = api()
    config = service_config_factory()
    _, writes, tasks, transport = service_cloud()
    for _ in range(2):
        assert (
            agents.create_investigation(
                config,
                "md-rehearsal",
                approved_inputs(),
                journal=tmp_path / "investigation",
                transport=transport,
                token=lambda: "offline",
            )
            == "md-rehearsal"
        )
    assert len(tasks) == 4
    assert "POSTECH" not in writes[0][2]["displayName"]
    assert writes[0][2]["tags"][0]["key"] == "discovery-contract"
    assert all("POSTECH" not in task["title"] for task in tasks)
    runner = tasks[2]
    prompt = json.loads(runner["description"])
    assert prompt["inputs"] == approved_inputs()
    assert prompt["constraints"]["max_compute_operations"] == 1
    assert prompt["constraints"]["timeout_seconds"] == 300
    assert prompt["execution"]["toolId"] == config.tool_id
    assert prompt["execution"]["inputMounts"] == [
        {"uri": approved_inputs()["input_bundle_uri"], "mountPath": "/inputs"}
    ]
    assert prompt["execution"]["outputStorageContainerName"] == "postech-md-team1"
    assert prompt["validation"]["numeric_verdict_is_authoritative"] is True
    assert runner["assignedTo"] == {"id": "postech-md-team1-runner", "type": "Application"}
    assert runner["dependsOn"] == ["generated-task-1"]
    assert tasks[3]["dependsOn"] == ["generated-task-2"]
    assert all(not path.endswith(":start") for _, path, _ in writes)


def test_missing_engine_model_blocks_start(tmp_path, service_config_factory):
    agents = api()
    config = service_config_factory()
    _, writes, _, transport = service_cloud()
    with pytest.raises(ValueError, match="gpt-5-4"):
        agents.start_engine(
            config,
            "md-rehearsal",
            journal=tmp_path / "investigation",
            transport=transport,
            token=lambda: "offline",
            arm_token=lambda: "offline-arm",
        )
    assert not writes


def test_outputs_are_shared_as_assets(service_config_factory):
    agents = api()
    config = service_config_factory()
    asset = config.output_container_id + "/storageAssets/shared-results"
    tasks = [
        {"name": "generated-task-2", "taskResult": {"text": "done", "storageAssetIds": [asset]}}
    ]
    assert agents.shared_output_assets(config, tasks) == [asset]
    with pytest.raises(ValueError, match="shared"):
        agents.shared_output_assets(config, [{"taskResult": {"text": "I saved the output"}}])
    with pytest.raises(ValueError, match="scope"):
        agents.shared_output_assets(
            config, [{"taskResult": {"storageAssetIds": [asset.replace("team1", "team2")]}}]
        )


def test_agent_validation_cannot_override_failed_numeric_checks():
    agents = api()
    numeric = AnalysisResult(
        {}, [ValidationIssue("incomplete", "missing final timestep")], "insufficient_evidence"
    )
    result = agents.enforce_numeric_verdict(
        numeric, {"scientific_verdict": "supported", "numeric_valid": True, "issues": []}
    )
    assert result["scientific_verdict"] == "insufficient_evidence"
    assert result["numeric_valid"] is False
    assert result["issues"][0]["code"] == "incomplete"
    assert result["agent_assessment"]["scientific_verdict"] == "supported"


def test_stop_engine_uses_only_requested_investigation(service_config_factory):
    agents = api()
    requests = []

    def handle(request):
        requests.append((request.method, request.url.path))
        return httpx.Response(
            200,
            json={"discoveryEngineStatus": "Inactive" if request.method == "POST" else "Active"},
        )

    observed = agents.stop_engine(
        service_config_factory(),
        "md-rehearsal",
        transport=httpx.MockTransport(handle),
        token=lambda: "offline",
    )
    assert observed["discoveryEngineStatus"] == "Active"
    assert requests == [
        ("POST", "/projects/postech-md-team1/investigations/md-rehearsal/discoveryEngine:stop"),
        ("GET", "/projects/postech-md-team1/investigations/md-rehearsal/discoveryEngine"),
    ]


def test_unknown_task_creation_cannot_duplicate_remote_tasks(tmp_path, service_config_factory):
    agents = api()
    _, _, tasks, transport = service_cloud(lose_task_response=True)
    for _ in range(2):
        with pytest.raises(RuntimeError, match="uncertain"):
            agents.create_investigation(
                service_config_factory(),
                "md-rehearsal",
                approved_inputs(),
                journal=tmp_path / "investigation",
                transport=transport,
                token=lambda: "offline",
            )
    assert len(tasks) == 1


@pytest.mark.parametrize(
    "drift", ["none", "confirmation_disabled", "partial_index", "completed_task"]
)
def test_engine_start_requires_ready_unchanged_dependencies(
    tmp_path, service_config_factory, drift
):
    agents = api()
    config = service_config_factory()
    resources, writes, tasks, transport = service_cloud()
    agents.prepare_team_agents(
        config,
        deployment(config),
        journal=tmp_path / "agents",
        transport=transport,
        token=lambda: "offline",
    )
    agents.create_investigation(
        config,
        "md-rehearsal",
        approved_inputs(),
        journal=tmp_path / "investigation",
        transport=transport,
        token=lambda: "offline",
    )
    resources[config.workspace_id + "/chatModelDeployments/gpt-5-4"] = {
        "id": config.workspace_id + "/chatModelDeployments/gpt-5-4",
        "properties": {"provisioningState": "Succeeded"},
    }
    resources["/knowledgeBases/md-knowledge"] = {
        "name": "md-knowledge",
        "provisioningState": "Succeeded",
        "status": "Succeeded",
        "lastIndexingRun": {
            "status": "Succeeded",
            "indexingMetrics": {
                "documentsProcessed": 2,
                "documentsFailed": 0,
                "documentsTotal": 2,
                "indexingPercentageComplete": 100,
            },
        },
    }
    if drift == "confirmation_disabled":
        resources["/projects/postech-md-team1/agents/postech-md-team1-runner"]["tools"][0][
            "confirmation"
        ] = "Disabled"
    elif drift == "partial_index":
        resources["/knowledgeBases/md-knowledge"]["lastIndexingRun"]["indexingMetrics"][
            "documentsFailed"
        ] = 1
    elif drift == "completed_task":
        tasks[2]["status"] = "Complete"
    before = len(writes)
    kwargs = {
        "journal": tmp_path / "investigation",
        "transport": transport,
        "token": lambda: "offline",
        "arm_token": lambda: "offline-arm",
    }
    if drift != "none":
        with pytest.raises(ValueError):
            agents.start_engine(config, "md-rehearsal", **kwargs)
        assert len(writes) == before
    else:
        assert agents.start_engine(config, "md-rehearsal", **kwargs) == "Active"
        assert agents.start_engine(config, "md-rehearsal", **kwargs) == "Active"
        assert [path for _, path, _ in writes[before:]] == [
            "/projects/postech-md-team1/investigations/md-rehearsal/discoveryEngine",
            "/projects/postech-md-team1/investigations/md-rehearsal/discoveryEngine:start",
        ]


def test_stop_failure_reports_engine_may_still_be_running(service_config_factory):
    agents = api()
    with pytest.raises(RuntimeError, match="unconfirmed"):
        agents.stop_engine(
            service_config_factory(),
            "md-rehearsal",
            transport=httpx.MockTransport(lambda request: httpx.Response(503)),
            token=lambda: "offline",
        )


def test_engine_code_environment_runs_only_the_bound_worker_and_preserves_failure(
    tmp_path, service_config_factory, monkeypatch
):
    agents = api()
    _, _, tasks, transport = service_cloud()
    agents.create_investigation(
        service_config_factory(),
        "md-rehearsal",
        approved_inputs(),
        journal=tmp_path / "investigation",
        transport=transport,
        token=lambda: "offline",
    )
    execution = json.loads(tasks[2]["description"])["execution"]
    assert "code" in execution, "the tool exposes a Python code environment, not a shell action"
    commands = []

    def run(arguments, **kwargs):
        commands.append((arguments, kwargs))
        return SimpleNamespace(returncode=17)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(SystemExit) as result:
        exec(compile(execution["code"], "<engine-code-environment>", "exec"), {})
    assert result.value.code == 17
    assert commands == [
        (
            [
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
                "c" * 64,
                "--initial-state-sha256",
                "b" * 64,
                "--duration",
                "2",
                "--timesteps",
                "0.0025",
                "0.005",
            ],
            {"check": False},
        )
    ]
