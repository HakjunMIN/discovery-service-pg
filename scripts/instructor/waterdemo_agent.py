"""Instructor-only update of the waterdemo LammpsWaterAgent from agents/waterdemo/lammps_water.json.

Needs a write-enabled instructor config for project waterdemo (allow_writes = true). Each call
and response is saved under --evidence. `status` is read-only; `upsert` creates a new agent
version with the spec's instructions and never retries a failed submission.

    uv run --no-sync python scripts/instructor/waterdemo_agent.py \
        --config .local/geometry-instructor.toml status | upsert
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from postech_lab.config import load_config
from postech_lab.contracts import WorkshopConfig
from postech_lab.mcp import McpError, McpSession

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "agents" / "waterdemo" / "lammps_water.json"


def body(result: dict[str, Any]) -> Any:
    if isinstance(result.get("structuredContent"), dict):
        return result["structuredContent"]
    for item in result.get("content", []):
        if isinstance(item, dict) and item.get("type") == "text":
            try:
                return json.loads(item["text"])
            except json.JSONDecodeError:
                return item["text"]
    return result


class Updater:
    def __init__(self, config: WorkshopConfig, session: McpSession, evidence: Path) -> None:
        self.config = config
        self.session = session
        self.evidence = evidence
        self.counter = 0
        evidence.mkdir(parents=True, exist_ok=True)

    def call(self, name: str, arguments: dict[str, Any], *, write: bool = False) -> Any:
        self.counter += 1
        record: dict[str, Any] = {"tool": name, "arguments": arguments, "at": time.time()}
        try:
            record["result"] = body(self.session.call_tool(name, arguments, execute=write))
        except McpError as error:
            record["error"] = str(error)
        stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
        path = self.evidence / f"{stamp}-{self.counter:03d}-{name}.json"
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if "error" in record:
            raise McpError(f"{name} failed; see {path}")
        return record["result"]

    def agent(self, name: str) -> dict[str, Any]:
        result = self.call("GetAgent", {**self.config.scope_arguments(), "agentName": name})
        if not isinstance(result, dict):
            raise McpError(f"GetAgent returned {type(result).__name__}")
        return result

    @staticmethod
    def summary(agent: dict[str, Any]) -> dict[str, Any]:
        latest = ((agent.get("foundryDetails") or {}).get("versions") or {}).get("latest") or {}
        definition = latest.get("definition") or {}
        return {
            "name": agent.get("name"),
            "provisioningState": agent.get("provisioningState"),
            "version": latest.get("version"),
            "model": definition.get("model"),
            "humanInTheLoop": agent.get("humanInTheLoop"),
            "tools": [
                tool.get("toolId", "").rsplit("/", 1)[-1] for tool in agent.get("tools") or []
            ],
            "instructionsHead": str(definition.get("instructions", ""))[:80],
        }

    def upsert(self, spec: dict[str, Any]) -> None:
        tool_root = self.config.tool_id.rsplit("/", 1)[0]
        arguments: dict[str, Any] = {
            **self.config.scope_arguments(),
            "agentName": spec["agentName"],
            "kind": "prompt",
            "model": self.config.chat_model,
            "description": spec["description"],
            "instructions": spec["instructions"],
            "humanInTheLoop": spec["humanInTheLoop"],
            "toolIds": ",".join(f"{tool_root}/{tool}" for tool in spec["tools"]),
        }
        accepted = self.call("UpsertAgent", arguments, write=True)
        operation = ""
        if isinstance(accepted, dict):
            operation = str(accepted.get("operationId") or accepted.get("id") or "")
            operation = operation.rstrip("/").rsplit("/", 1)[-1].split("?")[0]
        for _ in range(30):
            if not operation:
                break
            status = self.call(
                "GetAgentOperation",
                {
                    **self.config.scope_arguments(),
                    "agentName": spec["agentName"],
                    "operationId": operation,
                },
            )
            if isinstance(status, dict) and status.get("status") in {"Succeeded", "Failed"}:
                print(json.dumps({"operation": operation, "status": status.get("status")}))
                break
            time.sleep(10)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, default=Path(".local/waterdemo-agent"))
    parser.add_argument("--spec", type=Path, default=SPEC)
    parser.add_argument("action", choices=("status", "upsert"))
    args = parser.parse_args()
    config = load_config(args.config)
    if config.project != "waterdemo":
        parser.error(f"config project must be waterdemo, got {config.project}")
    spec = json.loads(args.spec.read_text("utf-8"))
    with McpSession(config) as session:
        updater = Updater(config, session, args.evidence)
        before = updater.summary(updater.agent(spec["agentName"]))
        print(json.dumps({"before": before}, ensure_ascii=False))
        if args.action == "upsert":
            updater.upsert(spec)
            after = updater.summary(updater.agent(spec["agentName"]))
            print(json.dumps({"after": after}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
