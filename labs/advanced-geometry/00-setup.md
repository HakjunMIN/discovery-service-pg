# 0. 준비: Copilot에서 Discovery 에이전트에 연결하기

**목표:** VS Code Copilot이 `postechDiscovery` 도구로 계산기하 에이전트 세 개를 실제로 조회하고, 내 대화를 하나 만든다.

## 0-1. 실습 폴더와 로그인

도구 설치(VS Code, GitHub Copilot, Azure CLI, uv)와 폴더 준비는 [저장소 README](../../README.md#연결-준비)와 같다.

```bash
uv venv --python 3.12
uv pip sync --python .venv requirements.lock
uv pip install --python .venv --no-deps -e .
```

진행자가 준 **고급과정 설정**을 `.local/workshop.toml`로 저장한다. 형식은 [geometry.example.toml](../../config/geometry.example.toml)과 같다.
`project = "waterdemo"`, `knowledge_base_name = "geometry-notes"`, `allow_writes = true`인지 확인한다.
`allow_writes = true`는 에이전트에게 질문을 보낼 수 있다는 뜻이다. 보낼 때마다 승인을 받는 규칙은 그대로다.

```bash
az login --tenant "<진행자가-안내한-tenant-id>"
az account set --subscription "<실습-구독-ID>"
uv run --no-sync python -m postech_lab setup --config .local/workshop.toml
uv run --no-sync python -m postech_lab doctor --config .local/workshop.toml --agent GeometryRunnerAgent --json
```

`doctor`는 읽기만 한다. **통과:** 종료 코드 0, 출력의 `data.agent`가
`{"name": "GeometryRunnerAgent", "provisioningState": "Succeeded"}`이고 `data.compute`에 `cpuv5`가 보인다.
실패하면 `checks.errors`에 실패한 조회 이름(GetProject·GetAgent·GetComputeUsage)과 오류가 나온다.
403이면 진행자에게 계정과 프로젝트 권한을 확인받는다.

## 0-2. Copilot에서 에이전트 확인(읽기 전용)

VS Code Copilot Chat을 **Agent** 모드로 열고, **Chat: Open Customizations → MCP Servers**에서 `postechDiscovery`가 실행 중인지 확인한다.

> `postechDiscovery`로 프로젝트의 에이전트 중 이름이 Geometry로 시작하는 세 개를 조회하고, 각각 연결된 도구와 지식베이스를 표로 보여 줘. 아무것도 만들거나 실행하지 마.

**통과:** 도구 호출 내역에 `ListAgents` 또는 `GetAgent`가 있고, 표가 아래와 같다.

| 에이전트 | 도구 | 지식베이스 |
|---|---|---|
| GeometryLibrarianAgent | (기본 도구만) | geometry-notes |
| GeometryRunnerAgent | geometry-search-cpu | 없음 |
| GeometryCriticAgent | (기본 도구만) | geometry-notes |

도구 호출 없이 답했다면 Copilot이 지어낸 답이다. 다시 요청한다.

## 0-3. 내 대화 만들기(쓰기, 비용 없음)

`<내ID>`는 영문·숫자만 쓴다(예: 학번 끝 4자리 `s1234`). 개인 정보는 넣지 않는다.

> `postechDiscovery`의 CreateConversation으로 investigation `geo-workshop`에 표시 이름 `geo-<내ID>`인 대화를 하나 만들어 줘. 만들기 전에 무엇을 만드는지 보여 주고 내 승인을 받아. 만든 뒤 대화 이름(GUID 형식)을 알려 줘.

Copilot이 승인을 요청하면 investigation·표시 이름을 확인하고 승인한다. 받은 **대화 이름(GUID)**을 메모해 둔다.
이후 모든 단계에서 `<대화>`는 이 값이다. 같은 표시 이름으로 두 번 만들지 않는다.

`geo-workshop`이 없다는 오류가 나면 진행자에게 알린다. 학생이 investigation을 새로 만들지 않는다.

## 0-4. Workbench에서 같은 대화 찾기

[waterdemo 실습](../waterdemo/README.md#연결-확인-내-계정으로-로그인하기)의 순서로 Discovery Studio → `waterdemo` → **Open in workbench**를 연다.
Workbench에서 investigation `geo-workshop`과 내 대화 `geo-<내ID>`가 보이는지 확인한다.
2단계 이후 Runner가 공유한 결과 파일(`ratio_vs_n.png` 등)도 이 대화에서 연다.
