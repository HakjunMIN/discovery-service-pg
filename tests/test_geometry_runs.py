import json
import subprocess
import sys
from dataclasses import asdict

import httpx
import pytest
from test_runs import CONFIG, OPERATION, response

from postech_lab import cli, discovery, geometry_runs

SPEC = {
    "format_version": 1,
    "seed": 3,
    "time_budget_seconds": 60,
    "claims": {"dt_ratio_max": 1.5, "greedy_ratio_max": 1.5},
    "families": [{"name": "pushed", "sizes": [8, 32], "trials": 1, "radius": 10**9, "push": 1e-4}],
}


def test_geometry_command_is_the_only_extra_allowed_command():
    payload = discovery.build_payload(
        CONFIG, "11111111-2222-3333-4444-555555555555", "x", discovery.GEOMETRY_COMMAND
    )
    assert payload["command"] == discovery.GEOMETRY_COMMAND
    assert payload["infraOverrides"]["cpu"] == "2"
    with pytest.raises(ValueError):
        discovery.build_payload(CONFIG, "11111111-2222-3333-4444-555555555555", "x", "sh")


@pytest.mark.parametrize("tamper", [False, True])
def test_offline_submit_fetch_recomputes_every_witness(tmp_path, tamper):
    """Offline fakes run the real worker locally; never evidence of a Discovery run."""
    destination = tmp_path / "geo-run"
    remote = tmp_path / "remote"

    def upload(config, source, *, request_id):
        assert sorted(p.name for p in source.iterdir()) == ["geometry.py", "search.json"]
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(source / "geometry.py"),
                "--input",
                str(source),
                "--output",
                str(remote),
            ],
            check=True,
            capture_output=True,
        )
        if tamper:
            results = json.loads((remote / "results.json").read_text())
            results["claims"]["C1"]["witness"]["dt_ratio"] = 9.0
            (remote / "results.json").write_text(json.dumps(results))
        return discovery.asset_uri(config, request_id, "inputs")

    posted = []

    def server(request):
        if request.method == "POST":
            posted.append(json.loads(request.content))
        return httpx.Response(200, json=response("Succeeded"))

    def download(config, receipt, target):
        target.mkdir()
        for path in remote.iterdir():
            (target / path.name).write_bytes(path.read_bytes())
        return list(target.iterdir())

    with discovery.DiscoveryClient(
        CONFIG, lambda: "offline-token", httpx.MockTransport(server)
    ) as client:
        receipt = geometry_runs.execute(CONFIG, SPEC, destination, client=client, upload=upload)
        outcome = geometry_runs.collect(
            CONFIG, receipt, destination, client=client, download=download
        )
    assert receipt.operation_id == OPERATION
    assert posted[0]["command"] == discovery.GEOMETRY_COMMAND
    assert json.loads((destination / "request.json").read_text())["state"] == "accepted"
    assert outcome["verified"] is not tamper
    assert outcome["claims"]["C1"] == "refuted"
    assert (destination / "verification.json").is_file()


def test_cli_geometry_preview_and_offline_verify(
    tmp_path, monkeypatch, capsys, service_config_factory
):
    config_path = tmp_path / "team.toml"
    config_path.write_text(
        "\n".join(
            f"{key} = {json.dumps(value)}"
            for key, value in asdict(service_config_factory()).items()
        ),
        encoding="utf-8",
    )
    spec_path = tmp_path / "search.json"
    spec_path.write_text(json.dumps(SPEC), encoding="utf-8")
    monkeypatch.setattr(
        httpx.Client, "send", lambda *a, **k: pytest.fail("preview must not use the network")
    )
    code = cli.main(["geometry", "run", "--config", str(config_path), "--spec", str(spec_path)])
    output = capsys.readouterr()
    assert (code, "실행하지 않음" in output.out) == (0, True), output.err
    bundle = tmp_path / "bundle"
    out = tmp_path / "out"
    assert (
        cli.main(
            [
                "geometry",
                "plan",
                "--config",
                str(config_path),
                "--spec",
                str(spec_path),
                "--output",
                str(bundle),
            ]
        )
        == 0
    )
    subprocess.run(
        [
            sys.executable,
            "-I",
            str(bundle / "geometry.py"),
            "--input",
            str(bundle),
            "--output",
            str(out),
        ],
        check=True,
        capture_output=True,
    )
    assert cli.main(["geometry", "verify", "--spec", str(spec_path), "--results", str(out)]) == 0
