"""Exact convex-polygon triangulation experiments for the advanced geometry lab.

This file is intentionally standard-library only: the same source runs locally and as the
Discovery worker (`python3 /inputs/geometry.py --input /inputs --output /outputs`).
Coordinates are integers so orientation and in-circle tests are exact; only edge-length sums
use floating point.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import random
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

Point = tuple[int, int]
Polygon = tuple[Point, ...]
Triangle = tuple[int, int, int]
Diagonal = tuple[int, int]

FAMILIES = ("uniform", "near_circle", "pushed", "climb")
MAX_SIZE = 80
MAX_TRIALS = 5000
MAX_BUDGET_SECONDS = 240
RATIO_TOLERANCE = 1e-9


class DegenerateInput(ValueError):
    """Four relevant points are cocircular, so the Delaunay triangulation is not unique."""


@dataclass(frozen=True)
class Triangulation:
    triangles: tuple[Triangle, ...]
    diagonals: tuple[Diagonal, ...]
    weight: float


def orient(a: Point, b: Point, c: Point) -> int:
    value = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (value > 0) - (value < 0)


def incircle(a: Point, b: Point, c: Point, d: Point) -> int:
    """Sign of d relative to the circle through counter-clockwise a, b, c (+1 inside)."""
    rows = [(p[0] - d[0], p[1] - d[1], (p[0] - d[0]) ** 2 + (p[1] - d[1]) ** 2) for p in (a, b, c)]
    (a1, a2, a3), (b1, b2, b3), (c1, c2, c3) = rows
    det = a1 * (b2 * c3 - b3 * c2) - a2 * (b1 * c3 - b3 * c1) + a3 * (b1 * c2 - b2 * c1)
    sign = (det > 0) - (det < 0)
    return sign * orient(a, b, c)


def hull(points: Sequence[Point]) -> Polygon:
    """Strictly convex counter-clockwise hull (collinear points removed)."""
    ordered = sorted(set((int(x), int(y)) for x, y in points))
    if len(ordered) < 3:
        return tuple(ordered)
    lower: list[Point] = []
    upper: list[Point] = []
    for point in ordered:
        while len(lower) >= 2 and orient(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    for point in reversed(ordered):
        while len(upper) >= 2 and orient(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return tuple(lower[:-1] + upper[:-1])


def check_convex(polygon: Sequence[Point]) -> Polygon:
    result = tuple((int(x), int(y)) for x, y in polygon)
    n = len(result)
    if n < 4 or n > MAX_SIZE or len(set(result)) != n:
        raise ValueError(f"polygon needs 4..{MAX_SIZE} distinct vertices")
    for index in range(n):
        if orient(result[index - 2], result[index - 1], result[index]) <= 0:
            raise ValueError("polygon must be strictly convex and counter-clockwise")
    # Left turns everywhere still admit star polygons; require total turning of exactly 2*pi.
    turning = 0.0
    for i in range(n):
        before = math.atan2(result[i][1] - result[i - 1][1], result[i][0] - result[i - 1][0])
        after = math.atan2(
            result[(i + 1) % n][1] - result[i][1], result[(i + 1) % n][0] - result[i][0]
        )
        turning += (after - before) % (2 * math.pi)
    if round(turning / (2 * math.pi)) != 1:
        raise ValueError("polygon must be simple (winding number 1)")
    return result


def _length(a: Point, b: Point) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def perimeter(polygon: Polygon) -> float:
    return math.fsum(_length(polygon[i - 1], polygon[i]) for i in range(len(polygon)))


def _finish(polygon: Polygon, triangles: Sequence[Triangle]) -> Triangulation:
    n = len(polygon)
    edges = {
        (min(a, b), max(a, b))
        for triangle in triangles
        for a, b in (
            (triangle[0], triangle[1]),
            (triangle[1], triangle[2]),
            (triangle[0], triangle[2]),
        )
    }
    diagonals = tuple(sorted(edge for edge in edges if edge[1] - edge[0] not in (1, n - 1)))
    weight = perimeter(polygon) + math.fsum(_length(polygon[a], polygon[b]) for a, b in diagonals)
    return Triangulation(tuple(sorted(triangles)), diagonals, weight)


def mwt(polygon: Sequence[Point]) -> Triangulation:
    """Minimum weight triangulation of a convex polygon by O(n^3) dynamic programming."""
    poly = check_convex(polygon)
    n = len(poly)

    def chord(i: int, j: int) -> float:
        return 0.0 if j - i == 1 or (i == 0 and j == n - 1) else _length(poly[i], poly[j])

    @cache
    def best(i: int, j: int) -> tuple[float, tuple[Triangle, ...]]:
        if j - i < 2:
            return 0.0, ()
        choice: tuple[float, tuple[Triangle, ...]] | None = None
        for k in range(i + 1, j):
            left, left_tris = best(i, k)
            right, right_tris = best(k, j)
            cost = left + right + chord(i, k) + chord(k, j)
            if choice is None or cost < choice[0]:
                choice = (cost, left_tris + right_tris + ((i, k, j),))
        assert choice is not None
        return choice

    return _finish(poly, best(0, n - 1)[1])


def delaunay(polygon: Sequence[Point]) -> Triangulation:
    """Unique Delaunay triangulation of a convex polygon; raises DegenerateInput on ties."""
    poly = check_convex(polygon)
    n = len(poly)
    triangles: list[Triangle] = []

    def apex(i: int, j: int) -> int:
        strict: list[int] = []
        tied = False
        for k in range(i + 1, j):
            signs = [
                incircle(poly[i], poly[k], poly[j], poly[m]) for m in range(n) if m not in (i, j, k)
            ]
            if all(sign < 0 for sign in signs):
                strict.append(k)
            elif all(sign <= 0 for sign in signs):
                tied = True
        if tied or len(strict) != 1:
            raise DegenerateInput(f"cocircular vertices on chord ({i}, {j})")
        return strict[0]

    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        k = apex(i, j)
        triangles.append((i, k, j))
        stack.extend(((i, k), (k, j)))
    return _finish(poly, triangles)


def greedy(polygon: Sequence[Point]) -> Triangulation:
    """Shortest non-crossing diagonals first; exact integer squared lengths, ties by index."""
    poly = check_convex(polygon)
    n = len(poly)
    candidates = sorted(
        (
            (poly[i][0] - poly[j][0]) ** 2 + (poly[i][1] - poly[j][1]) ** 2,
            i,
            j,
        )
        for i in range(n)
        for j in range(i + 2, n)
        if not (i == 0 and j == n - 1)
    )
    chosen: list[Diagonal] = []
    for _, i, j in candidates:
        if all(not (a < i < b < j or i < a < j < b) for a, b in chosen):
            chosen.append((i, j))
        if len(chosen) == n - 3:
            break
    triangles: list[Triangle] = []
    edges = {(a, b) for a, b in chosen} | {(i, i + 1) for i in range(n - 1)} | {(0, n - 1)}
    for a in range(n):
        for b in range(a + 1, n):
            for c in range(b + 1, n):
                if {(a, b), (b, c), (a, c)} <= edges:
                    triangles.append((a, b, c))
    return _finish(poly, triangles)


def evaluate(polygon: Sequence[Point]) -> dict[str, Any]:
    poly = check_convex(polygon)
    best = mwt(poly)
    greedy_tri = greedy(poly)
    result: dict[str, Any] = {
        "n": len(poly),
        "points": [list(point) for point in poly],
        "mwt_weight": best.weight,
        "greedy_weight": greedy_tri.weight,
        "greedy_ratio": greedy_tri.weight / best.weight,
    }
    try:
        dt = delaunay(poly)
    except DegenerateInput:
        return {**result, "degenerate": True}
    return {
        **result,
        "degenerate": False,
        "dt_weight": dt.weight,
        "dt_ratio": dt.weight / best.weight,
        "dt_is_mwt": dt.weight <= best.weight * (1 + RATIO_TOLERANCE),
        "dt_is_fan": any(all(v in tri for tri in dt.triangles) for v in range(len(poly))),
    }


def instance_rng(seed: int, family: str, n: int, trial: int) -> random.Random:
    return random.Random(f"{seed}:{family}:{n}:{trial}")


def _on_circle(rng: random.Random, n: int, radius: int, jitter: float) -> Polygon:
    rotation = rng.uniform(0, 2 * math.pi)
    points = []
    for k in range(n):
        angle = rotation + 2 * math.pi * k / n + rng.uniform(-jitter, jitter)
        scale = radius * (1 + rng.uniform(-jitter, jitter))
        points.append((round(scale * math.cos(angle)), round(scale * math.sin(angle))))
    return hull(points)


def _uniform(rng: random.Random, n: int, params: Mapping[str, Any]) -> Polygon:
    box = int(params.get("box", 1000))
    for _ in range(200):
        angles = sorted(rng.uniform(0, 2 * math.pi) for _ in range(n))
        aspect = rng.uniform(0.05, 1)
        points = [(round(box * math.cos(a)), round(box * aspect * math.sin(a))) for a in angles]
        polygon = hull(points)
        if len(polygon) == n:
            return polygon
    raise RuntimeError("could not sample a strictly convex polygon")


def _near_circle(rng: random.Random, n: int, params: Mapping[str, Any]) -> Polygon:
    radius = int(params.get("radius", 10**6))
    jitter = float(params.get("jitter", 1e-3))
    for _ in range(200):
        polygon = _on_circle(rng, n, radius, jitter)
        if len(polygon) == n:
            return polygon
    raise RuntimeError("could not sample a near-circle polygon")


def _pushed(rng: random.Random, n: int, params: Mapping[str, Any]) -> Polygon:
    """Regular n-gon with one vertex pushed inward: Delaunay becomes that vertex's fan."""
    radius = int(params.get("radius", 10**9))
    push = float(params.get("push", 1e-4))
    rotation = rng.uniform(0, 2 * math.pi)
    points = []
    for k in range(n):
        scale = radius * (1 - push) if k == 0 else radius
        angle = rotation + 2 * math.pi * k / n
        points.append((round(scale * math.cos(angle)), round(scale * math.sin(angle))))
    polygon = hull(points)
    if len(polygon) != n:
        raise RuntimeError("push too large: polygon lost convexity")
    return polygon


def _climb(rng: random.Random, n: int, params: Mapping[str, Any]) -> Polygon:
    """Hill-climb vertex moves on a near-circle start to maximise W(DT)/W(MWT)."""
    radius = int(params.get("radius", 10**6))
    iterations = int(params.get("iterations", 300))
    step = max(1, int(radius * float(params.get("step", 1e-4))))
    current = _near_circle(rng, n, {"radius": radius, "jitter": 1e-4})
    score = _dt_ratio(current)
    for _ in range(iterations):
        index = rng.randrange(n)
        moved = list(current)
        moved[index] = (
            moved[index][0] + rng.randint(-step, step),
            moved[index][1] + rng.randint(-step, step),
        )
        candidate = hull(moved)
        if len(candidate) != n:
            continue
        value = _dt_ratio(candidate)
        if value >= score:
            current, score = candidate, value
    return current


def _dt_ratio(polygon: Polygon) -> float:
    try:
        return delaunay(polygon).weight / mwt(polygon).weight
    except DegenerateInput:
        return 0.0


GENERATORS: dict[str, Callable[[random.Random, int, Mapping[str, Any]], Polygon]] = {
    "uniform": _uniform,
    "near_circle": _near_circle,
    "pushed": _pushed,
    "climb": _climb,
}


def generate(family: str, rng: random.Random, n: int, params: Mapping[str, Any]) -> Polygon:
    if family not in GENERATORS:
        raise ValueError(f"unknown family: {family}")
    return GENERATORS[family](rng, n, params)


def validate_spec(spec: Mapping[str, Any]) -> dict[str, Any]:
    if spec.get("format_version") != 1 or not isinstance(spec.get("seed"), int):
        raise ValueError("search spec needs format_version=1 and integer seed")
    budget = spec.get("time_budget_seconds")
    if not isinstance(budget, (int, float)) or not 0 < budget <= MAX_BUDGET_SECONDS:
        raise ValueError(f"time_budget_seconds must be in (0, {MAX_BUDGET_SECONDS}]")
    families = spec.get("families")
    if not isinstance(families, list) or not families:
        raise ValueError("at least one family is required")
    for family in families:
        if family.get("name") not in FAMILIES:
            raise ValueError(f"family must be one of {FAMILIES}")
        sizes = family.get("sizes")
        if (
            not isinstance(sizes, list)
            or not sizes
            or not all(isinstance(n, int) and 4 <= n <= MAX_SIZE for n in sizes)
        ):
            raise ValueError(f"sizes must be integers in 4..{MAX_SIZE}")
        trials = family.get("trials", 1)
        if not isinstance(trials, int) or not 1 <= trials <= MAX_TRIALS:
            raise ValueError(f"trials must be in 1..{MAX_TRIALS}")
    claims = spec.get("claims", {})
    for key in ("dt_ratio_max", "greedy_ratio_max"):
        if not isinstance(claims.get(key), (int, float)) or claims[key] < 1:
            raise ValueError(f"claims.{key} must be a number >= 1")
    return dict(spec)


def _brief(result: Mapping[str, Any], family: str, trial: int) -> dict[str, Any]:
    keys = ("n", "points", "dt_ratio", "greedy_ratio", "dt_is_fan", "dt_is_mwt")
    return {"family": family, "trial": trial, **{key: result[key] for key in keys if key in result}}


def search(
    spec: Mapping[str, Any], *, clock: Callable[[], float] = time.monotonic
) -> dict[str, Any]:
    validate_spec(spec)
    start = clock()
    deadline = start + float(spec["time_budget_seconds"])
    claims = spec["claims"]
    cells: list[dict[str, Any]] = []
    smallest_c0: dict[str, Any] | None = None
    completed = True
    for family in spec["families"]:
        name = family["name"]
        params = {key: value for key, value in family.items() if key not in {"name", "sizes"}}
        for n in family["sizes"]:
            cell: dict[str, Any] = {
                "family": name,
                "n": n,
                "attempted": 0,
                "evaluated": 0,
                "degenerate": 0,
                "dt_not_mwt": 0,
                "best_dt": None,
                "best_greedy": None,
            }
            for trial in range(int(family.get("trials", 1))):
                if clock() > deadline:
                    completed = False
                    break
                cell["attempted"] += 1
                polygon = generate(name, instance_rng(spec["seed"], name, n, trial), n, params)
                result = evaluate(polygon)
                if result["degenerate"]:
                    cell["degenerate"] += 1
                    continue
                cell["evaluated"] += 1
                if not result["dt_is_mwt"]:
                    cell["dt_not_mwt"] += 1
                    if smallest_c0 is None or n < smallest_c0["n"]:
                        smallest_c0 = _brief(result, name, trial)
                if cell["best_dt"] is None or result["dt_ratio"] > cell["best_dt"]["dt_ratio"]:
                    cell["best_dt"] = _brief(result, name, trial)
                if (
                    cell["best_greedy"] is None
                    or result["greedy_ratio"] > cell["best_greedy"]["greedy_ratio"]
                ):
                    cell["best_greedy"] = _brief(result, name, trial)
            cells.append(cell)
    best_dt = [c["best_dt"] for c in cells if c["best_dt"]]
    best_greedy = [c["best_greedy"] for c in cells if c["best_greedy"]]
    worst_dt = max(best_dt, key=lambda item: item["dt_ratio"], default=None)
    worst_greedy = max(best_greedy, key=lambda item: item["greedy_ratio"], default=None)

    def verdict(found: bool) -> str:
        return "refuted" if found else "no_counterexample_found"

    return {
        "format_version": 1,
        "spec_sha256": spec_digest(spec),
        "python": platform.python_version(),
        "elapsed_seconds": round(clock() - start, 3),
        "completed": completed,
        "cells": cells,
        "claims": {
            "C0": {
                "statement": "For every convex polygon, Delaunay = minimum weight triangulation",
                "verdict": verdict(smallest_c0 is not None),
                "witness": smallest_c0,
            },
            "C1": {
                "statement": f"W(DT) <= {claims['dt_ratio_max']} * W(MWT) for convex polygons",
                "verdict": verdict(
                    worst_dt is not None
                    and worst_dt["dt_ratio"] > claims["dt_ratio_max"] + RATIO_TOLERANCE
                ),
                "witness": worst_dt,
            },
            "C2": {
                "statement": f"W(GT) <= {claims['greedy_ratio_max']} * W(MWT) for convex polygons",
                "verdict": verdict(
                    worst_greedy is not None
                    and worst_greedy["greedy_ratio"] > claims["greedy_ratio_max"] + RATIO_TOLERANCE
                ),
                "witness": worst_greedy,
            },
        },
    }


def spec_digest(spec: Mapping[str, Any]) -> str:
    encoded = json.dumps(dict(spec), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def verify_results(spec: Mapping[str, Any], results: Mapping[str, Any]) -> list[str]:
    """Recompute every reported witness from its integer points; return discrepancies."""
    issues: list[str] = []
    if results.get("spec_sha256") != spec_digest(spec):
        issues.append("spec_sha256 does not match the submitted search spec")
    witnesses: list[tuple[str, Mapping[str, Any]]] = []
    for cell in results.get("cells", []):
        for key in ("best_dt", "best_greedy"):
            if cell.get(key):
                witnesses.append((f"{cell['family']}/n={cell['n']}/{key}", cell[key]))
    for name, claim in results.get("claims", {}).items():
        if claim.get("witness"):
            witnesses.append((f"claim {name}", claim["witness"]))
    for label, witness in witnesses:
        try:
            fresh = evaluate([tuple(point) for point in witness["points"]])
        except (ValueError, KeyError, TypeError) as error:
            issues.append(f"{label}: invalid polygon ({error})")
            continue
        if fresh["degenerate"]:
            issues.append(f"{label}: degenerate on recomputation")
            continue
        for key in ("dt_ratio", "greedy_ratio"):
            if key in witness and not math.isclose(witness[key], fresh[key], rel_tol=1e-12):
                issues.append(f"{label}: {key} {witness[key]} != recomputed {fresh[key]}")
        for key in ("dt_is_mwt", "dt_is_fan"):
            if key in witness and witness[key] != fresh[key]:
                issues.append(f"{label}: {key} mismatch")
    claims = spec.get("claims", {})
    reported = results.get("claims", {})
    c1 = reported.get("C1", {})
    if c1.get("verdict") == "refuted" and not (
        c1.get("witness") and c1["witness"]["dt_ratio"] > claims.get("dt_ratio_max", math.inf)
    ):
        issues.append("C1 marked refuted without a witness above the claimed bound")
    return issues


def summary_markdown(results: Mapping[str, Any]) -> str:
    lines = [
        "# Convex-polygon triangulation search",
        "",
        f"- completed: {results['completed']} (elapsed {results['elapsed_seconds']} s, "
        f"python {results['python']})",
        "",
        "| family | n | evaluated | degenerate | DT != MWT | max W(DT)/W(MWT) | max W(GT)/W(MWT) |",
        "|---|---|---|---|---|---|---|",
    ]
    for cell in results["cells"]:
        dt = cell["best_dt"]["dt_ratio"] if cell["best_dt"] else float("nan")
        gt = cell["best_greedy"]["greedy_ratio"] if cell["best_greedy"] else float("nan")
        lines.append(
            f"| {cell['family']} | {cell['n']} | {cell['evaluated']} | {cell['degenerate']} | "
            f"{cell['dt_not_mwt']} | {dt:.6f} | {gt:.6f} |"
        )
    lines += ["", "| claim | verdict | statement |", "|---|---|---|"]
    for name, claim in results["claims"].items():
        lines.append(f"| {name} | {claim['verdict']} | {claim['statement']} |")
    lines += [
        "",
        "A search that finds no counterexample is not a proof. Degenerate (cocircular) instances "
        "are excluded from ratios.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Exact convex triangulation counterexample search")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    spec = json.loads((args.input / "search.json").read_text(encoding="utf-8"))
    results = search(spec)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.output / "summary.md").write_text(summary_markdown(results), encoding="utf-8")
    print(json.dumps({k: v["verdict"] for k, v in results["claims"].items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
