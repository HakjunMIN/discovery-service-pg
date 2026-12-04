# POSTECH Materials MD Lab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 개인 GitHub Copilot에서 기존 Azure Discovery에 연결해 실제 MD 계산과 연구 검증을 수행하는 실습 리포지토리 및 사전 배포 환경을 완성한다.

**Architecture:** 로컬 Copilot은 연구 인터페이스, Python CLI는 재현 가능한 서비스 호출·실험·검증 경계로 사용한다. 공통 Bookshelf·계산 도구와 팀별 프로젝트·에이전트를 기존 Workspace에 준비하며, 기본 직접 계산 경로와 마지막 Discovery Engine 경로를 모두 지원한다. Azure 변경은 검토된 계획·비용·승인 manifest를 거친다.

**Tech Stack:** Python 3.11+, dataclasses/argparse/tomllib, HTTPX, Azure Identity, Azure Storage Blob, matplotlib, pytest, Ruff, mypy; 기존 LAMMPS 컨테이너; Azure ARM/Bicep 및 Discovery REST/MCP; VS Code GitHub Copilot.

**Spec:** `docs/superpowers/specs/2026-12-02-postech-materials-md-lab-design.md`

## Global Constraints

- 공통 주제는 소재·분자동역학 실험의 신뢰성 검증이다.
- 연구원은 각자의 GitHub Copilot으로 진행자의 기존 Azure Discovery에 연결한다.
- GitHub Copilot에는 3일 유효 $100 크레딧을 활용한다. Azure 비용은 별도의 진행자 샌드박스에서 부담한다.
- 학생용 로컬 도구는 VS Code, Git, Copilot, Azure CLI, Python으로 제한한다.
- 기본 계산 요청은 2 CPU / 4 GiB, GPU 0, 최대 실행 5분을 목표로 한다.
- 현재 공유 CPU 노드풀의 최대 1대를 기본으로 유지한다.
- 초기 기본 크기는 256개 입자이며, 경계·밀도·질량·포텐셜·cutoff를 고정한다.
- 기본은 2조건, 추가 1조건은 선택이다.
- 시간 간격만 바꾸고, 비교하는 총 물리적 시간은 동일하게 유지한다.
- 기본 에너지 계약은 전체 에너지이며, 생산 구간은 외부 열원·thermostat가 없는 NVE이다.
- 공통 Small Bookshelf 1개와 KB 1개, 팀별 Project와 Literature·Planner·Runner·Critic을 준비한다.
- 기존 `waterdemo`, 공유 도구·모델·노드풀·네트워크를 덮어쓰거나 자동 확장하지 않는다.
- Copilot 모델은 서비스 Engine 모델을 대체하지 않는다. 기존 `gpt-5-4`를 유지한다.
- 학생은 Studio에 접속하지 않고 기본 실습을 수행해야 한다. 진행자 Studio 사용은 허용한다.
- Bookshelf 실제 생성은 추가 관리형 인프라·예상 유지비·사용 기간 승인 후 수행한다.
- 공개 데이터만 사용한다. 토큰·명단·실제 설정·개인 결과는 Git에서 제외한다.
- Git 초기화는 구현 시작 시 수행하되 기존 저장소가 생겼다면 변경 상태를 먼저 확인한다. 원격 저장소 생성·push는 별도 요청 없이 수행하지 않는다.
- 아래 commit 단계는 실행 세션에 적용되는 필수 Co-authored-by/Copilot-Session trailers를 포함한다.
- 후속 사용자 요청에 따라 `microsoft/discovery` 공식 에이전트·연구 스킬·유사 스타터킷을 우선 재사용한다. 원본 commit/hash/license를 고정하고 교육용 변경은 별도 overlay로 남긴다.
- `chemistry-and-materials` 전체 배포 대신 LAMMPS 중심 subset을 사용한다. 공식 deployer의 일괄 `Disabled` 확인 설정은 계승하지 않는다.

## Review Focus

1. LJ 기본 thermo 정규화로 전체 에너지와 입자당 에너지가 섞이는 입력: 단위를 조용히 추정하지 않고 거부한다. Task 3.
2. 다른 초기 상태·같은 step 수지만 다른 물리 시간인 비교: 그럴듯한 그래프를 내기 전에 불일치를 검출한다. Tasks 2~3.
3. 제출 응답 유실·429·인증 만료: 계산을 중복 제출하거나 다른 자격 증명으로 재시도하지 않는다. Tasks 1·4.
4. 부분 출력·NaN·빈 로그·경로 이탈: 실패 원인을 보존하고 결과를 성공으로 게시하지 않는다. Tasks 3~4.
5. 다른 팀 데이터·관리 권한 없는 게스트·취소 후 잔여 작업: 프로젝트와 실제 Blob 권한을 함께 확인하고 진행자가 실행 상태를 추적할 수 있게 한다. Tasks 4·5·8.

---

## File Structure and Shared Contracts

```text
src/postech_lab/
  config.py, auth.py, contracts.py   # 계정/범위/서비스 계약
  experiments.py, analysis.py       # 물리 입력과 결정적 수치 판정
  discovery.py, storage.py, runs.py  # 원격 실행·상태·산출물
  provisioning.py, knowledge.py     # 진행자 준비와 Bookshelf
  agents.py                        # 에이전트와 Engine
  cli.py                            # 학생·진행자 명령
tools/md/driver.py                  # VM 내 실험 실행기
tools/md/tool.json                  # 별도 실습 도구 정의
agents/{literature,planner,runner,critic}.json
infra/{main,bookshelf,projects,storage}.bicep
scripts/instructor/{discover,prepare,rehearse,cleanup}.py
config/{workshop,instructor}.example.toml
scenarios/materials-md/{presets,inputs,knowledge,prompts,expected}/
.github/skills/{postech-connect,postech-md-experiment,postech-review-results,postech-engine}/
labs/{00-connect,01-evidence,02-plan,03-compute,04-engine}/README.md
docs/instructor/{setup,costs,access,runbook,cleanup}.md
tests/{test_config,test_auth,test_experiments,test_analysis,test_runs,
       test_storage,test_provisioning,test_knowledge,test_agents,
       test_cli,test_rehearsal}.py
tests/fixtures/                    # 합성·비민감 API 및 수치 fixtures
```

공통 타입은 `contracts.py`에 정의한다. 잘못된 값은 각 경계에서 명시적 예외와 CLI 비정상 종료로 처리한다.

- `WorkshopConfig`: `tenant_id`, `subscription_id`, `workspace_id`, `project`, `tool_id`, `nodepool_id`, `input_asset_id`, `output_container_id`, `output_asset_id`, `blob_container`, `image_uri`, `workspace_endpoint`, `bookshelf_name`, `knowledge_base_name`, `api_version`.
- `RunPolicy`: `cpu=2`, `ram_gib=4`, `gpu=0`, `execution_timeout_seconds=300`, `queue_timeout_seconds=900`, `max_conditions=3`, `max_atoms=256`, `max_steps_per_condition=10000`.
- `InitialState`: `path`, `sha256`, `seed`, `atoms`, `units`, `potential`, `cutoff`, `lammps_version`, `image_digest`.
- `ExperimentSpec`: `initial_state: InitialState`, `timesteps: tuple[Decimal, ...]`, `duration: Decimal`. 후보값은 Task 2에서 정하고 리허설 후 버전 고정한다.
- `ThermoSample`: `step: int`, `time: float`, `temperature: float`, `total_energy: float`.
- `RunExpectation`: `steps`, `duration`, `atoms`, `epsilon`, `initial_state_hash`, `energy_basis="total"`.
- `ValidationIssue`: `code`, `message`, `evidence_path`. `AnalysisResult`: `metrics`, `issues`, `scientific_verdict`. 플랫폼 실행 상태는 포함하지 않는다.
- `RunReceipt`: `operation_id`, `request_id`, `request_digest`, `workspace_id`, `project`, `output_uri`, `submitted_at`; run 디렉터리에 request/receipt를 보관한다. `RunStatus`: `operation_id`, `state`, `details`(원본 응답).
- `KnowledgeAnswer`: `text`, `citations`, `request_id`. 각 citation에는 `source_id`, `title`, 검증된 `url` 또는 실제 source asset reference를 포함한다.
- `ResourceChange`: `key`, `scope`, `operation`, `desired`, `ownership`. `DeploymentPlan`: `changes`, `cost_evidence`, `retention_window`, `sha256`.
- `DeploymentManifest`: 이 실행에서 생성·변경한 ID와 역할 할당, 이전 값, 버전, 결과. 비밀 값과 참가자 명단은 포함하지 않는다.

실제 구현 문서는 한국어로 통일한다. 위 계약의 필드 이름은 영문을 사용한다.

### Task 1: 실행 가능한 패키지와 읽기 전용 연결 점검

**Files:** Create `pyproject.toml`, `.gitignore`, `src/postech_lab/{__init__,__main__,contracts,config,auth}.py`, `config/workshop.example.toml`, `tests/test_config.py`, `tests/test_auth.py`, `scripts/instructor/discover.py`.

**Interfaces:**
- Produces `load_config(path: Path) -> WorkshopConfig`, `validate_scope(config: WorkshopConfig) -> None`.
- Produces `token_provider(config: WorkshopConfig, audience: Literal["discovery", "arm", "storage", "foundry"]) -> Callable[[], str]`.
- Produces `discover_environment(config: WorkshopConfig) -> dict[str, object]`, a read-only inventory without secrets.

- [ ] **Step 1: Establish the local project and inspect service contracts.** Preserve the approved spec/plan; initialize Git only if no repository exists. Declare the package/dev dependencies and prepare a local virtual environment before the first test run. Read the actual Workspace ARM endpoint, current role definitions, image metadata and MCP `tools/list` using existing authentication. Do not invoke write tools or install deployment stacks. Save only sanitized schemas/examples under `tests/fixtures/contracts/`; keep actual inventory under ignored `.local/`.
- [ ] **Step 2: Write failing tests** `test_rejects_cross_subscription_resource_ids` (tool/nodepool outside the configured subscription fails before network), `test_rejects_non_https_or_unapproved_endpoint`, `test_missing_project_has_actionable_error`, `test_auth_failure_never_falls_back_to_other_identity` (no HTTP request after credential failure), `test_logs_redact_tokens`.
- [ ] **Step 3: Run** `python -m pytest tests/test_config.py tests/test_auth.py -q`; expect missing interfaces or assertion failures, not unrelated missing tooling.
- [ ] **Step 4: Implement the interfaces.** Use `AzureCliCredential` for the specified tenant, not a credential chain that silently switches to an environment service principal. Discovery scope follows verified `https://discovery.azure.com/access_as_user`; validate other audiences from their service contracts. Acquire tokens when needed and never persist them in manifests.
- [ ] **Step 5: Verify** with the same tests plus `python -m ruff check src tests` and `python -m mypy src/postech_lab`. Expect exit 0. Verify public config templates contain placeholders only.
- [ ] **Step 6: Commit** the connection/configuration deliverable.

### Task 2: 동일 초기 상태·동일 물리 시간의 MD 실험 생성

**Files:** Create `src/postech_lab/experiments.py`, `tools/md/driver.py`, `scenarios/materials-md/presets/{baseline,comparison}.json`, `scenarios/materials-md/inputs/README.md`, `tests/test_experiments.py`.

**Interfaces:**
- Consumes `ExperimentSpec`, `InitialState`, `RunPolicy`, `RunExpectation`.
- Produces `validate_experiment(spec: ExperimentSpec, policy: RunPolicy) -> None`.
- Produces `build_inputs(spec: ExperimentSpec, destination: Path) -> list[RunExpectation]`.
- Produces `build_initialization_input(destination: Path, seed: int = 20261210) -> Path` and VM entry `prepare_initial_state(output_dir: Path, seed: int, timeout_seconds: int) -> InitialState`.
- Produces VM entry `run_experiment(input_dir: Path, output_dir: Path, timeout_seconds: int) -> int` in `driver.py`.

- [ ] **Step 1: Write failing tests** `test_equal_duration_changes_step_count` asserting duration `2.0`, dt `0.0025/0.005` produce `800/400` steps; `test_non_integral_duration_is_rejected`; `test_all_conditions_use_same_restart_hash`; `test_resource_and_condition_caps` rejecting 257 atoms, 4 conditions or over 10000 steps; `test_nve_input_has_explicit_total_energy_output` requiring `thermo_modify norm no` and no production thermostat/heat source.

```python
# test_equal_duration_changes_step_count: spec uses the same fixed InitialState.
expectations = build_inputs(spec, tmp_path)
assert [item.steps for item in expectations] == [800, 400]
assert {item.duration for item in expectations} == {Decimal("2.0")}
assert {item.initial_state_hash for item in expectations} == {spec.initial_state.sha256}
```
- [ ] **Step 2: Run** `python -m pytest tests/test_experiments.py -q`; expect failures for missing experiment implementation.
- [ ] **Step 3: Implement validation and input generation.** Use Decimal for duration/step arithmetic. Candidate core presets are dt `0.0025/0.005`, optional `0.01`, duration `2.0` LJ units. Generate a 256-particle periodic FCC LJ system with density `0.8442`, mass/epsilon/sigma `1`, force-shifted cutoff `3.0`, fixed initialization seed `20261210`; initialization uses target temperature `1.0`, timestep `0.0025`, an initial 2000-step NVT equilibration and a saved restart. Treat these as calibration candidates, not evidence that equilibrium has been reached. Inspect temperature/energy stability in Task 8 and version any justified preparation changes. Production starts from that same restart with the thermostat removed. Confirm the deployed LAMMPS build supports the selected pair style before online execution; never silently change the force field.
- [ ] **Step 4: Implement the VM driver.** Run each condition from the same restart using an argument-list subprocess. Enforce the remaining 300-second execution budget across the whole job, not per condition; stop on failed commands and retain available logs. Emit input hashes and total-energy convention alongside raw results. Match the actual image entrypoint observed in Task 1 rather than assuming shell semantics.
- [ ] **Step 5: Verify** experiment tests with a stub executable that exercises timeout/nonzero exit and output preservation. This is not a real LAMMPS validation; label it accordingly. No cloud job in this task.
- [ ] **Step 6: Commit** the reproducible experiment generator and driver.

### Task 3: 원시 결과 분석·판정·그림

**Files:** Create `src/postech_lab/analysis.py`, `tests/test_analysis.py`, `tests/fixtures/thermo/{valid,empty,truncated,nonfinite,per_atom}.log`.

**Interfaces:**
- Consumes `ThermoSample`, `RunExpectation`, `AnalysisResult`, `ValidationIssue`.
- Produces `parse_thermo(path: Path, expectation: RunExpectation) -> list[ThermoSample]`.
- Produces `analyze_samples(samples: Sequence[ThermoSample], expectation: RunExpectation) -> AnalysisResult`.
- Produces `compare_results(results: Sequence[AnalysisResult], expectations: Sequence[RunExpectation]) -> AnalysisResult`.
- Produces `write_report(result: AnalysisResult, destination: Path) -> list[Path]`.

- [ ] **Step 1: Write failing tests** for normalization: `N=256`, epsilon `1`, initial energy `-1000`, final `-999.744` must yield normalized change `0.001` within numerical tolerance. `test_per_atom_energy_is_rejected` must not divide an already normalized energy again.

```python
# test_total_energy_normalization: completed samples span the expected duration.
result = analyze_samples(samples, expectation)
assert result.metrics["max_abs_normalized_energy_change"] == pytest.approx(0.001)
assert result.issues == []
```
- [ ] **Step 2: Add tests** `test_mismatched_initial_state_or_duration_blocks_comparison`; `test_empty_truncated_nan_outputs_are_not_success`; `test_identical_energies_allow_zero_drift_without_claiming_superiority`; `test_platform_success_does_not_override_invalid_science`.
- [ ] **Step 3: Run** `python -m pytest tests/test_analysis.py -q`; expect failures against missing analysis.
- [ ] **Step 4: Implement the interfaces.** Calculate maximum absolute normalized change and least-squares slope against physical time. Require finite values and completed expected steps/time. Keep scientific verdict independent of job status. Generate metrics CSV, itemized `validation.json`, Agg-backend plots and a report with sources/limitations; do not generate numeric evidence with an LLM.
- [ ] **Step 5: Verify** the analysis tests and open one generated plot to check axes, units, labels and condition identification. Do not snapshot-test pixel identities.
- [ ] **Step 6: Commit** the numerical analysis deliverable.

### Task 4: 실제 작업 제출·상태·취소·파일 왕복 어댑터

**Files:** Create `src/postech_lab/{discovery,storage,runs}.py`, `tests/{test_runs,test_storage}.py`.

**Interfaces:**
- Consumes `WorkshopConfig`, `RunPolicy`, token provider, Task 2 inputs, Task 3 analysis.
- Produces `DiscoveryClient(config: WorkshopConfig, token: Callable[[], str], transport: httpx.BaseTransport | None = None)`.
- Methods `submit(payload: Mapping[str, object], request_id: str) -> RunReceipt`, `status(receipt: RunReceipt) -> RunStatus`, `cancel(receipt: RunReceipt) -> RunStatus`.
- Produces `upload_inputs(config: WorkshopConfig, source: Path) -> str`, `download_outputs(config: WorkshopConfig, receipt: RunReceipt, destination: Path) -> list[Path]`.
- Produces `execute_run(config: WorkshopConfig, spec: ExperimentSpec, destination: Path) -> RunReceipt`, `resume_run(config: WorkshopConfig, receipt: RunReceipt) -> RunStatus`.

- [ ] **Step 1: Write failing HTTP/Blob-contract tests** for GA `2026-06-01` tool submission using discovered `workspaceApiUri`, flat resource overrides and `discovery://storageassets/...` mounts; reject an agent conversation `discovery://resources/...` URI used as a mount.
- [ ] **Step 2: Add tests** `test_ambiguous_post_timeout_is_not_retried` asserting one submission and explicit unknown state; `test_resume_polls_existing_operation_only`; `test_429_get_honors_retry_after_and_deadline`; `test_download_rejects_traversal_and_cross_container_refs`; `test_cancel_failure_keeps_job_unconfirmed`.

```python
# test_ambiguous_post_timeout_is_not_retried: mocked server accepts then drops response.
with pytest.raises(SubmissionUncertain):
    client.submit(payload, request_id="test-request")
assert submitted_request_count == 1
# Define SubmissionUncertain in contracts.py; retain request_id/request_digest in the error.
```
- [ ] **Step 3: Run** `python -m pytest tests/test_runs.py tests/test_storage.py -q`; expect failures for missing adapters.
- [ ] **Step 4: Implement transport, receipt persistence and polling.** Write a request manifest before POST and receipt immediately after success. Follow verified MCP/REST schemas; use known POST `/tools/projects/{project}:run` and GET operation routes, without inventing agent/KB routes. Retry only safe reads within a deadline; an uncertain write requires reconciliation, not resubmission. Request tokens for the correct service and never forward them to unapproved redirects.
- [ ] **Step 5: Implement data transfer and cancellation.** Use Entra-authorized Blob access and exact approved asset/container references. Validate output relative paths on Windows and macOS. Wait for cancellation outcome; if unconfirmed, print the operation ID and remediation rather than reporting stopped.
- [ ] **Step 6: Verify** all adapter tests, including a complete fake submit/status/download/analyze flow. Explicitly label the fake fixture as offline.
- [ ] **Step 7: Commit** the remote execution adapter.

### Task 5: 비용·변경 승인에 묶인 진행자 배포 기능

**Files:** Create `src/postech_lab/provisioning.py`, `infra/{main,bookshelf,projects,storage}.bicep`, `tools/md/tool.json`, `config/instructor.example.toml`, `scripts/instructor/{prepare,cleanup}.py`, `docs/instructor/{costs,access,cleanup}.md`, `tests/test_provisioning.py`.

**Interfaces:**
- Consumes config, read-only inventory, verified ARM/role contracts, `ResourceChange`, `DeploymentPlan`, `DeploymentManifest`.
- Produces `plan_deployment(inventory: Mapping[str, object], config_path: Path) -> DeploymentPlan`.
- Produces `apply_deployment(plan: DeploymentPlan, approved_plan_hash: str) -> DeploymentManifest`.
- Produces `plan_cleanup(manifest: DeploymentManifest) -> DeploymentPlan`; applying cleanup requires a fresh approval, never reuses deployment consent.

- [ ] **Step 1: Write failing tests** `test_unowned_name_collision_stops_apply`; `test_plan_change_invalidates_approval`; `test_unknown_cost_or_retention_blocks_bookshelf_creation`; `test_existing_workspace_model_and_node_limit_are_unchanged`; `test_cleanup_contains_only_manifest_owned_ids`; `test_team_storage_scopes_are_distinct`.

```python
# test_plan_change_invalidates_approval: plan.sha256 differs from the accepted hash.
with pytest.raises(ApprovalMismatch):
    apply_deployment(plan, approved_plan_hash="superseded-plan")
assert cloud_write_count == 0
# Define ApprovalMismatch in contracts.py; no resource calls before hash validation.
```
- [ ] **Step 2: Run** `python -m pytest tests/test_provisioning.py -q`; expect missing implementation failures.
- [ ] **Step 3: Implement plan generation.** Reference the existing Workspace/supercomputer/ACR/network without recreating them. Define 3 configurable team projects, common read-only inputs, separate team outputs, a new workshop tool pointing at a verified existing image digest, and one explicit Small Bookshelf. Discover and list every required subnet, identity, managed dependency, indexing pool and model quota before apply.
- [ ] **Step 4: Implement cost evidence collection.** For actual planned SKUs, record pricing source, timestamp, currency, quantities, billing units, deployment-to-cleanup hours and exclusions. Include managed Bookshelf SQL/Search/Container Apps, indexing compute/models, runtime/Storage and existing-workspace incremental usage separately. Do not present missing rates as zero or apply Copilot credits to Azure.
- [ ] **Step 5: Implement approvals and idempotent apply.** Use a canonical plan hash, report the exact requested changes and pause for user approval before any cloud writes. Capture created IDs and prior state. Never fall back to a bigger SKU, weaker network policy or broad role on failure.
- [ ] **Step 6: Implement role planning and cleanup.** Read participant/group mappings only from ignored local inputs. Project-role plus tool/model/KB/storage scopes must be explicit. Preserve original resources and shared identities; cleanup defaults to showing a plan, exports results first and requires explicit confirmation.
- [ ] **Step 7: Verify** fixture-based planning/apply/cleanup tests and Bicep compilation. No actual deployment yet. Commit the deployment tooling.

### Task 6: Bookshelf 질의·에이전트·서버 측 Engine 경로

**Files:** Create `src/postech_lab/{knowledge,agents}.py`, `agents/{literature,planner,runner,critic}.json`, `scenarios/materials-md/prompts/engine-task.json`, `tests/{test_knowledge,test_agents}.py`.

**Interfaces:**
- Consumes deployed resource references from `DeploymentManifest`, `DiscoveryClient`, and analysis result schema.
- Produces `index_knowledge(config: WorkshopConfig, corpus_asset_id: str) -> str` for the instructor and `query_knowledge(config: WorkshopConfig, question: str) -> KnowledgeAnswer` for participants. Both use verified Bookshelf endpoint/operation contracts and report billed operations explicitly.
- Produces `render_agents(config: WorkshopConfig, resources: DeploymentManifest) -> list[dict[str, object]]`.
- Produces `prepare_team_agents(config: WorkshopConfig, resources: DeploymentManifest) -> list[str]`.
- Produces `create_investigation(config: WorkshopConfig, name: str, inputs: Mapping[str, object]) -> str`.
- Produces `start_engine(config: WorkshopConfig, investigation_id: str) -> str`, `engine_status(config: WorkshopConfig, investigation_id: str) -> Mapping[str, object]`.
- Produces `stop_engine(config: WorkshopConfig, investigation_id: str) -> Mapping[str, object]`; return the observed state, not an assumed stop.

- [ ] **Step 1: Write failing tests** requiring deployment-name `gpt-5-4` (not an ARM model ID); Literature KB binding; Runner's approved tool and input bundle; Critic JSON schema with explicit invalid/insufficient-evidence outcomes.
- [ ] **Step 2: Add tests** `test_task_contains_inputs_constraints_and_validation_without_chat_context`; `test_existing_foreign_agent_is_not_replaced`; `test_missing_engine_model_blocks_start`; `test_outputs_are_shared_as_assets`; `test_agent_validation_cannot_override_failed_numeric_checks`; `test_knowledge_response_preserves_source_citations`; `test_knowledge_query_does_not_trigger_indexing`; `test_stop_engine_uses_only_requested_investigation`.

```python
# test_knowledge_response_preserves_source_citations: response comes from a fixture.
answer = query_knowledge(config, "이 자료의 주요 가정과 한계는?")
assert {citation.source_id for citation in answer.citations} == {"md-basics", "nve-limits"}
assert index_request_count == 0
```

- [ ] **Step 3: Run** `python -m pytest tests/test_knowledge.py tests/test_agents.py -q`; expect missing implementation failures.
- [ ] **Step 4: Implement definitions and adapters against Task 1 contracts.** Reuse pinned official `bookshelf-researcher` and `lammps` source definitions, plus applicable official task-design/review guidance; apply explicit workshop overlays rather than recreating domain agents. Use actual discovered Discovery MCP/REST operations for knowledge indexing/query, agents/investigations/tasks/cognition. Do not equate local Copilot tasks with service Tasks. Create team-scoped agents using existing model deployments; preserve tool approval/confirmation controls rather than inheriting a deployer's blanket Disabled settings.
- [ ] **Step 5: Implement a bounded guided Engine example.** It must include one approved compute operation, numerical validation and critique with shared result assets. Starting Engine is explicit and billable, not an automatic side effect of provisioning.
- [ ] **Step 6: Verify** contract tests for agent/task payloads and idempotency; commit the service-agent deliverable.

### Task 7: 학생 CLI·Copilot 스킬·실습 자료

**Files:** Create `src/postech_lab/cli.py`, `.github/copilot-instructions.md`, the four skill directories listed above, `README.md`, five lab READMEs, `scenarios/materials-md/knowledge/{README.md,sources.json,inputs/}`, `tests/test_cli.py`.

**Interfaces:**
- Consumes all earlier public interfaces.
- Produces `main(argv: Sequence[str] | None = None) -> int`, exposed as `python -m postech_lab`.
- Commands: `doctor`, `knowledge query`, `plan`, `run`, `status`, `cancel`, `fetch`, `analyze`, `engine create`, `engine start`, `engine status`, `engine stop`. Every online command takes explicit `--config`; writes and billable knowledge queries require `--execute`.
- Output contract: human-readable Korean status plus optional `--json`; errors to stderr, exit 0 only for the command's stated success condition.

- [ ] **Step 1: Write failing tests** `test_run_without_execute_does_not_submit`; `test_failure_exit_code_preserves_operation_id`; `test_all_paths_accept_spaces_and_unicode`; `test_doctor_is_read_only`; `test_engine_start_is_not_run_during_create`.

```python
# test_run_without_execute_does_not_submit: config and spec paths are valid fixtures.
assert main(["run", "--config", str(config_path), "--spec", str(spec_path)]) == 0
assert submitted_request_count == 0
assert "실행하지 않음" in capsys.readouterr().out
```
- [ ] **Step 2: Run** `python -m pytest tests/test_cli.py -q`; expect missing CLI failures.
- [ ] **Step 3: Implement commands by composing existing functions.** Do not duplicate experiment or API logic in skills. Report queue/running/failed/unknown states honestly. Validate config before all requests.
- [ ] **Step 4: Write four thin workshop skills** mapping connect, experiment, review and Engine tasks to these commands and verified Discovery MCP tools. Reuse the official evidence-comparison dashboard unchanged; reference official task-design and optional paper-building workflows instead of recreating them. Tell Copilot to show intended project, tool, conditions and cost-bearing action before execution. Never use blanket auto-approve permissions.
- [ ] **Step 5: Write the Korean lab and knowledge material.** Explain three execution locations/models, personal GitHub vs Azure sign-in, LJ units/NVE, evidence versus claim, expected outputs and recovery. Produce Bookshelf-compatible `.txt`/HTML originals with source manifest; do not upload Markdown as though the indexer necessarily supports it. Do not bundle third-party full texts without verified rights.
- [ ] **Step 6: Verify** CLI tests and all documented commands in offline mode on Windows/macOS-compatible paths. Commit the student experience.

### Task 8: 승인된 Azure 환경에 실제 사전 배포 및 접근 검증

**Files:** Update ignored `.local/{environment,deployment,readiness}.json`; create `docs/instructor/{setup,runbook}.md`; add sanitized online-test instructions under `tests/online/README.md`.

**Interfaces:**
- Consumes Tasks 1~7 and user-approved `DeploymentPlan`.
- Produces a persistent deployed environment manifest and a readiness report. Report field `ready` is false while any required evidence is absent.

- [ ] **Step 1: Run read-only discovery again** immediately before deployment; compare against the original plan. Resolve current endpoints, image digest, exact quotas/SKUs, existing ownership and effective operator permissions. If changed, regenerate the plan.
- [ ] **Step 2: Present the actual resource/cost/retention list and obtain approval.** Also obtain local participant/group inputs and one guest test account. Do not create real roster entries or invent identities. If approval or necessary account inputs are absent, stop this task as blocked and keep the completed offline deliverables.
- [ ] **Step 3: Apply only the approved plan.** Prepare projects, scoped storage, required indexing resources, one Small Bookshelf, workshop tool and agents. Keep API secrets out of logs. Observe operation completion rather than treating ARM acceptance as readiness.
- [ ] **Step 4: Index the curated corpus once** and query two documented global questions with citations that resolve to actual source content. Grant participant read/query access, not index administration. Do not downgrade to ordinary file search on failure.
- [ ] **Step 5: Prepare and persist the shared initial state on the actual VM**, then run one baseline comparison through the real CLI and one through Engine. Record actual image/LAMMPS version, operation IDs, logs, metrics, assets and durations. Update preset version only with all changed conditions explicitly documented.
- [ ] **Step 6: Verify with a guest identity**: assigned project/inputs/outputs work; other team project and Blob contents are denied; inspect effective permissions for absence of broad infrastructure modification rather than attempting a destructive write; token expiry has an actionable recovery path. Never claim guest validation from an administrator-only run.
- [ ] **Step 7: Leave the environment ready but idle.** Check all started jobs and Engine executions have completed or confirmed stopped. Retain the provisioned approved resources for the workshop; do not alter the original pool minimum as a convenience.
- [ ] **Step 8: Commit** only sanitized templates/runbook updates. Actual manifests, participant mappings and run outputs remain ignored.

### Task 9: 전체 리허설·실습 고정·인계

**Files:** Create `scripts/instructor/rehearse.py`, `tests/test_rehearsal.py`, `.github/workflows/ci.yml`, `docs/instructor/rehearsal.md`; update presets, source manifest and clearly labeled `scenarios/materials-md/expected/` artifacts.

**Interfaces:**
- Consumes actual readiness evidence, student CLI and cohort size.
- Produces `rehearse(config_paths: Sequence[Path], execute: bool) -> dict[str, object]` with participant successes/failures, wall-clock duration, operation IDs and unresolved jobs.

- [ ] **Step 1: Write a failing rehearsal-summary test** proving one failed/missing participant operation or missing Engine calculation prevents an overall ready result; prerecorded reference outputs cannot satisfy a new-run requirement.
- [ ] **Step 2: Implement the rehearsal runner** as explicit opt-in orchestration of the same student commands, not a separate execution path. Default is dry-run. Use coordinated waves for the shared one-node pool and prevent repeated submissions for an existing receipt.
- [ ] **Step 3: Run** `python -m pytest tests -q`, `python -m ruff check src tests scripts tools`, and `python -m mypy src/postech_lab`; expect exit 0. Add Windows/macOS CI for these offline checks only, with no Azure secrets or paid operations in pull requests. Do not claim a platform was tested until that runner or an actual participant device has completed the checks.
- [ ] **Step 4: Run an approved full rehearsal** for the expected cohort. Target 15 individual comparison jobs within the 25-minute compute window and one compute-containing Engine phase per team within Lab 4. Record cold-start and warm-run results separately. If the target fails, adjust and revalidate the educational presets or request capacity approval; do not silently reduce the required student outcomes.
- [ ] **Step 5: Freeze teaching inputs and references.** Publish the actual tested preset versions and evidence identifiers, not idealized expected numbers. Put known scientific limits and relevant failure examples beside successful results.
- [ ] **Step 6: Prepare the handoff**: student start link, personal sign-in checklist, team assignment process, instructor resource/readiness summary, cost-monitoring and interruption procedures, result export and exact-resource cleanup plan. No automatic cleanup tied to the 3-day Copilot expiry.
- [ ] **Step 7: Commit** the reproducible release. Final confirmation must distinguish offline code completion, real deployment readiness, guest verification, and cohort rehearsal. Any incomplete gate remains explicitly incomplete.

## Execution Gates and Dependencies

Tasks 1 -> 2 -> 3 establish the scientific contract. Task 4 consumes those contracts. Task 5 depends on Task 1 and the tool contract from Task 2. Task 6 consumes Tasks 4~5. Task 7 integrates Tasks 1~6. Task 8 requires Tasks 1~7 plus explicit cloud-change/cost approval and participant access inputs. Task 9 requires the deployed readiness evidence from Task 8.

The implementation must not block offline development on cloud-cost approval, but cannot claim the full task complete without the requested deployed Bookshelf, tools, agents and tested participant workflow.

## Plan Self-Review Coverage

| Spec requirement | Owning tasks |
|---|---|
| Approved scenario, equal-time comparison, numerical truth | 2~3 |
| Copilot frontend / direct tool path / service Engine distinction | 4, 6~7 |
| Bookshelf, tool, agents and team projects pre-created | 5~6, 8 |
| Individual identity, linked-resource roles, team data boundaries | 1, 5, 8 |
| Korean beginner labs, public corpus, licensing, Windows/macOS | 7 |
| Failure handling, bounds, no duplicate execution | 1~4, 7 |
| Cost/retention approval, non-destructive ownership and cleanup | 5, 8~9 |
| Real compute, citations, guest checks, cohort rehearsal | 8~9 |

Review Focus items are explicitly tested in their owning tasks. Cloud approval, cohort roster and actual MCP contracts are inputs/gates, not assumptions that tests may replace.
