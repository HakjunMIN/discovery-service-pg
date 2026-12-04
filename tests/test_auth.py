import json
from pathlib import Path

import pytest
from azure.core.credentials import AccessToken
from azure.core.exceptions import ClientAuthenticationError
from azure.identity._credentials import azure_cli
from test_config import write_config

from postech_lab import auth, config


def test_discovery_sdk_requests_resource_not_delegated_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def run_command(arguments: list[str], timeout: int) -> str:
        resource = arguments[arguments.index("--resource") + 1]
        if resource != "https://discovery.azure.com":
            raise ClientAuthenticationError("AADSTS500011: incorrect resource")
        return json.dumps({"accessToken": "test-token", "expires_on": 2000000000})

    monkeypatch.setattr(azure_cli, "_run_command", run_command)
    loaded = config.load_config(write_config(tmp_path))
    assert auth.token_provider(loaded, "discovery")() == "test-token"


def test_auth_failure_never_falls_back_to_other_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    requested: list[str] = []

    class Unavailable:
        def __init__(self, *, tenant_id: str) -> None:
            requested.append(tenant_id)

        def get_token(self, scope: str) -> AccessToken:
            raise ClientAuthenticationError("Bearer very-secret-token")

    monkeypatch.setattr(auth, "AzureCliCredential", Unavailable)
    provider = auth.token_provider(config.load_config(write_config(tmp_path)), "discovery")
    with pytest.raises(auth.AuthenticationError, match="az login"):
        provider()
    assert requested == ["11111111-1111-1111-1111-111111111111"]


def test_logs_redact_tokens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    class Unavailable:
        def __init__(self, *, tenant_id: str) -> None:
            pass

        def get_token(self, scope: str) -> AccessToken:
            raise ClientAuthenticationError("Bearer very-secret-token")

    monkeypatch.setattr(auth, "AzureCliCredential", Unavailable)
    with pytest.raises(auth.AuthenticationError) as error:
        auth.token_provider(config.load_config(write_config(tmp_path)), "discovery")()
    assert "very-secret-token" not in str(error.value)
    assert "very-secret-token" not in caplog.text
