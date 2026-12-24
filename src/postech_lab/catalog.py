import argparse
import hashlib
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml

from .config import load_config

ROOT = Path(__file__).resolve().parents[2]


def verified_source(source: str, *, root: Path = ROOT) -> Path:
    lock = json.loads((root / "config/discovery-catalog.lock.json").read_text(encoding="utf-8"))
    entry = next((item for item in lock["files"] if item["source"] == source), None)
    if entry is None:
        raise ValueError(f"Source is not in the reviewed catalog lock: {source}")
    relative = entry["path"]
    if not isinstance(relative, str):
        raise ValueError("Catalog path must be a string")
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise ValueError("Unsafe catalog source path")
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError(
            f"Upstream SHA-256 mismatch: {source}; restore or explicitly review an update."
        )
    return path


def verify_catalog(*, root: Path = ROOT) -> int:
    lock = json.loads((root / "config/discovery-catalog.lock.json").read_text(encoding="utf-8"))
    for entry in lock["files"]:
        path = root / entry["path"]
        if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
            raise ValueError("Unsafe catalog source path")
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Upstream SHA-256 mismatch: {entry['path']}")
    return len(lock["files"])


def render_agent(
    role: str,
    *,
    name: str,
    model: str,
    tool_id: str = "",
    knowledge_base_id: str = "",
    root: Path = ROOT,
) -> dict[str, Any]:
    if role not in {"literature", "planner", "runner", "critic"}:
        raise ValueError("Unknown workshop role")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,63}", name):
        raise ValueError("Invalid workshop agent name")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", model):
        raise ValueError("Use an existing model deployment name, not an ARM ID")
    profile = json.loads(
        (root / "scenarios/materials-md/catalog-profile.json").read_text(encoding="utf-8")
    )
    source_name = profile["roles"][role]["source"]
    source = verified_source(source_name, root=root)
    original = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(original, dict) or original.get("kind") != "prompt":
        raise ValueError("Expected an official prompt agent definition")
    source_agent = original["name"]
    instructions = original["instructions"]
    if not isinstance(instructions, str):
        raise ValueError("Official agent instructions must be text")
    extensions: dict[str, Any] = {
        "humanInTheLoop": "Enabled",
        "tools": [],
        "disableDataHandlingTools": False,
        "disableDiscoveryInjectedTools": role in {"planner", "critic"},
    }
    if role == "runner":
        if not re.fullmatch(
            r"/subscriptions/[a-fA-F0-9-]{36}/resourceGroups/[^/]+"
            r"/providers/Microsoft\.Discovery/tools/[a-zA-Z0-9-]+",
            tool_id,
        ):
            raise ValueError("runner requires an approved Discovery tool ID")
        extensions["tools"] = [{"toolId": tool_id, "confirmation": "Enabled"}]
    if role == "literature":
        if not re.fullmatch(
            r"/bookshelves/[a-zA-Z0-9-]+/knowledgeBases/[a-zA-Z0-9-]+",
            knowledge_base_id,
        ):
            raise ValueError(
                "literature requires an actual GA knowledge base ID without /versions/"
            )
        extensions["knowledgeBases"] = [{"knowledgeBaseId": knowledge_base_id}]
    if role == "critic":
        start = instructions.index("## CORE PRINCIPLES")
        end = instructions.index("## UTILITY LIBRARY:", start)
        instructions = instructions[start:end].strip()
    overlay = (root / f"scenarios/materials-md/overlays/{role}.txt").read_text(encoding="utf-8")
    contract = (
        "# Discovery workshop scope\n"
        "This is an explicitly adapted catalog agent, not an unchanged full catalog deployment. "
        "The workshop contract below limits the general source guidance and examples. "
        "It takes precedence over any source instruction to execute immediately, install tools, "
        "expand scope or claim statistical confidence without evidence.\n\n"
    )
    return {
        "kind": "prompt",
        "name": name,
        "displayName": f"Discovery {role.title()}",
        "description": f"Workshop-scoped {role}; adapted from official {source_agent}.",
        "model": {"id": model, "options": {"temperature": 0, "topP": 0}},
        "instructions": contract + instructions + "\n\n# Binding workshop contract\n" + overlay,
        "discoveryExtensions": extensions,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pinned official Discovery catalog; local only")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify")
    render = commands.add_parser("render")
    render.add_argument("--config", type=Path, required=True)
    render.add_argument("--model", required=True)
    render.add_argument("--knowledge-base", required=True)
    render.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        count = verify_catalog()
        if args.command == "verify":
            print(f"공식 원본 {count}개 SHA-256 일치. Azure 배포·실행 확인은 별도입니다.")
            return 0
        config = load_config(args.config)
        agents = {
            role: render_agent(
                role,
                name=f"{config.project}-{role}",
                model=args.model,
                tool_id=config.tool_id,
                knowledge_base_id=args.knowledge_base,
            )
            for role in ("literature", "planner", "runner", "critic")
        }
        args.output.mkdir(parents=True)
        for role, definition in agents.items():
            path = args.output / f"{role}.json"
            with path.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(definition, indent=2, ensure_ascii=False) + "\n")
        print(
            f"로컬 에이전트 정의 4개 생성: {args.output}. Azure 호출·배포·계산은 하지 않았습니다."
        )
        return 0
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as error:
        print(f"카탈로그 준비 실패: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
