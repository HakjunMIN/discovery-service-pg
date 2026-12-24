import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from postech_lab import experiments
from postech_lab.contracts import ExperimentSpec, RunPolicy


def test_equal_duration_changes_step_count(spec: ExperimentSpec, tmp_path: Path) -> None:
    expected = experiments.build_inputs(spec, tmp_path / "bundle")
    assert [item.steps for item in expected] == [800, 400]
    assert {item.duration for item in expected} == {Decimal("2.0")}


def test_non_integral_duration_is_rejected(spec: ExperimentSpec) -> None:
    with pytest.raises(ValueError, match="integer"):
        experiments.validate_experiment(replace(spec, duration=Decimal("2.0001")), RunPolicy())


@pytest.mark.parametrize(
    "timesteps",
    [
        (Decimal("0"),),
        (Decimal("-1"),),
        (Decimal("NaN"),),
        (Decimal("Infinity"),),
        (Decimal(".005"), Decimal(".005")),
    ],
)
def test_invalid_or_duplicate_timesteps_rejected(
    spec: ExperimentSpec, timesteps: tuple[Decimal, ...]
) -> None:
    with pytest.raises(ValueError):
        experiments.validate_experiment(replace(spec, timesteps=timesteps), RunPolicy())


def test_all_conditions_use_same_restart_hash(spec: ExperimentSpec, tmp_path: Path) -> None:
    target = tmp_path / "bundle"
    expected = experiments.build_inputs(spec, target)
    assert {item.initial_state_hash for item in expected} == {spec.initial_state.sha256}
    assert (target / "initial.restart").read_bytes() == spec.initial_state.path.read_bytes()
    metadata = json.loads((target / "experiment.json").read_text())
    assert [item["steps"] for item in metadata["conditions"]] == [800, 400]


@pytest.mark.parametrize("violation", ["atoms", "conditions", "steps"])
def test_resource_and_condition_caps(spec: ExperimentSpec, violation: str) -> None:
    if violation == "atoms":
        spec = replace(spec, initial_state=replace(spec.initial_state, atoms=257))
    elif violation == "conditions":
        spec = replace(spec, timesteps=tuple(map(Decimal, [".001", ".002", ".004", ".005"])))
    else:
        spec = replace(spec, duration=Decimal("100"))
    with pytest.raises(ValueError):
        experiments.validate_experiment(spec, RunPolicy())


def test_nve_input_has_explicit_total_energy_output(spec: ExperimentSpec, tmp_path: Path) -> None:
    target = tmp_path / "bundle"
    experiments.build_inputs(spec, target)
    commands = (target / "condition-0.in").read_text().splitlines()
    assert "thermo_modify norm no format float %.16g" in commands
    assert "fix production all nve" in commands
    assert "reset_timestep 0 time 0.0" in commands
    assert not any("POSTECH" in line for line in commands)
    assert f'print "DISCOVERY_INITIAL_STATE_SHA256 {spec.initial_state.sha256}"' in commands
    assert not any(" nvt" in line or "langevin" in line or "heat" in line for line in commands)


def test_changed_restart_is_rejected_before_writing(spec: ExperimentSpec, tmp_path: Path) -> None:
    spec.initial_state.path.write_bytes(b"changed")
    target = tmp_path / "bundle"
    with pytest.raises(ValueError, match="hash"):
        experiments.build_inputs(spec, target)
    assert not target.exists()


def test_initialization_separates_thermostat_and_saved_state(tmp_path: Path) -> None:
    path = experiments.build_initialization_input(tmp_path)
    commands = path.read_text().splitlines()
    assert "region box block 0 4 0 4 0 4" in commands
    assert "pair_style lj/smooth/linear 3.0" in commands
    assert commands.index("unfix equilibration") < commands.index("write_restart initial.restart")
