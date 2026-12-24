import importlib
import json

import httpx
import pytest

OPERATION = (
    "https://postech-md.bookshelf.discovery.azure.com/knowledgeBases/md-knowledge"
    "/operations/00000000-0000-0000-0000-000000000003?api-version=2026-06-01"
)


def api():
    assert importlib.util.find_spec("postech_lab.knowledge"), "Bookshelf adapter is missing"
    return importlib.import_module("postech_lab.knowledge")


def search_result():
    return {
        "id": "00000000-0000-0000-0000-000000000003",
        "status": "Succeeded",
        "operationType": "Search",
        "searchResult": {
            "searchResults": [
                {
                    "text": "교육용 모델의 가정과 한계를 검토해야 합니다.",
                    "citations": [
                        {
                            "fileName": name,
                            "index": index,
                            "startOffset": 2,
                            "endOffset": 10,
                            "type": "file_citation",
                        }
                        for index, name in enumerate(("md-basics.txt", "nve-limits.txt"))
                    ],
                }
            ]
        },
    }


def query_cloud(*, location=OPERATION, result=None):
    requests = []

    def handle(request):
        requests.append(request)
        if request.method == "POST":
            assert request.url.path == "/knowledgeBases/md-knowledge:search"
            return httpx.Response(202, headers={"Operation-Location": location})
        assert str(request.url) == OPERATION
        return httpx.Response(200, json=result if result is not None else search_result())

    return requests, httpx.MockTransport(handle)


@pytest.mark.parametrize("citation_type", ["file_citation", "FileCitation"])
def test_knowledge_response_preserves_source_citations(
    tmp_path, service_config_factory, citation_type
):
    knowledge = api()
    result = search_result()
    for citation in result["searchResult"]["searchResults"][0]["citations"]:
        citation["type"] = citation_type
    _, transport = query_cloud(result=result)
    answer = knowledge.query_knowledge(
        service_config_factory(),
        "이 자료의 주요 가정과 한계는?",
        journal=tmp_path / "query.json",
        transport=transport,
        token=lambda: "offline",
    )
    assert {citation.source_id for citation in answer.citations} == {
        "md-basics.txt",
        "nve-limits.txt",
    }
    assert [(c.start_offset, c.end_offset, c.passage_index) for c in answer.citations] == [
        (2, 10, 0),
        (2, 10, 0),
    ]
    assert answer.passages == ("교육용 모델의 가정과 한계를 검토해야 합니다.",)
    assert answer.operation_url == OPERATION
    assert answer.billed_operation == "Search"


def test_live_file_citation_preserves_missing_offsets(tmp_path, service_config_factory):
    result = search_result()
    result["searchResult"]["searchResults"][0]["citations"] = [
        {
            "type": "FileCitation",
            "index": 0,
            "fileName": "https://example.blob.core.windows.net/corpus/nve-limits.txt",
        }
    ]
    _, transport = query_cloud(result=result)
    answer = api().query_knowledge(
        service_config_factory(),
        "energy error?",
        journal=tmp_path / "query.json",
        transport=transport,
        token=lambda: "offline",
    )
    assert len(answer.citations) == 1
    citation = answer.citations[0]
    assert citation.source_id == "https://example.blob.core.windows.net/corpus/nve-limits.txt"
    assert (citation.index, citation.passage_index, citation.type) == (0, 0, "FileCitation")
    assert (citation.start_offset, citation.end_offset) == (None, None)


@pytest.mark.parametrize(
    "changes",
    [
        {"startOffset": 2},
        {"endOffset": 10},
        {"startOffset": True, "endOffset": 3},
        {"startOffset": 10, "endOffset": 2},
        {"index": True},
        {"type": "WebCitation"},
    ],
)
def test_invalid_optional_citation_fields_are_rejected(tmp_path, service_config_factory, changes):
    result = search_result()
    result["searchResult"]["searchResults"][0]["citations"] = [
        {"type": "FileCitation", "index": 0, "fileName": "nve-limits.txt", **changes}
    ]
    _, transport = query_cloud(result=result)
    with pytest.raises(ValueError, match="malformed Bookshelf citation"):
        api().query_knowledge(
            service_config_factory(),
            "energy error?",
            journal=tmp_path / "query.json",
            transport=transport,
            token=lambda: "offline",
        )


def test_knowledge_query_does_not_trigger_indexing(tmp_path, service_config_factory):
    knowledge = api()
    requests, transport = query_cloud()
    config = service_config_factory()
    for _ in range(2):
        knowledge.query_knowledge(
            config,
            "assumptions?",
            journal=tmp_path / "query.json",
            transport=transport,
            token=lambda: "offline",
        )
    assert [(r.method, r.url.path) for r in requests] == [
        ("POST", "/knowledgeBases/md-knowledge:search"),
        ("GET", "/knowledgeBases/md-knowledge/operations/00000000-0000-0000-0000-000000000003"),
        ("GET", "/knowledgeBases/md-knowledge/operations/00000000-0000-0000-0000-000000000003"),
    ]


@pytest.mark.parametrize(
    "location",
    [
        OPERATION.replace("postech-md.bookshelf.discovery.azure.com", "example.org"),
        OPERATION.replace("md-knowledge/operations", "another-kb/operations"),
        OPERATION + "&redirect=https://example.org",
    ],
)
def test_operation_location_never_forwards_credentials_outside_scope(
    tmp_path, service_config_factory, location
):
    knowledge = api()
    requests, transport = query_cloud(location=location)
    with pytest.raises(ValueError, match="operation"):
        knowledge.query_knowledge(
            service_config_factory(),
            "query",
            journal=tmp_path / "query.json",
            transport=transport,
            token=lambda: "offline",
        )
    assert len(requests) == 1


@pytest.mark.parametrize(
    "operation_id,kind",
    [
        ("indexingrun00000000000000000000000000000003", "Indexing"),
        ("searchrun00000000000000000000000000000003", "Search"),
    ],
)
def test_prefixed_operation_ids_are_polled(service_config_factory, operation_id, kind):
    operation = OPERATION.replace("00000000-0000-0000-0000-000000000003", operation_id)
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(
            200, json={"id": operation_id, "status": "Running", "operationType": kind}
        )

    result = api().knowledge_status(
        service_config_factory(),
        operation,
        transport=httpx.MockTransport(handle),
        token=lambda: "offline",
    )
    assert result["status"] == "Running"
    assert [(request.method, str(request.url)) for request in requests] == [("GET", operation)]


def test_failed_search_is_not_a_successful_empty_answer(tmp_path, service_config_factory):
    knowledge = api()
    _, transport = query_cloud(
        result={
            "id": "00000000-0000-0000-0000-000000000003",
            "operationType": "Search",
            "status": "Failed",
            "error": {"code": "IndexNotReady", "message": "offline failure fixture"},
        }
    )
    with pytest.raises(RuntimeError, match="IndexNotReady"):
        knowledge.query_knowledge(
            service_config_factory(),
            "query",
            journal=tmp_path / "query.json",
            transport=transport,
            token=lambda: "offline",
        )


def test_uncertain_query_is_durable_and_not_resubmitted(tmp_path, service_config_factory):
    knowledge = api()
    requests = []

    def timeout(request):
        requests.append(request)
        raise httpx.ReadTimeout("response lost", request=request)

    journal = tmp_path / "query.json"
    for _ in range(2):
        with pytest.raises(RuntimeError, match="uncertain"):
            knowledge.query_knowledge(
                service_config_factory(),
                "query",
                journal=journal,
                transport=httpx.MockTransport(timeout),
                token=lambda: "offline",
            )
    assert len(requests) == 1
    assert json.loads(journal.read_text())["state"] == "uncertain"


def test_prepare_only_creates_kb_once_without_indexing(tmp_path, service_config_factory):
    config = service_config_factory(indexing_nodepool_id="")
    remote = {}
    writes = []

    def handle(request):
        if request.method == "GET":
            return httpx.Response(200, json=remote) if remote else httpx.Response(404)
        writes.append((request.method, request.url.path))
        remote.update(
            json.loads(request.content), provisioningState="Succeeded", status="NotStarted"
        )
        return httpx.Response(201, json=remote)

    for _ in range(2):
        api().prepare_knowledge(
            config,
            journal=tmp_path / "index.json",
            transport=httpx.MockTransport(handle),
            token=lambda: "offline",
        )
    assert writes == [("PATCH", "/knowledgeBases/md-knowledge")]
    assert remote["storageAssetReferences"][0]["id"] == config.corpus_asset_id


@pytest.mark.parametrize("server_tags", [[], [{"key": "indexerType", "value": "LGR"}]])
def test_index_uses_dedicated_corpus_and_returns_async_receipt(
    tmp_path, service_config_factory, server_tags
):
    knowledge = api()
    config = service_config_factory()
    remote = {}
    writes = []

    def handle(request):
        if request.method == "GET":
            return httpx.Response(200, json=remote) if remote else httpx.Response(404)
        body = json.loads(request.content)
        writes.append((request.method, request.url.path, body))
        if request.method == "PATCH":
            assert request.headers["Content-Type"] == "application/merge-patch+json"
            remote.update(body, provisioningState="Succeeded", status="NotStarted")
            remote["tags"] = [*server_tags, *body["tags"]]
            return httpx.Response(201, json=remote)
        assert request.url.path == "/knowledgeBases/md-knowledge:startIndexing"
        return httpx.Response(202, headers={"Operation-Location": OPERATION})

    for _ in range(2):
        result = knowledge.index_knowledge(
            config,
            config.corpus_asset_id,
            journal=tmp_path / "index.json",
            transport=httpx.MockTransport(handle),
            token=lambda: "offline",
        )
        assert result == OPERATION
    assert [entry[0] for entry in writes] == ["PATCH", "POST"]
    assert writes[0][2]["tags"] == [{"key": "discovery-workshop", "value": config.bookshelf_name}]
    assert writes[0][2]["storageAssetReferences"] == [
        {"id": config.corpus_asset_id, "userAssignedIdentity": config.bookshelf_identity_id}
    ]
    assert writes[1][2] == {
        "nodePoolId": config.indexing_nodepool_id,
        "projectId": config.workspace_id + "/projects/postech-md-team1",
    }


@pytest.mark.parametrize("changed", ["tag_value", "duplicate_tag", "extra_corpus"])
def test_owned_kb_changes_still_block_indexing(tmp_path, service_config_factory, changed):
    knowledge = api()
    config = service_config_factory()
    remote = {}
    writes = []

    def handle(request):
        if request.method == "GET":
            return httpx.Response(200, json=remote) if remote else httpx.Response(404)
        writes.append(request.method)
        assert request.method == "PATCH"
        remote.update(
            json.loads(request.content), provisioningState="Accepted", status="NotStarted"
        )
        return httpx.Response(201, json=remote)

    kwargs = {
        "journal": tmp_path / "index.json",
        "transport": httpx.MockTransport(handle),
        "token": lambda: "offline",
    }
    with pytest.raises(ValueError, match="not ready"):
        knowledge.index_knowledge(config, config.corpus_asset_id, **kwargs)
    remote["provisioningState"] = "Succeeded"
    if changed == "tag_value":
        remote["tags"][0]["value"] = "another-workshop"
    elif changed == "duplicate_tag":
        remote["tags"].append({"key": "discovery-workshop", "value": "another-workshop"})
    else:
        remote["storageAssetReferences"].append(
            {"id": config.input_asset_id, "userAssignedIdentity": config.bookshelf_identity_id}
        )
    with pytest.raises(ValueError, match="unowned"):
        knowledge.index_knowledge(config, config.corpus_asset_id, **kwargs)
    assert writes == ["PATCH"]


def test_existing_unowned_kb_is_not_updated(tmp_path, service_config_factory):
    knowledge = api()
    writes = []

    def handle(request):
        if request.method != "GET":
            writes.append(request)
        return httpx.Response(200, json={"name": "md-knowledge", "tags": []})

    config = service_config_factory()
    with pytest.raises(ValueError, match="unowned"):
        knowledge.index_knowledge(
            config,
            config.corpus_asset_id,
            journal=tmp_path / "index.json",
            transport=httpx.MockTransport(handle),
            token=lambda: "offline",
        )
    assert not writes


def test_read_only_config_blocks_paid_query_before_auth(tmp_path, service_config_factory):
    knowledge = api()
    with pytest.raises(ValueError, match="allow_writes"):
        knowledge.query_knowledge(
            service_config_factory(allow_writes=False), "question", journal=tmp_path / "query.json"
        )
