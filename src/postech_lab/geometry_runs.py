"""Submit and collect the advanced computational-geometry search on the existing CPU tool."""

import hashlib
import json
import shutil
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from . import geometry
from .auth import token_provider
from .contracts import RunReceipt, SubmissionUncertain, WorkshopConfig
from .discovery import (
    GEOMETRY_COMMAND,
    DiscoveryClient,
    build_payload,
    request_digest,
    validate_receipt,
)
from .runs import resume_run, save_json
from .storage import download_outputs, upload_inputs


def load_search_spec(path: Path) -> dict[str, Any]:
    spec = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(spec, dict):
        raise ValueError("search spec must be a JSON object")
    geometry.validate_spec(spec)
    return spec


def build_bundle(spec: dict[str, Any], destination: Path) -> str:
    """Write the exact worker (stdlib only) and search spec; return a bundle digest."""
    geometry.validate_spec(spec)
    destination.mkdir(parents=True)
    shutil.copyfile(geometry.__file__, destination / "geometry.py")
    (destination / "search.json").write_text(
        json.dumps(spec, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    digest = hashlib.sha256()
    for name in ("geometry.py", "search.json"):
        digest.update(name.encode() + b"\0" + (destination / name).read_bytes())
    return digest.hexdigest()


def plan_summary(config: WorkshopConfig, spec: dict[str, Any]) -> dict[str, object]:
    instances = sum(len(item["sizes"]) * item["trials"] for item in spec["families"])
    return {
        "project": config.project,
        "tool_id": config.tool_id,
        "nodepool_id": config.nodepool_id,
        "command": GEOMETRY_COMMAND,
        "spec_sha256": geometry.spec_digest(spec),
        "families": [item["name"] for item in spec["families"]],
        "max_instances": instances,
        "time_budget_seconds": spec["time_budget_seconds"],
        "claims": spec["claims"],
        "max_cpu": 2,
        "ram_gib": 4,
        "gpu": 0,
    }


def execute(
    config: WorkshopConfig,
    spec: dict[str, Any],
    destination: Path,
    *,
    client: DiscoveryClient | None = None,
    upload: Callable[..., str] = upload_inputs,
) -> RunReceipt:
    if not config.allow_writes:
        raise ValueError("allow_writes=false: 제출이 비활성화되어 있습니다.")
    if not all((config.tool_id, config.nodepool_id, config.image_uri)):
        raise ValueError("진행자가 제공한 tool/nodepool/image 설정이 필요합니다.")
    destination.mkdir(parents=True)
    request_id = str(uuid4())
    source = destination / "inputs"
    bundle = build_bundle(spec, source)
    input_uri = upload(config, source, request_id=request_id)
    payload = build_payload(config, request_id, input_uri, GEOMETRY_COMMAND)
    manifest = {
        "state": "prepared",
        "kind": "geometry",
        "request_id": request_id,
        "request_digest": request_digest(payload),
        "bundle_sha256": bundle,
        "spec_sha256": geometry.spec_digest(spec),
        "workspace_id": config.workspace_id,
        "project": config.project,
        "prepared_at": datetime.now(UTC).isoformat(),
        "payload": payload,
    }
    save_json(destination / "request.json", manifest)
    context = (
        nullcontext(client)
        if client is not None
        else DiscoveryClient(config, token_provider(config, "discovery"))
    )
    with context as active:
        try:
            receipt = active.submit(payload, request_id)
        except SubmissionUncertain:
            save_json(destination / "request.json", {**manifest, "state": "unknown"})
            raise
    save_json(destination / "receipt.json", asdict(receipt))
    save_json(destination / "request.json", {**manifest, "state": "accepted"})
    return receipt


def verify_directory(spec_path: Path, raw: Path) -> dict[str, Any]:
    """Independently recompute every witness in a downloaded results.json."""
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    results_path = raw / "results.json"
    if not results_path.is_file():
        return {"verified": False, "issues": ["results.json이 없습니다."], "claims": {}}
    results = json.loads(results_path.read_text(encoding="utf-8"))
    issues = geometry.verify_results(spec, results)
    if not results.get("completed"):
        issues.append("worker did not finish all cells within the time budget")
    return {
        "verified": not issues,
        "issues": issues,
        "completed": results.get("completed"),
        "elapsed_seconds": results.get("elapsed_seconds"),
        "python": results.get("python"),
        "claims": {name: claim["verdict"] for name, claim in results.get("claims", {}).items()},
    }


def collect(
    config: WorkshopConfig,
    receipt: RunReceipt,
    destination: Path,
    *,
    client: DiscoveryClient | None = None,
    download: Callable[..., list[Path]] = download_outputs,
) -> dict[str, Any]:
    validate_receipt(config, receipt)
    manifest = json.loads((destination / "request.json").read_text(encoding="utf-8"))
    if (
        manifest.get("kind") != "geometry"
        or manifest["request_id"] != receipt.request_id
        or request_digest(manifest["payload"]) != receipt.request_digest
    ):
        raise ValueError("geometry request manifest와 receipt가 일치하지 않습니다.")
    status = resume_run(config, receipt, client=client)
    save_json(destination / "status.json", asdict(status))
    if not status.terminal:
        raise RuntimeError(
            f"작업이 아직 {status.state} 상태입니다. 재제출하지 말고 다시 조회하세요."
        )
    raw = destination / "raw"
    download(config, receipt, raw)
    outcome = {
        "platform_state": status.state,
        **verify_directory(destination / "inputs" / "search.json", raw),
    }
    if status.state != "Succeeded":
        outcome["verified"] = False
        outcome["issues"] = [f"platform status {status.state}", *outcome["issues"]]
    save_json(destination / "verification.json", outcome)
    return outcome


def bench(spec: dict[str, Any], *, per_cell: int = 20) -> dict[str, Any]:
    """Compare Shapely/GEOS Delaunay with the exact-predicate implementation."""
    import time

    try:
        import shapely
        from shapely.geometry import MultiPoint
    except ImportError as error:
        raise RuntimeError(
            "shapely가 없습니다: uv pip install -e '.[geometry]' 후 다시 실행하세요."
        ) from error
    geometry.validate_spec(spec)
    rows = []
    for family in spec["families"]:
        for n in family["sizes"]:
            agree = differ = degenerate = 0
            exact_seconds = geos_seconds = 0.0
            for trial in range(min(per_cell, family["trials"])):
                rng = geometry.instance_rng(spec["seed"], family["name"], n, trial)
                polygon = geometry.generate(family["name"], rng, n, family)
                start = time.perf_counter()
                try:
                    exact = geometry.delaunay(polygon)
                except geometry.DegenerateInput:
                    degenerate += 1
                    continue
                exact_seconds += time.perf_counter() - start
                start = time.perf_counter()
                triangles = shapely.delaunay_triangles(MultiPoint(polygon)).geoms
                geos_seconds += time.perf_counter() - start
                index = {point: i for i, point in enumerate(polygon)}
                found = set()
                for triangle in triangles:
                    corners = [
                        index.get((round(x), round(y))) for x, y in triangle.exterior.coords[:3]
                    ]
                    found.add(tuple(sorted(c for c in corners if c is not None)))
                if found == {tuple(sorted(t)) for t in exact.triangles}:
                    agree += 1
                else:
                    differ += 1
            rows.append(
                {
                    "family": family["name"],
                    "n": n,
                    "agree": agree,
                    "differ": differ,
                    "degenerate_skipped": degenerate,
                    "exact_ms": round(1000 * exact_seconds, 3),
                    "geos_ms": round(1000 * geos_seconds, 3),
                }
            )
    return {"shapely": shapely.__version__, "geos": shapely.geos_version_string, "rows": rows}
