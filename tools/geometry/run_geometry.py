"""Discovery tool entry point for the advanced geometry lab (baked into /opt/geometry).

Usage (the only command the Discovery agent may run):
    python3 /opt/geometry/run_geometry.py random  /app/outputs
    python3 /opt/geometry/run_geometry.py extreme /app/outputs
    python3 /opt/geometry/run_geometry.py custom  /app/outputs '<search spec JSON>'

Writes search.json, results.json, summary.md, worst_case.json, ratio_vs_n.png (if matplotlib
is present) and manifest.json, re-verifies every witness from its integer points, and exits
non-zero on any invalid input or verification failure.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import geometry  # /opt/geometry/geometry.py inside the image
except ModuleNotFoundError:
    from postech_lab import geometry

PRESETS = ("random", "extreme")
CUSTOM_BUDGET_SECONDS = 200
USAGE = "usage: run_geometry.py {random|extreme|custom} OUTPUT_DIR ['<spec JSON>' for custom]"


def _preset_dir() -> Path:
    baked = HERE / "presets"
    return baked if baked.is_dir() else HERE.parents[1] / "scenarios" / "geometry-mwt" / "presets"


def load_spec(preset: str, spec_json: str | None) -> dict[str, Any]:
    if preset in PRESETS:
        if spec_json is not None:
            raise ValueError("presets take no spec JSON; use 'custom'")
        spec = json.loads((_preset_dir() / f"{preset}.json").read_text(encoding="utf-8"))
    elif preset == "custom":
        if not spec_json:
            raise ValueError("custom needs a search spec JSON string as the third argument")
        spec = json.loads(spec_json)
        if not isinstance(spec, dict):
            raise ValueError("custom spec must be a JSON object")
        budget = spec.get("time_budget_seconds")
        if not isinstance(budget, (int, float)) or budget > CUSTOM_BUDGET_SECONDS:
            raise ValueError(f"custom time_budget_seconds must be <= {CUSTOM_BUDGET_SECONDS}")
    else:
        raise ValueError(f"unknown preset {preset!r}; choose random, extreme or custom")
    return geometry.validate_spec(spec)


def worst_case(results: dict[str, Any]) -> dict[str, Any] | None:
    witness = results["claims"]["C1"]["witness"]
    if not witness:
        return None
    fresh = geometry.evaluate([tuple(point) for point in witness["points"]])
    keys = ("n", "points", "mwt_weight", "dt_weight", "greedy_weight", "dt_ratio", "greedy_ratio")
    return {
        "claim": "C1",
        "family": witness["family"],
        "trial": witness["trial"],
        **{key: fresh[key] for key in keys},
        "dt_is_fan": fresh["dt_is_fan"],
        "dt_is_mwt": fresh["dt_is_mwt"],
    }


def plot(results: dict[str, Any], destination: Path) -> bool:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    figure, axis = plt.subplots(figsize=(6, 4))
    for family in sorted({cell["family"] for cell in results["cells"]}):
        cells = [c for c in results["cells"] if c["family"] == family and c["best_dt"]]
        sizes = [c["n"] for c in cells]
        axis.plot(sizes, [c["best_dt"]["dt_ratio"] for c in cells], "o-", label=family)
    axis.axhline(2.0, color="gray", linestyle="--", label="claimed bound 2.0")
    axis.set_xlabel("n (vertices)")
    axis.set_ylabel("max W(DT) / W(MWT)")
    axis.legend()
    figure.tight_layout()
    figure.savefig(destination, dpi=120)
    plt.close(figure)
    return True


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(preset: str, output: Path, spec_json: str | None = None) -> dict[str, Any]:
    spec = load_spec(preset, spec_json)
    started = time.monotonic()
    results = geometry.search(spec)
    issues = geometry.verify_results(spec, results)
    output.mkdir(parents=True, exist_ok=True)

    def write(name: str, data: object) -> None:
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        (output / name).write_text(text, encoding="utf-8")

    write("search.json", spec)
    write("results.json", results)
    (output / "summary.md").write_text(geometry.summary_markdown(results), encoding="utf-8")
    case = worst_case(results)
    if case:
        write("worst_case.json", case)
    plotted = plot(results, output / "ratio_vs_n.png")
    files = sorted(p.name for p in output.iterdir() if p.is_file() and p.name != "manifest.json")
    manifest = {
        "preset": preset,
        "spec_sha256": results["spec_sha256"],
        "geometry_sha256": _sha256(Path(geometry.__file__)),
        "python": results["python"],
        "wall_seconds": round(time.monotonic() - started, 3),
        "completed": results["completed"],
        "verdicts": {name: claim["verdict"] for name, claim in results["claims"].items()},
        "max_dt_ratio": case["dt_ratio"] if case else None,
        "worst_n": case["n"] if case else None,
        "plot": plotted,
        "self_check_issues": issues,
        "files": {name: _sha256(output / name) for name in files},
    }
    write("manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (2, 3):
        print(USAGE, file=sys.stderr)
        return 2
    try:
        manifest = run(args[0], Path(args[1]), args[2] if len(args) == 3 else None)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    keys = ("preset", "verdicts", "max_dt_ratio", "worst_n", "completed", "wall_seconds")
    print(json.dumps({key: manifest[key] for key in keys}, ensure_ascii=False))
    for issue in manifest["self_check_issues"]:
        print(f"self-check: {issue}", file=sys.stderr)
    return 1 if manifest["self_check_issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
