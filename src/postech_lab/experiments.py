import hashlib
import json
import re
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from .contracts import ExperimentSpec, InitialState, RunExpectation, RunPolicy


def load_spec(path: Path, initial_state_path: Path | None = None) -> ExperimentSpec:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("실험 계획은 JSON object여야 합니다.")
    if initial_state_path is not None:
        state = json.loads(initial_state_path.read_text(encoding="utf-8"))
        directory = initial_state_path.parent
    elif isinstance(data.get("initial_state"), dict):
        state = data["initial_state"]
        directory = path.parent
    else:
        raise ValueError(
            "실제 VM에서 준비한 --initial-state JSON 또는 initial_state 정보가 필요합니다."
        )
    if not isinstance(state, dict) or not isinstance(state.get("path"), str):
        raise ValueError("초기 상태 JSON에 restart path가 필요합니다.")
    restart = (directory / state["path"]).resolve()
    if not restart.is_relative_to(directory.resolve()):
        raise ValueError("restart는 초기 상태 JSON과 같은 디렉터리 내부에 있어야 합니다.")
    initial = InitialState(**{**state, "path": restart})
    try:
        spec = ExperimentSpec(
            initial,
            tuple(Decimal(str(item)) for item in data["timesteps"]),
            Decimal(str(data["duration"])),
        )
    except InvalidOperation as error:
        raise ValueError("timestep과 duration은 유효한 수여야 합니다.") from error
    validate_experiment(spec, RunPolicy())
    if hashlib.sha256(restart.read_bytes()).hexdigest() != initial.sha256:
        raise ValueError("공통 restart hash가 초기 상태 기록과 다릅니다.")
    return spec


def _bundle_hashes(directory: Path) -> dict[str, str]:
    result = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("bundle hash verification rejects symlinks")
        if path.is_file() and path != directory / "bundle-manifest.json":
            result[path.relative_to(directory).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    return result


def build_worker_bundle(spec: ExperimentSpec, destination: Path) -> str:
    build_inputs(spec, destination)
    package = destination / "postech_lab"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    for name in ("contracts.py", "experiments.py", "analysis.py"):
        shutil.copyfile(Path(__file__).with_name(name), package / name)
    shutil.copyfile(
        Path(__file__).resolve().parents[2] / "tools/md/driver.py", destination / "driver.py"
    )
    hashes = _bundle_hashes(destination)
    digest = hashlib.sha256(
        json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    (destination / "bundle-manifest.json").write_text(
        json.dumps({"files": hashes, "sha256": digest}, indent=2) + "\n", encoding="utf-8"
    )
    return digest


def verify_worker_bundle(directory: Path, expected_hash: str) -> None:
    if not re.fullmatch(r"[a-f0-9]{64}", expected_hash):
        raise ValueError("approved bundle SHA-256 hash required")
    manifest = json.loads((directory / "bundle-manifest.json").read_text(encoding="utf-8"))
    hashes = _bundle_hashes(directory)
    digest = hashlib.sha256(
        json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if digest != expected_hash or manifest != {"files": hashes, "sha256": digest}:
        raise ValueError("bundle hash mismatch; refusing to execute changed code or data")


def verify_engine_conditions(
    metadata: Mapping[str, Any],
    initial_state_sha256: str,
    timesteps: Sequence[str],
    duration: str,
) -> None:
    if metadata["initial_state"]["sha256"] != initial_state_sha256:
        raise ValueError("task initial state hash does not match the approved bundle")
    try:
        if [Decimal(item["timestep"]) for item in metadata["conditions"]] != [
            Decimal(item) for item in timesteps
        ] or any(Decimal(item["duration"]) != Decimal(duration) for item in metadata["conditions"]):
            raise ValueError("task physical conditions do not match the approved bundle")
    except InvalidOperation as error:
        raise ValueError("invalid task physical conditions") from error


def validate_experiment(spec: ExperimentSpec, policy: RunPolicy) -> None:
    if not spec.duration.is_finite() or spec.duration <= 0:
        raise ValueError("duration must be finite and positive")
    if not 1 <= len(spec.timesteps) <= policy.max_conditions:
        raise ValueError("condition count exceeds policy")
    for timestep in spec.timesteps:
        if not timestep.is_finite() or timestep <= 0:
            raise ValueError("timestep must be finite and positive")
        steps = spec.duration / timestep
        if steps != steps.to_integral_value():
            raise ValueError("duration / timestep must be an integer")
        if not 1 <= steps <= policy.max_steps_per_condition:
            raise ValueError("step count exceeds policy")
    if len(set(spec.timesteps)) != len(spec.timesteps):
        raise ValueError("duplicate timesteps")
    state = spec.initial_state
    if not 1 <= state.atoms <= policy.max_atoms:
        raise ValueError("atom count exceeds policy")
    if state.units != "lj" or state.potential != "lj/smooth/linear" or state.cutoff != 3.0:
        raise ValueError("initial state must use the approved LJ force-shifted potential")
    if not re.fullmatch(r"[a-f0-9]{64}", state.sha256):
        raise ValueError("invalid initial-state hash")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", state.image_digest):
        raise ValueError("a pinned image digest is required")


def build_inputs(spec: ExperimentSpec, destination: Path) -> list[RunExpectation]:
    validate_experiment(spec, RunPolicy())
    restart = spec.initial_state.path.read_bytes()
    if hashlib.sha256(restart).hexdigest() != spec.initial_state.sha256:
        raise ValueError("initial-state hash does not match the restart")
    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError(f"Refusing to overwrite an existing bundle: {destination}")
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "initial.restart").write_bytes(restart)
    expectations = []
    conditions = []
    for index, timestep in enumerate(spec.timesteps):
        steps = int(spec.duration / timestep)
        name = f"condition-{index}.in"
        script = "\n".join(
            [
                "units lj",
                "atom_style atomic",
                "read_restart initial.restart",
                "reset_timestep 0 time 0.0",
                f"timestep {timestep}",
                "fix production all nve",
                "thermo 1",
                "thermo_style custom step time atoms temp pe ke etotal",
                "thermo_modify norm no format float %.16g",
                'print "DISCOVERY_ENERGY_BASIS total"',
                'print "DISCOVERY_UNITS lj"',
                f'print "DISCOVERY_INITIAL_STATE_SHA256 {spec.initial_state.sha256}"',
                f"run {steps}",
                "",
            ]
        )
        (destination / name).write_text(script, encoding="utf-8")
        expected = RunExpectation(
            steps,
            spec.duration,
            spec.initial_state.atoms,
            1.0,
            spec.initial_state.sha256,
            timestep,
        )
        expectations.append(expected)
        conditions.append(
            {
                "input": name,
                "input_sha256": hashlib.sha256(script.encode()).hexdigest(),
                "steps": steps,
                "timestep": str(timestep),
                "duration": str(spec.duration),
            }
        )
    metadata = {
        "format_version": 1,
        "preset_status": "candidate-until-live-rehearsal",
        "initial_state": {**asdict(spec.initial_state), "path": "initial.restart"},
        "energy_basis": "total",
        "epsilon": 1.0,
        "conditions": conditions,
    }
    (destination / "experiment.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    return expectations


def build_initialization_input(destination: Path, seed: int = 20261210) -> Path:
    if not 1 <= seed < 900000000:
        raise ValueError("LAMMPS seed must be in [1, 900000000)")
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / "initialize.in"
    script = "\n".join(
        [
            "units lj",
            "atom_style atomic",
            "boundary p p p",
            "lattice fcc 0.8442",
            "region box block 0 4 0 4 0 4",
            "create_box 1 box",
            "create_atoms 1 box",
            "mass 1 1.0",
            "pair_style lj/smooth/linear 3.0",
            "pair_coeff * * 1.0 1.0",
            f"velocity all create 1.0 {seed} mom yes rot no dist gaussian",
            "timestep 0.0025",
            "fix equilibration all nvt temp 1.0 1.0 0.25",
            "thermo 10",
            "thermo_style custom step time atoms temp pe ke etotal",
            "thermo_modify norm no format float %.16g",
            "run 2000",
            "unfix equilibration",
            "write_restart initial.restart",
            "",
        ]
    )
    with path.open("x", encoding="utf-8") as stream:
        stream.write(script)
    return path
