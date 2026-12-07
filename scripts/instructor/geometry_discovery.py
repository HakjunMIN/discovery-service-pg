"""Instructor-only provisioning for the advanced geometry Discovery lab.

Uses the official Discovery MCP server with the instructor's own Entra login and a
write-enabled instructor config (allow_writes = true). Every call and response is saved
under --evidence. Run `status` first; each write step is idempotent-by-inspection and
never retries a failed submission automatically.

    uv run --no-sync python scripts/instructor/geometry_discovery.py \
        --config .local/geometry-instructor.toml status
    ... kb-create | kb-index | kb-wait | agents | investigation | conversation | ask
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
AGENTS = ("librarian", "runner", "critic", "scout", "planner")
# Knowledge base name -> storage asset under the same storage container as corpus_asset_id.
KNOWLEDGE_BASES: dict[str, dict[str, str]] = {
    "geometry-notes": {
        "asset": "geometry-corpus",
        "description": (
            "POSTECH advanced geometry corpus: MWT definitions, Delaunay vs MWT, greedy "
            "triangulation and the counterexample search protocol. Original bilingual teaching "
            "notes, no paper text."
        ),
        "instruction": (
            "Cite the document ID of every passage. Separate literature results, workshop "
            "measurements and conjectures. Report missing evidence; do not invent citations or "
            "constants."
        ),
    },
    "geometry-literature": {
        "asset": "geometry-literature",
        "description": (
            "POSTECH advanced geometry paper cards: bilingual cards written for this workshop "
            "about triangulation papers, with DOI, OpenAlex ID, retrieval date and verification "
            "level. No abstracts or full text."
        ),
        "instruction": (
            "Cite the card ID and DOI. Always state the verification level (metadata, abstract or "
            "full text) and whether a claim is secondary. Never upgrade a title or abstract to a "
            "theorem, constant or construction."
        ),
    },
}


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


class Provisioner:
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

    @property
    def scope(self) -> dict[str, str]:
        return {
            "subscriptionId": self.config.subscription_id,
            "resourceGroupName": self.config.resource_group,
        }

    knowledge_base = ""

    @property
    def kb(self) -> dict[str, str]:
        return {
            **self.scope,
            "bookshelfName": self.config.bookshelf_name,
            "knowledgeBaseName": self.knowledge_base or self.config.knowledge_base_name,
        }

    def kb_create(self) -> None:
        name = self.kb["knowledgeBaseName"]
        meta = KNOWLEDGE_BASES[name]
        container = self.config.corpus_asset_id.rsplit("/", 1)[0]
        self.call(
            "CreateOrUpdateKnowledgeBase",
            {
                **self.kb,
                "description": meta["description"],
                "copilotInstruction": meta["instruction"],
                "storageAssetId": f"{container}/{meta['asset']}",
                "userAssignedIdentityId": self.config.bookshelf_identity_id,
            },
            write=True,
        )
        # Rehearsal: Accepted for about 9-12 minutes before Succeeded; poll up to 15 minutes.
        for _ in range(90):
            state = self.call("GetKnowledgeBase", self.kb)
            if isinstance(state, dict) and state.get("provisioningState") in {
                "Succeeded",
                "Failed",
            }:
                print(json.dumps({k: state.get(k) for k in ("provisioningState", "status")}))
                return
            time.sleep(10)
        raise McpError("knowledge base did not reach a terminal provisioning state")

    def kb_index(self, index_project: str) -> None:
        project_id = f"{self.config.workspace_id}/projects/{index_project}"
        accepted = self.call(
            "StartIndexing",
            {**self.kb, "nodePoolId": self.config.indexing_nodepool_id, "projectId": project_id},
            write=True,
        )
        result = accepted.get("result") if isinstance(accepted, dict) else None
        operation = str((result or {}).get("runId") or "")
        if not operation:
            raise McpError(f"StartIndexing returned no runId: {accepted}")
        print(json.dumps({"operation": operation, "status": accepted.get("status")}))
        self.kb_wait(operation)

    def kb_wait(self, operation: str) -> None:
        for _ in range(90):
            status = self.call("GetIndexingOperationStatus", {**self.kb, "operationId": operation})
            if isinstance(status, dict) and status.get("status") in {
                "Succeeded",
                "Failed",
                "Canceled",
            }:
                print(json.dumps({"operation": operation, "status": status.get("status")}))
                return
            time.sleep(20)
        raise McpError(f"indexing {operation} still running; poll it later")

    def agents(self, roles: tuple[str, ...] = AGENTS) -> None:
        tool_root = self.config.tool_id.rsplit("/", 1)[0]
        for role in roles:
            spec = json.loads((ROOT / "agents" / "geometry" / f"{role}.json").read_text("utf-8"))
            arguments: dict[str, Any] = {
                **self.config.scope_arguments(),
                "agentName": spec["agentName"],
                "kind": "prompt",
                "model": self.config.chat_model,
                "description": spec["description"],
                "instructions": spec["instructions"],
                "humanInTheLoop": "Disabled",
            }
            if spec["tools"]:
                arguments["toolIds"] = ",".join(f"{tool_root}/{tool}" for tool in spec["tools"])
            if "foundryTools" in spec:
                # Hosted Foundry tools such as [{"type": "web_search"}]; [] removes them.
                arguments["foundryTools"] = json.dumps(spec["foundryTools"])
            if spec["knowledgeBases"]:
                arguments["knowledgeBaseIds"] = ",".join(
                    # GA 2026-06-01 rejects a /versions/{v} suffix on agent KB references.
                    f"/bookshelves/{self.config.bookshelf_name}/knowledgeBases/{kb}"
                    for kb in spec["knowledgeBases"]
                )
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
                    break
                time.sleep(10)
            agent = self.call(
                "GetAgent", {**self.config.scope_arguments(), "agentName": spec["agentName"]}
            )
            summary = {key: agent.get(key) for key in ("name", "provisioningState", "tools")}
            summary["knowledgeBases"] = agent.get("knowledgeBases")
            print(json.dumps(summary, ensure_ascii=False))

    @property
    def workspace(self) -> dict[str, str]:
        scope = self.config.scope_arguments()
        return {key: scope[key] for key in ("subscriptionId", "resourceGroupName", "workspaceName")}

    def investigation(self, name: str) -> None:
        result = self.call(
            "CreateOrUpdateInvestigation",
            {**self.config.scope_arguments(), "investigationName": name, "displayName": name},
            write=True,
        )
        print(json.dumps(result, ensure_ascii=False)[:400])

    def conversation(self, investigation: str, display: str) -> None:
        result = self.call(
            "CreateConversation",
            {
                **self.config.scope_arguments(),
                "investigationName": investigation,
                "displayName": display,
            },
            write=True,
        )
        print(json.dumps(result, ensure_ascii=False)[:600])

    def ask(self, conversation: str, agent: str, message: str, wait: int) -> None:
        accepted = self.call(
            "CreateResponse",
            {
                **self.workspace,
                "conversationName": conversation,
                "agentName": agent,
                "messageText": message,
            },
            write=True,
        )
        response_id = str(accepted.get("id") or accepted.get("discoveryResponseId") or "")
        if not response_id:
            raise McpError(f"CreateResponse returned no id: {accepted}")
        print(json.dumps({"response": response_id, "status": accepted.get("status")}))
        deadline = time.monotonic() + wait
        response: Any = accepted
        while time.monotonic() < deadline:
            time.sleep(15)
            response = self.session.call_tool(
                "GetResponse",
                {
                    **self.workspace,
                    "conversationName": conversation,
                    "discoveryResponseId": response_id,
                },
            )
            response = body(response)
            if isinstance(response, dict) and response.get("status") in {
                "completed",
                "failed",
                "cancelled",
                "incomplete",
            }:
                break
        path = self.evidence / f"response-{agent}-{response_id}.json"
        path.write_text(json.dumps(response, indent=2, ensure_ascii=False) + "\n", "utf-8")
        print(json.dumps({"status": response.get("status"), "saved": str(path)}))
        for item in response.get("output", []) or []:
            kind = item.get("type")
            if kind == "function_call":
                print(f"[call] {item.get('name')} {str(item.get('arguments'))[:300]}")
            elif kind == "function_call_output":
                print(f"[out] {str(item.get('output'))[:300]}")
            elif kind == "message":
                for part in item.get("content", []) or []:
                    if part.get("text"):
                        print("[message]\n" + part["text"])

    def status(self) -> None:
        tool = self.call(
            "GetDiscoveryTool", {**self.scope, "toolName": self.config.tool_id.rsplit("/", 1)[-1]}
        )
        report: dict[str, Any] = {
            "tool": (tool.get("properties") or {}).get("provisioningState")
            if isinstance(tool, dict)
            else tool,
            "kb": {},
            "agents": {},
        }
        for name in KNOWLEDGE_BASES:
            try:
                kb: Any = self.call("GetKnowledgeBase", {**self.kb, "knowledgeBaseName": name})
                report["kb"][name] = (
                    {k: kb.get(k) for k in ("provisioningState", "status")}
                    if isinstance(kb, dict)
                    else kb
                )
            except McpError as error:
                report["kb"][name] = f"missing or error: {error}"
        for role in AGENTS:
            name = json.loads((ROOT / "agents" / "geometry" / f"{role}.json").read_text("utf-8"))[
                "agentName"
            ]
            try:
                agent = self.call("GetAgent", {**self.config.scope_arguments(), "agentName": name})
                report["agents"][name] = (
                    agent.get("provisioningState") if isinstance(agent, dict) else agent
                )
            except McpError as error:
                report["agents"][name] = f"missing or error: {error}"
        print(json.dumps(report, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, default=Path(".local/geometry-provision"))
    parser.add_argument("--index-project", default="pmd4626r-a")
    parser.add_argument(
        "--kb", choices=tuple(KNOWLEDGE_BASES), help="kb-*: knowledge base (default from config)"
    )
    parser.add_argument("--only", choices=AGENTS, action="append", help="agents: subset")
    parser.add_argument("--investigation", default="geo-rehearsal-20261204")
    parser.add_argument("--conversation", help="conversation name (ask) or display name")
    parser.add_argument("--agent", help="ask: agent name")
    parser.add_argument("--message-file", type=Path, help="ask: UTF-8 prompt file")
    parser.add_argument("--operation", help="kb-wait: indexing run id")
    parser.add_argument("--wait", type=int, default=900, help="ask: seconds to poll")
    parser.add_argument(
        "action",
        choices=(
            "status",
            "kb-create",
            "kb-index",
            "kb-wait",
            "agents",
            "investigation",
            "conversation",
            "ask",
        ),
    )
    args = parser.parse_args()
    config = load_config(args.config)
    with McpSession(config) as session:
        provisioner = Provisioner(config, session, args.evidence)
        provisioner.knowledge_base = args.kb or ""
        if args.action == "kb-create":
            provisioner.kb_create()
        elif args.action == "kb-index":
            provisioner.kb_index(args.index_project)
        elif args.action == "kb-wait":
            if not args.operation:
                parser.error("kb-wait needs --operation")
            provisioner.kb_wait(args.operation)
        elif args.action == "agents":
            provisioner.agents(tuple(args.only or AGENTS))
        elif args.action == "investigation":
            provisioner.investigation(args.investigation)
        elif args.action == "conversation":
            provisioner.conversation(args.investigation, args.conversation or "geo-rehearsal")
        elif args.action == "ask":
            if not (args.conversation and args.agent and args.message_file):
                parser.error("ask needs --conversation, --agent and --message-file")
            message = args.message_file.read_text("utf-8").strip()
            provisioner.ask(args.conversation, args.agent, message, args.wait)
        else:
            provisioner.status()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
