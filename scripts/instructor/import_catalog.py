"""Import a reviewed, immutable subset of the official Discovery catalog."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

COMMIT = "08cb6df3a04448a59b9527b48ce8244e21a42319"
REPOSITORY = "https://github.com/microsoft/discovery"
PREFIXES = (
    "agents/lammps/",
    "agents/bookshelf-researcher/",
    "skills/evidence-comparison-dashboard/",
    "skills/build-research-paper/",
)
FILES = {
    "LICENSE",
    "README.md",
    "starter-kits/chemistry-and-materials/kit.json",
    "agents/stat-agent/agent.yaml",
    "agents/stat-agent/metadata.yaml",
    "agents/stat-agent/README.md",
    ".github/skills/discovery-design-tasks/SKILL.md",
    ".github/skills/discovery-services-agent-deployer/SKILL.md",
    ".github/skills/discovery-services-starter-kit-deployer/SKILL.md",
    "skills/validated-scenario-runner/SKILL.md",
    "validated-scenarios/README.md",
    "validated-scenarios/cms/moisturizer-formulation/README.md",
    "validated-scenarios/templates/Validated-Scenario-Template.md",
    "docs/schemas/starter-kit-schema.json",
}


def import_catalog(source: Path, destination: Path) -> int:
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", "--no-pager", "-C", str(source), *args])

    origin = git("remote", "get-url", "origin").decode().strip().removesuffix(".git")
    if origin != REPOSITORY or git("rev-parse", "HEAD").decode().strip() != COMMIT:
        raise ValueError(
            "Use the reviewed microsoft/discovery commit; do not import a moving branch."
        )
    records = []
    contents: dict[str, bytes] = {}
    found = set()
    for record in git("ls-tree", "-rz", COMMIT).split(b"\0"):
        if not record:
            continue
        header, name_bytes = record.split(b"\t", 1)
        name = name_bytes.decode("utf-8")
        if name not in FILES and not name.startswith(PREFIXES):
            continue
        mode, kind, object_id = header.decode().split()
        if mode not in {"100644", "100755"} or kind != "blob":
            raise ValueError(f"Only regular upstream files can be imported: {name}")
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Unsafe upstream path")
        found.add(name)
        data = git("cat-file", "blob", object_id)
        local = (
            ".github/" + name
            if name.startswith(
                ("skills/evidence-comparison-dashboard/", "skills/build-research-paper/")
            )
            else "vendor/discovery/" + name
        )
        contents[local] = data
        records.append(
            {
                "source": name,
                "path": local,
                "sha256": hashlib.sha256(data).hexdigest(),
                "url": f"{REPOSITORY}/blob/{COMMIT}/{name}",
            }
        )
    if FILES - found:
        raise ValueError(f"Missing reviewed sources: {sorted(FILES - found)}")
    for skill in ("evidence-comparison-dashboard", "build-research-paper"):
        local = f".github/skills/{skill}/LICENSE"
        data = contents["vendor/discovery/LICENSE"]
        contents[local] = data
        records.append(
            {
                "source": "LICENSE",
                "path": local,
                "sha256": hashlib.sha256(data).hexdigest(),
                "url": f"{REPOSITORY}/blob/{COMMIT}/LICENSE",
            }
        )
    lock = {
        "format_version": 1,
        "repository": REPOSITORY,
        "commit": COMMIT,
        "license": "MIT",
        "files": sorted(records, key=lambda item: item["path"]),
    }
    contents["config/discovery-catalog.lock.json"] = (json.dumps(lock, indent=2) + "\n").encode()
    for relative, data in contents.items():
        target = destination / relative
        if target.is_symlink() or any(parent.is_symlink() for parent in target.parents):
            raise ValueError(f"Refusing a symlink destination: {relative}")
        if target.exists() and target.read_bytes() != data:
            raise FileExistsError(f"Refusing to overwrite changed file: {relative}")
    for relative, data in contents.items():
        target = destination / relative
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
    return len(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    print(f"Imported {import_catalog(args.source, root)} pinned upstream files; no Azure calls.")
