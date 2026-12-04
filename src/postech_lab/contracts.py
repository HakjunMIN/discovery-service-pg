import hashlib
import json
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, TypedDict


@dataclass(frozen=True)
class WorkshopConfig:
    tenant_id: str
    subscription_id: str
    workspace_id: str
    workspace_endpoint: str
    project: str
    tool_id: str = ""
    nodepool_id: str = ""
    input_asset_id: str = ""
    output_container_id: str = ""
    output_asset_id: str = ""
    blob_container: str = ""
    image_uri: str = ""
    bookshelf_name: str = ""
    knowledge_base_name: str = ""
    bookshelf_endpoint: str = ""
    corpus_asset_id: str = ""
    indexing_nodepool_id: str = ""
    bookshelf_identity_id: str = ""
    chat_model: str = ""
    api_version: str = "2026-06-01"
    allow_writes: bool = False

    @property
    def resource_group(self) -> str:
        return self.workspace_id.split("/")[4]

    @property
    def workspace_name(self) -> str:
        return self.workspace_id.split("/")[-1]

    def scope_arguments(self) -> dict[str, str]:
        return {
            "subscriptionId": self.subscription_id,
            "resourceGroupName": self.resource_group,
            "workspaceName": self.workspace_name,
            "projectName": self.project,
        }


@dataclass(frozen=True)
class RunPolicy:
    cpu: int = 2
    ram_gib: int = 4
    gpu: int = 0
    execution_timeout_seconds: int = 300
    queue_timeout_seconds: int = 900
    max_conditions: int = 3
    max_atoms: int = 256
    max_steps_per_condition: int = 10000


@dataclass(frozen=True)
class InitialState:
    path: Path
    sha256: str
    seed: int
    atoms: int
    units: str
    potential: str
    cutoff: float
    lammps_version: str
    image_digest: str


@dataclass(frozen=True)
class ExperimentSpec:
    initial_state: InitialState
    timesteps: tuple[Decimal, ...]
    duration: Decimal


class EngineInputs(TypedDict):
    input_bundle_uri: str
    initial_state_sha256: str
    bundle_sha256: str
    timesteps: list[str]
    duration: str


@dataclass(frozen=True)
class RunExpectation:
    steps: int
    duration: Decimal
    atoms: int
    epsilon: float
    initial_state_hash: str
    timestep: Decimal
    energy_basis: str = "total"


@dataclass(frozen=True)
class ThermoSample:
    step: int
    time: float
    temperature: float
    total_energy: float


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    evidence_path: str = ""


class DataValidationError(ValueError):
    def __init__(self, issues: list[ValidationIssue]) -> None:
        self.issues = issues
        super().__init__("; ".join(f"{issue.code}: {issue.message}" for issue in issues))


@dataclass(frozen=True)
class ResultSeries:
    label: str
    time: tuple[float, ...]
    normalized_energy: tuple[float, ...]
    temperature: tuple[float, ...]


@dataclass
class AnalysisResult:
    metrics: dict[str, float]
    issues: list[ValidationIssue]
    scientific_verdict: str
    series: list[ResultSeries] = field(default_factory=list)
    expectations: tuple[RunExpectation, ...] = ()
    evidence_paths: tuple[str, ...] = ()


@dataclass(frozen=True)
class KnowledgeCitation:
    source_id: str
    index: int
    start_offset: int | None
    end_offset: int | None
    passage_index: int
    type: str


@dataclass(frozen=True)
class KnowledgeAnswer:
    passages: tuple[str, ...]
    citations: tuple[KnowledgeCitation, ...]
    operation_url: str
    billed_operation: str = "Search"


@dataclass(frozen=True)
class RunReceipt:
    operation_id: str
    request_id: str
    request_digest: str
    workspace_id: str
    project: str
    output_uri: str
    submitted_at: str


@dataclass(frozen=True)
class RunStatus:
    operation_id: str
    state: str
    details: dict[str, Any]

    @property
    def terminal(self) -> bool:
        return self.state in {"Succeeded", "Failed", "Canceled"}


class SubmissionUncertain(RuntimeError):
    def __init__(self, request_id: str, request_digest: str) -> None:
        self.request_id = request_id
        self.request_digest = request_digest
        super().__init__(
            f"제출 결과를 확인할 수 없습니다. request_id={request_id}. "
            "자동 재제출하지 않았습니다. 진행자와 기존 operation을 확인·대조하세요."
        )


class CancellationUnconfirmed(RuntimeError):
    def __init__(self, operation_id: str) -> None:
        self.operation_id = operation_id
        super().__init__(
            f"중지를 확인하지 못했습니다. operation_id={operation_id}. "
            "계산이 계속될 수 있습니다. 진행자에게 알리고 Discovery 작업 상태를 확인하세요."
        )


class ApprovalMismatch(ValueError):
    pass


@dataclass(frozen=True)
class ResourceChange:
    action: str
    resource_id: str
    api_version: str
    body: dict[str, Any]


@dataclass(frozen=True)
class DeploymentPlan:
    purpose: str
    tenant_id: str
    workshop_id: str
    manifest_path: str
    changes: tuple[ResourceChange, ...]
    costs: tuple[dict[str, Any], ...]
    checks: dict[str, Any]
    starts_at: str
    cleanup_at: str
    budget_usd: str
    estimated_usd: str | None
    blockers: tuple[str, ...]
    export_receipt: dict[str, Any] = field(default_factory=dict)

    @property
    def sha256(self) -> str:
        body = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(body.encode()).hexdigest()


@dataclass
class ManagedResource:
    resource_id: str
    state: str
    owned: bool
    prior_state: dict[str, Any] | None = None
    accepted_async: bool = False
    result_state: dict[str, Any] | None = None


@dataclass
class DeploymentManifest:
    plan: DeploymentPlan
    entries: list[ManagedResource] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return len(self.entries) == len(self.plan.changes) and all(
            entry.state in {"created", "reused", "deleted"} for entry in self.entries
        )
