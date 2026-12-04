from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest
from azure.storage.blob import BlobProperties
from test_runs import CONFIG, REQUEST, receipt

from postech_lab import experiments, storage


class OfflineBlobs:
    def __init__(self, content=None):
        self.content = content or {}

    def names(self, prefix):
        return [name for name in self.content if name.startswith(prefix)]

    def read(self, name):
        return iter([self.content[name]])

    def write(self, name, source):
        if name in self.content:
            raise FileExistsError(name)
        self.content[name] = source.read_bytes()


def test_upload_uses_team_prefix_and_does_not_overwrite(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "initial.restart").write_bytes(b"offline-test")
    blobs = OfflineBlobs()
    uri = storage.upload_inputs(CONFIG, source, request_id=REQUEST, connection=(blobs, "runs"))
    assert uri.endswith(f"/paths/{REQUEST}/inputs")
    assert blobs.content == {f"runs/{REQUEST}/inputs/initial.restart": b"offline-test"}
    with pytest.raises(FileExistsError):
        storage.upload_inputs(CONFIG, source, request_id=REQUEST, connection=(blobs, "runs"))


def test_real_worker_package_can_be_uploaded_without_rejecting_python_init(tmp_path, spec):
    bundle = tmp_path / "bundle"
    experiments.build_worker_bundle(spec, bundle)
    blobs = OfflineBlobs()
    storage.upload_inputs(CONFIG, bundle, request_id=REQUEST, connection=(blobs, "runs"))
    assert f"runs/{REQUEST}/inputs/postech_lab/__init__.py" in blobs.content
    assert blobs.content[f"runs/{REQUEST}/inputs/driver.py"] == (bundle / "driver.py").read_bytes()


@pytest.mark.parametrize(
    "bad_path", ["../outside", r"..\outside", "C:outside", "NUL", "a/../outside", "file."]
)
def test_download_rejects_traversal_and_cross_container_refs(tmp_path, bad_path):
    blobs = OfflineBlobs({f"runs/{REQUEST}/outputs/{bad_path}": b"untrusted"})
    with pytest.raises(ValueError):
        storage.download_outputs(CONFIG, receipt(), tmp_path / "raw", connection=(blobs, "runs"))
    assert not (tmp_path / "outside").exists()
    foreign = replace(receipt(), output_uri=receipt().output_uri.replace("/team1/", "/team2/"))
    with pytest.raises(ValueError):
        storage.download_outputs(CONFIG, foreign, tmp_path / "foreign", connection=(blobs, "runs"))


def test_download_preserves_exact_bytes_and_existing_destination(tmp_path):
    blobs = OfflineBlobs({f"runs/{REQUEST}/outputs/condition-0.log": b"raw\r\nbytes"})
    paths = storage.download_outputs(
        CONFIG, receipt(), tmp_path / "raw", connection=(blobs, "runs")
    )
    assert paths[0].read_bytes() == b"raw\r\nbytes"
    with pytest.raises(FileExistsError):
        storage.download_outputs(CONFIG, receipt(), tmp_path / "raw", connection=(blobs, "runs"))


def test_azure_download_skips_directory_markers_but_preserves_empty_files(tmp_path):
    root = f"runs/{REQUEST}/outputs/"
    contents = {
        root + "inputs": (b"", {"hdi_isfolder": "true"}),
        root + "inputs/__init__.py": (b"", None),
        root + "inputs/condition-0.in": (b"run 800\n", None),
    }

    def list_blobs(*, name_starts_with, include=None):
        return [
            BlobProperties(
                name=name,
                size=len(data),
                metadata=metadata if include == ["metadata"] else None,
            )
            for name, (data, metadata) in contents.items()
            if name.startswith(name_starts_with)
        ]

    client = SimpleNamespace(
        list_blobs=list_blobs,
        download_blob=lambda name: SimpleNamespace(chunks=lambda: iter([contents[name][0]])),
    )
    destination = tmp_path / "raw"
    paths = storage.download_outputs(
        CONFIG, receipt(), destination, connection=(storage.AzureBlobs(client), "runs")
    )
    assert {path.relative_to(destination).as_posix() for path in paths} == {
        "inputs/__init__.py",
        "inputs/condition-0.in",
    }
    assert (destination / "inputs/__init__.py").read_bytes() == b""
    assert (destination / "inputs/condition-0.in").read_bytes() == b"run 800\n"


def test_blob_location_requires_matching_asset_and_container():
    calls = []

    def server(request):
        calls.append(request.url.path)
        if "/storageAssets/" in request.url.path:
            return httpx.Response(200, json={"properties": {"path": "team2/runs"}})
        return httpx.Response(
            200,
            json={
                "properties": {
                    "storageStore": {
                        "kind": "AzureStorageBlob",
                        "storageAccountId": "/subscriptions/"
                        + CONFIG.subscription_id
                        + "/resourceGroups/rg-lab/providers/Microsoft.Storage"
                        "/storageAccounts/labstore",
                    }
                }
            },
        )

    with pytest.raises(ValueError, match="container"):
        storage.resolve_location(CONFIG, lambda: "offline-token", httpx.MockTransport(server))
    assert len(calls) == 2
