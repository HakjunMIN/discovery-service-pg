import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from postech_lab import geometry as g

SQUARE = ((0, 0), (10, 0), (10, 10), (0, 10))
# Delaunay picks diagonal 1-3 (empty-circle) while the shorter diagonal is 0-2.
KITE = ((0, 0), (10, -1), (20, 0), (10, 30))


def test_exact_predicates_are_integer_and_signed() -> None:
    assert g.orient((0, 0), (1, 0), (0, 1)) == 1
    assert g.orient((0, 0), (0, 1), (1, 0)) == -1
    assert g.incircle((0, 0), (2, 0), (0, 2), (1, 1)) > 0
    assert g.incircle((0, 0), (2, 0), (0, 2), (2, 2)) == 0
    assert g.incircle((0, 0), (2, 0), (0, 2), (3, 3)) < 0


def test_rejects_non_convex_or_clockwise_polygons() -> None:
    with pytest.raises(ValueError):
        g.check_convex(((0, 0), (0, 10), (10, 10), (10, 0)))
    with pytest.raises(ValueError):
        g.check_convex(((0, 0), (10, 0), (5, 1), (10, 10), (0, 10)))
    with pytest.raises(ValueError):
        g.check_convex(((0, 0), (5, 0), (10, 0), (10, 10)))
    star = ((0, 100), (59, -81), (-95, 31), (95, 31), (-59, -81))
    with pytest.raises(ValueError):
        g.check_convex(star)


def test_square_is_degenerate_for_delaunay_but_not_for_mwt() -> None:
    with pytest.raises(g.DegenerateInput):
        g.delaunay(SQUARE)
    result = g.evaluate(SQUARE)
    assert result["degenerate"] is True
    assert math.isclose(g.mwt(SQUARE).weight, 40 + math.sqrt(200))


def test_quadrilateral_where_delaunay_is_not_minimum_weight() -> None:
    dt = g.delaunay(KITE)
    best = g.mwt(KITE)
    assert dt.diagonals == ((1, 3),)
    assert best.diagonals == ((0, 2),)
    result = g.evaluate(KITE)
    assert result["dt_is_mwt"] is False
    assert result["dt_ratio"] > 1


def test_greedy_uses_exact_squared_length_order() -> None:
    assert g.greedy(KITE).diagonals == ((0, 2),)
    hexagon = g.hull([(0, 0), (40, -3), (80, 0), (90, 30), (40, 60), (-10, 30)])
    tri = g.greedy(hexagon)
    assert len(tri.diagonals) == len(hexagon) - 3
    assert len(tri.triangles) == len(hexagon) - 2


def test_pushed_family_makes_delaunay_a_heavy_fan() -> None:
    rng = g.instance_rng(7, "pushed", 32, 0)
    polygon = g.generate("pushed", rng, 32, {"radius": 10**9, "push": 1e-4})
    dt = g.delaunay(polygon)
    assert any(all(v in triangle for triangle in dt.triangles) for v in range(32))
    assert g.evaluate(polygon)["dt_ratio"] > 1.7


def test_search_is_deterministic_and_independently_verifiable() -> None:
    spec = {
        "format_version": 1,
        "seed": 11,
        "time_budget_seconds": 60,
        "claims": {"dt_ratio_max": 1.5, "greedy_ratio_max": 1.5},
        "families": [
            {"name": "uniform", "sizes": [4, 6], "trials": 40, "box": 1000},
            {"name": "pushed", "sizes": [24], "trials": 1, "radius": 10**9, "push": 1e-4},
            {"name": "climb", "sizes": [8], "trials": 1, "iterations": 30, "radius": 10**6},
        ],
    }
    first = g.search(spec)
    second = g.search(spec)
    assert first["cells"] == second["cells"]
    verdicts = first["claims"]
    assert verdicts["C0"]["verdict"] == "refuted"
    assert verdicts["C1"]["verdict"] == "refuted"
    assert verdicts["C2"]["verdict"] == "no_counterexample_found"
    assert g.verify_results(spec, first) == []

    tampered = json.loads(json.dumps(first))
    cell = next(item for item in tampered["cells"] if item["family"] == "pushed")
    cell["best_dt"]["points"][0][0] += 1
    assert g.verify_results(spec, tampered)


def test_spec_validation_limits_budget_and_families() -> None:
    with pytest.raises(ValueError):
        g.validate_spec(
            {
                "format_version": 1,
                "seed": 1,
                "time_budget_seconds": 999,
                "claims": {},
                "families": [],
            }
        )
    with pytest.raises(ValueError):
        g.validate_spec(
            {
                "format_version": 1,
                "seed": 1,
                "time_budget_seconds": 10,
                "claims": {},
                "families": [{"name": "shell", "sizes": [4]}],
            }
        )


def test_standalone_worker_writes_results(tmp_path: Path) -> None:
    source = tmp_path / "inputs"
    source.mkdir()
    spec = {
        "format_version": 1,
        "seed": 3,
        "time_budget_seconds": 30,
        "claims": {"dt_ratio_max": 1.5, "greedy_ratio_max": 1.5},
        "families": [{"name": "uniform", "sizes": [5], "trials": 5, "box": 1000}],
    }
    (source / "search.json").write_text(json.dumps(spec))
    output = tmp_path / "outputs"
    completed = subprocess.run(
        [sys.executable, "-I", g.__file__, "--input", str(source), "--output", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    results = json.loads((output / "results.json").read_text())
    assert results["completed"] is True
    assert (output / "summary.md").read_text().startswith("#")
