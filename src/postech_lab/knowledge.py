import json
import math
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit
from uuid import uuid4

import httpx

from .contracts import KnowledgeAnswer, KnowledgeCitation, WorkshopConfig
from .service import ServiceClient, require_writes


def _base(config: WorkshopConfig) -> str:
    if not all((config.bookshelf_endpoint, config.bookshelf_name, config.knowledge_base_name)):
        raise ValueError("verified Bookshelf endpoint/name/knowledge base are required")
    return f"/knowledgeBases/{config.knowledge_base_name}"


def _operation_path(config: WorkshopConfig, operation_url: str) -> str:
    base = _base(config)
    expected, parsed = urlsplit(config.bookshelf_endpoint), urlsplit(operation_url)
    if (
        parsed.scheme != "https"
        or parsed.netloc != expected.netloc
        or parsed.fragment
        or not re.fullmatch(re.escape(base) + r"/operations/[a-zA-Z0-9-]+", parsed.path)
        or parse_qsl(parsed.query, keep_blank_values=True) != [("api-version", config.api_version)]
    ):
        raise ValueError("operation URL is outside the configured Bookshelf/knowledge base")
    return parsed.path


def knowledge_status(
    config: WorkshopConfig,
    operation_url: str,
    *,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> dict[str, Any]:
    path = _operation_path(config, operation_url)
    with ServiceClient(config, bookshelf=True, token=token, transport=transport) as client:
        result = client.get(path)
    if (
        result is None
        or result.get("status") not in {"NotStarted", "Running", "Succeeded", "Failed", "Canceled"}
        or result.get("operationType") not in {"Indexing", "Search"}
    ):
        raise ValueError("unknown Bookshelf operation status/type")
    return result


def require_indexed_corpus(
    config: WorkshopConfig,
    *,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> None:
    with ServiceClient(config, bookshelf=True, token=token, transport=transport) as client:
        kb = client.get(_base(config))
    if kb is None:
        raise ValueError("Bookshelf knowledge base is missing")
    run = kb.get("lastIndexingRun", {})
    metrics = run.get("indexingMetrics", {})
    counts = [
        metrics.get(key)
        for key in (
            "documentsProcessed",
            "documentsFailed",
            "documentsTotal",
            "indexingPercentageComplete",
        )
    ]
    if (
        kb.get("provisioningState") != "Succeeded"
        or kb.get("status") != "Succeeded"
        or run.get("status") != "Succeeded"
        or any(type(value) is not int for value in counts)
        or counts[2] <= 0
        or counts[0] != counts[2]
        or counts[1] != 0
        or counts[3] != 100
    ):
        raise ValueError("Bookshelf corpus is not fully indexed; inspect indexing metrics")


def _index_journal(config: WorkshopConfig) -> Path:
    return Path(".local") / f"{config.bookshelf_name}-{config.knowledge_base_name}-index.json"


def prepare_knowledge(
    config: WorkshopConfig,
    *,
    journal: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> None:
    """Register the dedicated corpus without starting an indexing operation."""
    require_writes(config)
    base = _base(config)
    corpus_asset_id = config.corpus_asset_id
    if (
        not corpus_asset_id
        or corpus_asset_id == config.input_asset_id
        or corpus_asset_id == config.output_asset_id
        or not config.bookshelf_identity_id
    ):
        raise ValueError("dedicated corpus asset and identity are required")
    journal = journal or _index_journal(config)
    body = {
        "storageAssetReferences": [
            {"id": corpus_asset_id, "userAssignedIdentity": config.bookshelf_identity_id}
        ],
        "tags": [{"key": "discovery-workshop", "value": config.bookshelf_name}],
        "description": "Research evidence corpus; code and simulation files are excluded.",
        "copilotInstruction": (
            "Cite indexed sources. Report missing evidence; do not invent citations."
        ),
    }
    with ServiceClient(config, bookshelf=True, token=token, transport=transport) as client:
        kb = client.ensure_named(
            base,
            "PATCH",
            base,
            body,
            journal.with_name(journal.stem + "-kb.json"),
            content_type="application/merge-patch+json",
        )
        if kb.get("provisioningState") != "Succeeded" or kb.get("status") != "NotStarted":
            raise ValueError("KB is not ready for its first indexing; no automatic reindex")


def index_knowledge(
    config: WorkshopConfig,
    corpus_asset_id: str,
    *,
    journal: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
) -> str:
    require_writes(config)
    base = _base(config)
    if (
        not corpus_asset_id
        or corpus_asset_id != config.corpus_asset_id
        or corpus_asset_id in (config.input_asset_id, config.output_asset_id)
        or not config.indexing_nodepool_id
        or not config.bookshelf_identity_id
    ):
        raise ValueError("dedicated corpus asset, indexing nodepool and identity are required")
    journal = journal or _index_journal(config)
    request = {
        "nodePoolId": config.indexing_nodepool_id,
        "projectId": config.workspace_id + "/projects/" + config.project,
    }
    with ServiceClient(config, bookshelf=True, token=token, transport=transport) as client:
        previous = client.journal(journal, "POST", base + ":startIndexing", request)
        if previous is None:
            prepare_knowledge(config, journal=journal, transport=transport, token=token)
        accepted = client.submit_once("POST", base + ":startIndexing", request, journal)
    operation = str(accepted["operation_url"])
    _operation_path(config, operation)
    return operation


def _answer(data: dict[str, Any], operation_url: str) -> KnowledgeAnswer:
    results = data["searchResult"]["searchResults"]
    if not isinstance(results, list):
        raise ValueError("searchResults must be an array")
    passages: list[str] = []
    citations: list[KnowledgeCitation] = []
    for position, result in enumerate(results):
        text = result["text"]
        if not isinstance(text, str) or not isinstance(result["citations"], list):
            raise ValueError("malformed Bookshelf passage/citations")
        passages.append(text)
        for citation in result["citations"]:
            filename = citation["fileName"]
            index = citation["index"]
            start, end = citation.get("startOffset"), citation.get("endOffset")
            invalid_offsets = (start is not None or end is not None) and (
                type(start) is not int or type(end) is not int or start < 0 or end < start
            )
            if (
                not isinstance(filename, str)
                or not filename
                or type(index) is not int
                or index < 0
                or invalid_offsets
                or citation["type"] not in {"file_citation", "FileCitation"}
            ):
                raise ValueError("malformed Bookshelf citation")
            citations.append(
                KnowledgeCitation(filename, index, start, end, position, citation["type"])
            )
    return KnowledgeAnswer(tuple(passages), tuple(citations), operation_url)


def query_knowledge(
    config: WorkshopConfig,
    question: str,
    *,
    journal: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    token: Callable[[], str] | None = None,
    wait_seconds: float = 120,
) -> KnowledgeAnswer:
    require_writes(config)
    if not question.strip() or not math.isfinite(wait_seconds) or wait_seconds < 0:
        raise ValueError("nonempty query and finite nonnegative wait are required")
    journal = journal or Path(".local") / "searches" / f"{uuid4()}.json"
    with ServiceClient(config, bookshelf=True, token=token, transport=transport) as client:
        accepted = client.submit_once(
            "POST", _base(config) + ":search", {"query": question}, journal
        )
        operation = str(accepted["operation_url"])
        path = _operation_path(config, operation)
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            data = client.get(path)
            if data is None or data.get("operationType") != "Search":
                raise ValueError("missing or unexpected Bookshelf search operation")
            state = data.get("status")
            if state == "Succeeded":
                return _answer(data, operation)
            if state in {"Failed", "Canceled"}:
                raise RuntimeError(f"Bookshelf {state}: {json.dumps(data, ensure_ascii=False)}")
            if state not in {"NotStarted", "Running"}:
                raise ValueError("unknown Bookshelf search status")
            time.sleep(min(2, max(0, deadline - time.monotonic())))
    raise TimeoutError(
        f"Bookshelf search still pending; not canceled. Resume with journal={journal}; "
        f"operation={operation}"
    )
