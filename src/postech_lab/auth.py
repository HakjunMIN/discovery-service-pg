from collections.abc import Callable
from typing import Literal

from azure.core.exceptions import ClientAuthenticationError
from azure.identity import AzureCliCredential

from .contracts import DeploymentPlan, WorkshopConfig


class AuthenticationError(RuntimeError):
    pass


def token_provider(
    config: WorkshopConfig | DeploymentPlan,
    audience: Literal["discovery", "arm", "storage", "foundry"],
) -> Callable[[], str]:
    scopes = {
        "discovery": "https://discovery.azure.com/.default",
        "arm": "https://management.azure.com/.default",
        "storage": "https://storage.azure.com/.default",
        "foundry": "https://ai.azure.com/.default",
    }
    credential = AzureCliCredential(tenant_id=config.tenant_id)

    def acquire() -> str:
        try:
            token = credential.get_token(scopes[audience]).token
            if not isinstance(token, str) or not token:
                raise AuthenticationError("Azure 인증 응답에 토큰이 없습니다.")
            return token
        except ClientAuthenticationError:
            raise AuthenticationError(
                f"Azure 인증 실패: az login --tenant {config.tenant_id} 실행 후 다시 시도하세요. "
                "다른 계정으로 자동 전환하지 않았습니다."
            ) from None

    return acquire
