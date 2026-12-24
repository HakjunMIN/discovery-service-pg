import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Sequence
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from postech_lab.contracts import ExperimentSpec, InitialState, RunPolicy
from postech_lab.experiments import (
    build_initialization_input,
    validate_experiment,
    verify_engine_conditions,
    verify_worker_bundle,
)


def _command(executable: Sequence[str] | None) -> list[str]:
    if executable:
        return list(executable)
    binary = shutil.which("lmp")
    if not binary:
        raise RuntimeError("LAMMPS executable 'lmp' is not available in the selected image")
    return [binary]


def _deadline(timeout_seconds: float) -> float:
    if not math.isfinite(timeout_seconds) or not 0 < timeout_seconds <= 300:
        raise ValueError("execution budget must be positive and at most 300 seconds")
    return time.monotonic() + timeout_seconds


def _run(arguments: list[str], cwd: Path, console: Path, deadline: float) -> int:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return 124
    with console.open("w", encoding="utf-8") as stream:
        with subprocess.Popen(
            arguments,
            cwd=cwd,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=os.name == "posix",
        ) as process:
            try:
                return process.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
                process.wait()
                return 124


def _load_bundle(input_dir: Path) -> dict[str, Any]:
    metadata = json.loads((input_dir / "experiment.json").read_text(encoding="utf-8"))
    try:
        state = metadata["initial_state"]
        if state["path"] != "initial.restart":
            raise ValueError("unsupported restart path")
        initial = InitialState(**{**state, "path": input_dir / "initial.restart"})
        conditions = metadata["conditions"]
        duration = Decimal(conditions[0]["duration"])
        spec = ExperimentSpec(
            initial, tuple(Decimal(item["timestep"]) for item in conditions), duration
        )
        validate_experiment(spec, RunPolicy())
        if metadata["energy_basis"] != "total" or metadata["epsilon"] != 1.0:
            raise ValueError("energy convention must be total with epsilon=1")
        if hashlib.sha256(initial.path.read_bytes()).hexdigest() != initial.sha256:
            raise ValueError("restart hash mismatch")
        for condition, timestep in zip(conditions, spec.timesteps, strict=True):
            name = condition["input"]
            if not isinstance(name, str) or not re.fullmatch(r"condition-[0-2]\.in", name):
                raise ValueError("invalid input path")
            script = (input_dir / name).read_bytes()
            if hashlib.sha256(script).hexdigest() != condition["input_sha256"]:
                raise ValueError("input hash mismatch")
            if Decimal(condition["duration"]) != duration or condition["steps"] != int(
                duration / timestep
            ):
                raise ValueError("conditions must share duration and matching step counts")
    except (KeyError, TypeError, IndexError, InvalidOperation) as error:
        raise ValueError(f"invalid experiment metadata: {type(error).__name__}") from error
    if not isinstance(metadata, dict):
        raise ValueError("experiment metadata must be an object")
    return metadata


def run_experiment(
    input_dir: Path,
    output_dir: Path,
    timeout_seconds: float,
    *,
    executable: Sequence[str] | None = None,
    report: bool = False,
    bundle_sha256: str | None = None,
    initial_state_sha256: str | None = None,
    timesteps: Sequence[str] | None = None,
    duration: str | None = None,
) -> int:
    deadline = _deadline(timeout_seconds)
    if report and not bundle_sha256:
        raise ValueError("report mode requires an approved bundle hash")
    if bundle_sha256 is not None:
        verify_worker_bundle(input_dir, bundle_sha256)
    metadata = _load_bundle(input_dir)
    if initial_state_sha256 is not None and (
        metadata["initial_state"]["sha256"] != initial_state_sha256
    ):
        raise ValueError("task initial state hash does not match the approved bundle")
    if timesteps is not None or duration is not None:
        if timesteps is None or duration is None or initial_state_sha256 is None:
            raise ValueError("task physical conditions and initial state must be supplied together")
        verify_engine_conditions(metadata, initial_state_sha256, timesteps, duration)
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite existing output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(input_dir, output_dir / "inputs")
    command = _command(executable)
    records: list[dict[str, object]] = []
    exit_code = 0
    for index, condition in enumerate(metadata["conditions"]):
        start = time.monotonic()
        exit_code = _run(
            command
            + [
                "-in",
                str((input_dir / condition["input"]).resolve()),
                "-log",
                str((output_dir / f"condition-{index}.log").resolve()),
            ],
            input_dir,
            output_dir / f"condition-{index}.console.log",
            deadline,
        )
        records.append(
            {
                "condition": index,
                "timestep": condition["timestep"],
                "exit_code": exit_code,
                "wall_seconds": time.monotonic() - start,
            }
        )
        if exit_code:
            print(f"LAMMPS condition {index} failed with exit code {exit_code}", file=sys.stderr)
            break
    result = {
        "status": "succeeded"
        if exit_code == 0
        else ("timed_out" if exit_code == 124 else "failed"),
        "conditions": records,
        "initial_state_sha256": metadata["initial_state"]["sha256"],
        "image_digest": metadata["initial_state"]["image_digest"],
        "energy_basis": "total",
        "execution_budget_seconds": timeout_seconds,
    }
    (output_dir / "execution.json").write_text(json.dumps(result, indent=2) + "\n")
    if report:
        from postech_lab.analysis import analyze_output, write_report

        analysis = analyze_output(metadata, output_dir)
        write_report(analysis, output_dir / "report", plots=False)
        if analysis.issues:
            print("Numerical validation failed; see report/validation.json", file=sys.stderr)
            return exit_code or 2
    return exit_code


def prepare_initial_state(
    output_dir: Path,
    seed: int,
    timeout_seconds: float,
    *,
    executable: Sequence[str] | None = None,
    image_digest: str | None = None,
) -> InitialState:
    deadline = _deadline(timeout_seconds)
    digest = image_digest
    if digest is None:
        digest = os.environ.get(
            "DISCOVERY_IMAGE_DIGEST", os.environ.get("POSTECH_IMAGE_DIGEST", "")
        )
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("verified --image-digest or DISCOVERY_IMAGE_DIGEST is required")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite an initial state: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    command = _command(executable)
    help_log = output_dir / "lammps-help.log"
    code = _run(command + ["-h"], output_dir, help_log, deadline)
    if code:
        raise RuntimeError(f"LAMMPS capability check failed with exit code {code}")
    help_text = help_log.read_text(encoding="utf-8")
    if "lj/smooth/linear" not in help_text.split():
        raise RuntimeError("LAMMPS image does not support lj/smooth/linear (EXTRA-PAIR)")
    version = next(
        (
            line.strip()
            for line in help_text.splitlines()
            if line.strip().startswith(
                ("Large-scale Atomic/Molecular Massively Parallel Simulator - ", "LAMMPS (")
            )
        ),
        "",
    )
    if not version:
        raise RuntimeError("LAMMPS version was not reported")
    path = build_initialization_input(output_dir, seed)
    code = _run(
        command + ["-in", path.name, "-log", "initialize.log"],
        output_dir,
        output_dir / "initialize.console.log",
        deadline,
    )
    if code:
        raise RuntimeError(f"initial-state preparation failed with exit code {code}")
    restart = output_dir / "initial.restart"
    if not restart.is_file() or restart.stat().st_size == 0:
        raise RuntimeError("LAMMPS did not produce the initial restart")
    state = InitialState(
        restart,
        hashlib.sha256(restart.read_bytes()).hexdigest(),
        seed,
        256,
        "lj",
        "lj/smooth/linear",
        3.0,
        version,
        digest,
    )
    (output_dir / "initial-state.json").write_text(
        json.dumps({**asdict(state), "path": "initial.restart"}, indent=2) + "\n"
    )
    return state


def main() -> int:
    parser = argparse.ArgumentParser(description="Bounded LAMMPS worker for Discovery")
    parser.add_argument("mode", choices=["prepare", "run"])
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--image-digest")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--bundle-sha256")
    parser.add_argument("--initial-state-sha256")
    parser.add_argument("--timesteps", nargs="+")
    parser.add_argument("--duration")
    args = parser.parse_args()
    try:
        if args.mode == "prepare":
            state = prepare_initial_state(
                args.output, args.seed, args.timeout, image_digest=args.image_digest
            )
            print(f"Initial restart produced: sha256={state.sha256}; review equilibration logs")
            return 0
        if args.input is None:
            raise ValueError("--input is required in run mode")
        return run_experiment(
            args.input,
            args.output,
            args.timeout,
            report=args.report,
            bundle_sha256=args.bundle_sha256,
            initial_state_sha256=args.initial_state_sha256,
            timesteps=args.timesteps,
            duration=args.duration,
        )
    except (OSError, ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
