import importlib.util
import inspect
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from postech_lab import experiments
from postech_lab.contracts import ExperimentSpec


@pytest.fixture
def driver() -> ModuleType:
    path = Path(__file__).parents[1] / "tools" / "md" / "driver.py"
    module_spec = importlib.util.spec_from_file_location("md_worker", path)
    assert module_spec is not None and module_spec.loader is not None
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def stub_executable(tmp_path: Path, source: str) -> list[str]:
    path = tmp_path / "fake_lammps.py"
    path.write_text(source)
    return [sys.executable, str(path)]


def test_nonzero_command_preserves_logs_and_stops_remaining_conditions(
    spec: ExperimentSpec, tmp_path: Path, driver: ModuleType
) -> None:
    bundle = tmp_path / "bundle"
    output = tmp_path / "output"
    experiments.build_inputs(spec, bundle)
    executable = stub_executable(
        tmp_path, "print('partial output',flush=True)\nraise SystemExit(17)"
    )
    assert driver.run_experiment(bundle, output, 300, executable=executable) == 17
    assert "partial output" in (output / "condition-0.console.log").read_text()
    assert not (output / "condition-1.console.log").exists()
    assert json.loads((output / "execution.json").read_text())["status"] == "failed"


def test_timeout_preserves_partial_output(
    spec: ExperimentSpec, tmp_path: Path, driver: ModuleType
) -> None:
    bundle = tmp_path / "bundle"
    output = tmp_path / "output"
    experiments.build_inputs(spec, bundle)
    executable = stub_executable(
        tmp_path, "import time\nprint('started',flush=True)\ntime.sleep(10)"
    )
    assert driver.run_experiment(bundle, output, 0.5, executable=executable) == 124
    assert "started" in (output / "condition-0.console.log").read_text()
    assert json.loads((output / "execution.json").read_text())["status"] == "timed_out"


def test_changed_input_does_not_run(
    spec: ExperimentSpec, tmp_path: Path, driver: ModuleType
) -> None:
    bundle = tmp_path / "bundle"
    experiments.build_inputs(spec, bundle)
    (bundle / "condition-0.in").write_text("run 999999999")
    with pytest.raises(ValueError, match="hash"):
        driver.run_experiment(bundle, tmp_path / "output", 300, executable=["must-not-run"])


def test_execution_budget_is_shared_between_conditions(
    spec: ExperimentSpec, tmp_path: Path, driver: ModuleType
) -> None:
    bundle = tmp_path / "bundle"
    output = tmp_path / "output"
    experiments.build_inputs(spec, bundle)
    executable = stub_executable(tmp_path, "import time\ntime.sleep(0.4)")
    assert driver.run_experiment(bundle, output, 0.65, executable=executable) == 124
    records = json.loads((output / "execution.json").read_text())["conditions"]
    assert records[0]["exit_code"] == 0
    assert records[1]["exit_code"] == 124


@pytest.mark.parametrize(
    ("help_text", "expected_version"),
    [
        ("LAMMPS (offline test only)\nlj/smooth/linear", "LAMMPS (offline test only)"),
        (
            "Large-scale Atomic/Molecular Massively Parallel Simulator - 22 Jul 2025 - Update 6\n"
            "List of command-line options supported by this LAMMPS executable:\n"
            "lj/smooth/linear",
            "Large-scale Atomic/Molecular Massively Parallel Simulator - 22 Jul 2025 - Update 6",
        ),
    ],
)
def test_prepare_initial_state_records_actual_hash_and_version(
    tmp_path: Path, driver: ModuleType, help_text: str, expected_version: str, monkeypatch
) -> None:
    executable = stub_executable(
        tmp_path,
        f"""
import sys
from pathlib import Path
if '-h' in sys.argv:
    print({help_text!r})
else:
    Path('initial.restart').write_bytes(b'offline-state')
""",
    )
    monkeypatch.setenv("DISCOVERY_IMAGE_DIGEST", "sha256:" + "a" * 64)
    monkeypatch.setenv("POSTECH_IMAGE_DIGEST", "sha256:" + "b" * 64)
    state = driver.prepare_initial_state(
        tmp_path / "output",
        20261210,
        300,
        executable=executable,
    )
    import hashlib

    assert state.sha256 == hashlib.sha256(b"offline-state").hexdigest()
    assert state.image_digest == "sha256:" + "a" * 64
    assert state.lammps_version == expected_version
    assert state.atoms == 256


def test_help_usage_text_is_not_accepted_as_a_lammps_version(
    tmp_path: Path, driver: ModuleType
) -> None:
    executable = stub_executable(
        tmp_path,
        """
import sys
from pathlib import Path
if '-h' in sys.argv:
    print('List of command-line options supported by this LAMMPS executable:')
    print('lj/smooth/linear')
else:
    Path('initial.restart').write_bytes(b'offline-state')
""",
    )
    with pytest.raises(RuntimeError, match="version"):
        driver.prepare_initial_state(
            tmp_path / "output",
            20261210,
            300,
            executable=executable,
            image_digest="sha256:" + "a" * 64,
        )
    assert not (tmp_path / "output" / "initial.restart").exists()


def test_missing_pair_style_blocks_initialization(tmp_path: Path, driver: ModuleType) -> None:
    executable = stub_executable(tmp_path, "print('LAMMPS offline\\nlj/cut')")
    with pytest.raises(RuntimeError, match="lj/smooth/linear"):
        driver.prepare_initial_state(
            tmp_path / "output",
            20261210,
            300,
            executable=executable,
            image_digest="sha256:" + "a" * 64,
        )
    assert not (tmp_path / "output" / "initial.restart").exists()


@pytest.mark.parametrize("corrupt", [False, True])
def test_standalone_engine_worker_produces_deterministic_report(
    spec: ExperimentSpec, tmp_path: Path, corrupt: bool
) -> None:
    build = getattr(experiments, "build_worker_bundle", None)
    assert callable(build), "Engine needs a complete, hash-bound worker bundle"
    bundle = tmp_path / "bundle"
    digest = build(spec, bundle)
    binary = tmp_path / "lmp"
    binary.write_text(
        f"#!{sys.executable}\n"
        """
import json
import sys
from pathlib import Path
meta = json.loads(Path("experiment.json").read_text())
name = Path(sys.argv[sys.argv.index("-in") + 1]).name
index = int(name.split("-")[1].split(".")[0])
steps = meta["conditions"][index]["steps"]
end_energy = -1000 + (index + 1) * 0.256
log = (
    "POSTECH_ENERGY_BASIS total\\nPOSTECH_UNITS lj\\n"
    f"POSTECH_INITIAL_STATE_SHA256 {meta['initial_state']['sha256']}\\n"
    "Step Time Atoms Temp PotEng KinEng TotEng\\n"
    "0 0 256 1 -1384 384 -1000\\n"
    f"{steps} 2 256 1 {end_energy - 384} 384 {end_energy}\\n"
)
"""
        + ("" if corrupt else 'log += "Loop time of 0.02 on 1 procs\\n"\n')
        + 'Path(sys.argv[sys.argv.index("-log") + 1]).write_text(log)\n'
    )
    binary.chmod(0o700)
    output = tmp_path / "output"
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(bundle / "driver.py"),
            "run",
            "--input",
            str(bundle),
            "--output",
            str(output),
            "--report",
            "--bundle-sha256",
            digest,
            "--initial-state-sha256",
            spec.initial_state.sha256,
            "--duration",
            "2",
            "--timesteps",
            "0.0025",
            "0.005",
        ],
        env={
            **os.environ,
            "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"],
            "PYTHONPATH": "",
        },
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == (2 if corrupt else 0), result.stderr
    validation = json.loads((output / "report/validation.json").read_text())
    assert validation["numeric_valid"] is (not corrupt)
    assert validation["scientific_verdict"] == ("insufficient_evidence" if corrupt else "supported")
    assert (output / "condition-0.log").is_file()
    assert (output / "report/metrics.csv").is_file()


def test_engine_bundle_change_is_rejected_before_compute(
    spec: ExperimentSpec, tmp_path: Path, driver: ModuleType
) -> None:
    build = getattr(experiments, "build_worker_bundle", None)
    assert callable(build), "Engine bundle provenance verification is missing"
    bundle = tmp_path / "bundle"
    digest = build(spec, bundle)
    (bundle / "postech_lab/analysis.py").write_text("raise RuntimeError('tampered')")
    with pytest.raises(ValueError, match="hash"):
        driver.run_experiment(
            bundle,
            tmp_path / "output",
            300,
            executable=["must-not-run"],
            report=True,
            bundle_sha256=digest,
        )
    assert not (tmp_path / "output").exists()


def test_engine_task_restart_hash_must_match_the_actual_bundle(
    spec: ExperimentSpec, tmp_path: Path, driver: ModuleType
) -> None:
    assert "initial_state_sha256" in inspect.signature(driver.run_experiment).parameters
    bundle = tmp_path / "bundle"
    digest = experiments.build_worker_bundle(spec, bundle)
    with pytest.raises(ValueError, match="initial state"):
        driver.run_experiment(
            bundle,
            tmp_path / "output",
            300,
            executable=["must-not-run"],
            report=True,
            bundle_sha256=digest,
            initial_state_sha256="b" * 64,
        )
    assert not (tmp_path / "output").exists()


@pytest.mark.parametrize(
    ("timesteps", "duration"),
    [(["0.0025", "0.01"], "2"), (["0.0025", "0.005"], "1")],
)
def test_engine_task_physical_conditions_are_checked_before_compute(
    spec, tmp_path, driver, timesteps, duration
):
    bundle = tmp_path / "bundle"
    digest = experiments.build_worker_bundle(spec, bundle)
    with pytest.raises(ValueError, match="physical conditions"):
        driver.run_experiment(
            bundle,
            tmp_path / "output",
            300,
            executable=["must-not-run"],
            bundle_sha256=digest,
            initial_state_sha256=spec.initial_state.sha256,
            timesteps=timesteps,
            duration=duration,
        )
    assert not (tmp_path / "output").exists()
