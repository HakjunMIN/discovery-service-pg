import importlib.util
import json
from pathlib import Path

import pytest

from postech_lab import geometry

ROOT = Path(__file__).resolve().parents[1]
SPEC = {
    "format_version": 1,
    "seed": 7,
    "time_budget_seconds": 30,
    "claims": {"dt_ratio_max": 1.2, "greedy_ratio_max": 2.0},
    "families": [{"name": "pushed", "sizes": [8, 24], "trials": 1, "radius": 10**9, "push": 1e-4}],
}


def _runner():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(
        "run_geometry", ROOT / "tools" / "geometry" / "run_geometry.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_custom_run_writes_verifiable_outputs(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    runner = _runner()
    assert runner.main(["custom", str(tmp_path), json.dumps(SPEC)]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["verdicts"]["C1"] == "refuted" and printed["worst_n"] == 24

    results = json.loads((tmp_path / "results.json").read_text())
    assert geometry.verify_results(SPEC, results) == []
    case = json.loads((tmp_path / "worst_case.json").read_text())
    fresh = geometry.evaluate([tuple(p) for p in case["points"]])
    assert case["dt_ratio"] == fresh["dt_ratio"] > 1.2 and case["dt_is_fan"]

    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["self_check_issues"] == []
    assert manifest["spec_sha256"] == geometry.spec_digest(SPEC)
    for name, digest in manifest["files"].items():
        assert runner._sha256(tmp_path / name) == digest


@pytest.mark.parametrize(
    "args",
    [
        ["bogus", "OUT"],
        ["custom", "OUT"],
        ["random", "OUT", "{}"],
        ["custom", "OUT", json.dumps({**SPEC, "time_budget_seconds": 201})],
        ["custom", "OUT", json.dumps({**SPEC, "families": [{"name": "pushed", "sizes": [81]}]})],
    ],
)
def test_rejects_invalid_requests(tmp_path: Path, args: list[str]) -> None:
    runner = _runner()
    args = [str(tmp_path / "out") if item == "OUT" else item for item in args]
    assert runner.main(args) == 2
    assert not (tmp_path / "out").exists()


def test_presets_resolve_and_validate() -> None:
    runner = _runner()
    assert runner.load_spec("extreme", None)["families"][0]["name"] == "pushed"
    assert runner.load_spec("random", None)["time_budget_seconds"] <= 200
