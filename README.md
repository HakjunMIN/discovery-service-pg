# GitHub Copilot + Azure Discovery 연구 실습

**GitHub Copilot**으로 실험 근거를 검토하고 **Microsoft Discovery**에서 문헌 검색·실험 설계·시뮬레이션을 진행함.
처음에는 참여 방식에 맞는 안내 하나를 선택함.

- Azure 계정 없이 연습하려면 [고급실습 2의 경로 A](labs/advanced-textile/README.md#실습-가이드)에서 예시 수치로 계산 결과를 판정함.
- Workbench에서 진행한다면 [브라우저 실습](#브라우저-실습)에서 과정을 선택함. 아래 PC 환경 설정은 건너뜀.
- 팀 설정 파일을 받았다면 [연결 준비](#연결-준비)를 마친 뒤 [3시간 소재 실습](#팀별-환경-준비-후-3시간-소재-실습-순서)을 진행함.

## 브라우저 실습

| 과정 | 연구 질문 | 결과물 |
|---|---|---|
| [입문: 물 216분자](labs/waterdemo/README.md) | 계산 입력과 실제 실행을 어떻게 확인할까? | 원시 로그와 그래프 |
| [고급실습 1: 계산기하](labs/advanced-geometry/README.md) | 삼각분할의 반례를 찾을 수 있을까? | 사전등록·반례 탐색·증명 검토 |
| [고급실습 2: PFAS-Free 섬유 가공제](labs/advanced-textile/README.md) | 불소계 없이 세탁 후에도 발수를 유지할 조건을 어떻게 찾을까? | 지식 그래프 근거표·DOE/BO 설계·LAMMPS 접촉각·통계 검증, [시연 영상 16분 28초](labs/advanced-textile/README.md#시연-영상) |
| [고급실습 3: 에폭시 접착제의 다음 실험 고르기](labs/advanced-polymer/README.md) | 16개 배합의 결과만 알 때 잘 붙으면서 덜 뻣뻣한 조건을 어떻게 고를까? | DOE·BO 비교, 실측 검산, 3D 분자 궤적, [시연 영상 7분 42초](labs/advanced-polymer/README.md#시연-영상) |
| [고급실습 4: 아크릴 필름의 고분자 구조 설계하기](labs/advanced-acrylic/README.md) | 곁가지와 조성을 바꿔 목표 유리전이온도에 가까운 후보를 어떻게 고를까? | 문헌·특허 근거표, 3D 분자 궤적, DOE·BO 탐색기, [시연 영상 11분 20초](labs/advanced-acrylic/README.md#시연-영상) |

Edge에서 [Discovery Studio](https://studio.discovery.microsoft.com/) → Projects → 해당 프로젝트의 ⋯ → Open in workbench로 시작함.
개인 Entra 인증과 Workbench의 GitHub Copilot 인증은 별개임.
고급실습 1은 가운데 Discovery Session에서 연구하고 오른쪽 GitHub Copilot Chat에서 검토함.

고급실습 2를 직접 수행할 때는 [진행자에게 받을 값](labs/advanced-textile/README.md#역할과-진행자에게-받을-값)을 먼저 채움.
[Workbench의 GitHub Copilot](labs/advanced-textile/README.md#0-workbench와-github-copilot-준비)에서 문헌 조사부터 통계 검증까지 진행하고,
검토한 근거와 결정만 공유 세션에 남김. 계산은 작업마다 미리보기를 확인하고 승인한 것만 Discovery Supercomputer에서 실행함.

## 팀별 환경 준비 후: 3시간 소재 실습 순서

| 실습 | 산출물 | 시간 |
|---|---|---|
| [00 연결](labs/00-connect/README.md) | 개인 인증·실제 서비스 응답 | 15분 |
| [01 근거 검색](labs/01-evidence/README.md) | Bookshelf citation을 보존한 근거 표 | 25분 |
| [02 실험 설계](labs/02-plan/README.md) | 공통 restart·동일 물리 시간의 두 조건 | 25분 |
| [03 계산·검토](labs/03-compute/README.md) | 실제 LAMMPS 로그·수치 판정·그림 | 65분 |
| [04 에이전트 협업](labs/04-engine/README.md) | 서버 Task·실제 공유 asset·독립 검증 | 40분 |
| 결과 공유 | 한계와 다음 연구 질문 | 10분 |

팀별 소재 실습에서는 진행자가 제공한 팀 설정, 실제 공통 restart와 `initial-state.json`,
실제 업로드 URI와 hash를 포함한 `engine-inputs.json`을 사용함.
예시 설정이나 candidate preset만으로는 실환경 검증을 대신할 수 없음.

## 연결 준비

팀별 소재 실습용 설정임. 조직별로 프로젝트, 데이터, 권한을 분리함.
기관명이나 계정 정보를 공통 실습 자료에 넣지 않고 실제 환경값은 `.local/`에서 관리함.

필요한 도구: VS Code, Git, GitHub Copilot 이용 권한, Azure CLI, [uv][uv-install].
Python과 가상환경은 uv가 관리함. Python을 직접 설치하거나 가상환경을 활성화할 필요 없음.
GitHub 로그인과 Azure 로그인은 별개임. 진행자의 토큰·Storage key는 사용하지 않음.

1. 이 저장소를 로컬로 받아 VS Code에서 엶.
2. 진행자가 제공한 팀 설정을 `.local/workshop.toml`에 저장함. 예시 설정 파일을 그대로 사용하지 않음.
3. `uv`가 이미 설치되어 있다면 [개인 환경 설정](#개인-환경-설정)으로 이동함.

### uv 설치

macOS/Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows PowerShell:

```powershell
winget install --id=astral-sh.uv -e
```

### 개인 환경 설정

설치 후 터미널을 다시 열고 저장소 루트에서 실행함. 두 운영체제의 명령은 같음.
`<진행자가-안내한-tenant-id>` 부분 전체를 배정된 테넌트 ID로 바꿔 개인 Azure 계정으로 로그인함.

```bash
uv venv --python 3.12
uv pip sync --python .venv requirements.lock
uv pip install --python .venv --no-deps -e .
az login --tenant <진행자가-안내한-tenant-id>
uv run --no-sync python -m discovery_lab setup --config .local/workshop.toml
```

`uv venv`는 처음 한 번만 실행함. Python 3.12와 `requirements.lock`에 고정된 패키지 버전을 사용함.
패키지 원본은 각자의 환경 설정을 따르며 진행자의 사내 패키지 피드 주소나 인증은 필요 없음.
CLI와 MCP는 `uv run --no-sync`로 실행하므로 시작할 때 의존성을 변경하지 않음.
의존성이 바뀌면 위의 두 `uv pip` 명령을 순서대로 다시 실행함. `sync`가 실습 패키지도 제거할 수 있어 `install`까지 실행해야 함.

`setup`은 저장소 루트에 `.mcp.json`을 생성함. 이 파일은 Copilot이 실습 도구를 호출할 때 사용할
uv 실행 파일과 프로젝트의 절대 경로를 `mcpServers` 형식으로 지정함. 토큰을 저장하거나 전역 Copilot 설정,
기존 다른 MCP 서버를 변경하지 않음. 이전 Local harness에서는 [VS Code 호환 설정 안내][mcp-config]의 guided setup을 따름.

새 환경의 MCP 서버 이름은 `discoveryLab`임. 기존 `uv run --no-sync python -m postech_lab` 명령도 계속 지원함.
`setup`은 경로와 실행 설정이 일치하는 기존 `postechDiscovery`를 그대로 사용함. 이 경우 아래 요청에도 기존 이름을 사용함.
두 이름이 함께 있거나 설정이 다르면 파일을 덮어쓰지 않고 중단함. [연결 실습의 해결 방법](labs/00-connect/README.md#막혔을-때)을 따름.

## Copilot에서 연결하기

VS Code의 Copilot 채팅에서 **Chat: Open Customizations → MCP Servers**를 열고
`discoveryLab` 서버와 신뢰 요청을 확인함. 조직 정책에서 MCP 사용을 허용해야 함.
전체 도구 자동 승인은 사용하지 않음.

첫 요청:

> discoveryLab 도구로 내게 지정된 프로젝트와 현재 계산 사용량을 보여줘.
> 실제 서비스 응답을 사용하고, 리소스를 만들거나 계산을 시작하지 마.

도구 호출 내역에서 `GetProject`, `GetComputeUsage`의 응답을 확인함.
모델이 도구 호출 없이 답변만 생성했다면 연결을 확인한 것이 아님.
읽기 전용 설정에서는 생성·실행 도구가 표시되지 않음.

전체 연결 점검:

```bash
uv run --no-sync python -m discovery_lab doctor --config .local/workshop.toml
```

**통과 조건:** `doctor`에서 프로젝트·에이전트 목록·사용량 조회가 모두 성공하고 Copilot의 실제 호출 내역이 확인됨.
[00 연결](labs/00-connect/README.md)에서 제출 항목을 확인한 뒤 진행자가 색인 완료를 알리면 [01 근거 검색](labs/01-evidence/README.md)으로 이동함.

인증 오류가 나면 개인 Azure 로그인을 확인함. HTTP 403은 지정 프로젝트·도구·저장소 권한을,
HTTP 500은 서비스 상태를 진행자에게 확인받음.

## 실행 위치와 비용

| 역할 | 실행 위치 |
|---|---|
| 질문·코드 작성·결과 설명 | 학생의 GitHub Copilot |
| 자료 검색, 연구 에이전트, Discovery Engine | 진행자의 Azure Discovery |
| LAMMPS 계산 | Discovery 수퍼컴퓨터 VM |
| 입력 관리·수치 판정·그림 | 학생 PC의 uv 관리 환경 |

팀별 소재 실습에서 로컬 Python 명령은 모두 uv로 실행함. Discovery VM 내부의 컨테이너는 기존 Python으로
worker를 실행하며, VM에 uv를 설치하거나 실습 중 의존성을 다운로드하지 않음.

조직별 Copilot 이용 조건과 Azure 사용료는 별도임.
클라이언트의 도구 목록·확인 입력은 편의 장치임.
실제 격리는 Entra 프로젝트 역할과 Blob 데이터 권한으로 적용함.

<details>
<summary>코드를 수정하는 경우에만 실행: 개발용 의존성 설치와 검증</summary>

```bash
uv pip install --python .venv --constraint requirements.lock -e ".[dev]"
uv run --no-sync pytest -q
uv run --no-sync ruff check src tests tools scripts
uv run --no-sync ruff format --check src tests tools scripts
uv run --no-sync mypy src
```

</details>

## 공식 Discovery 자산 기반

초급 분자동역학(MD) 과제는 [Chemistry and Materials 스타터킷](vendor/discovery/starter-kits/chemistry-and-materials/kit.json)의
LAMMPS timestep 비교 예제를 기반으로 함. `bookshelf-researcher`, `lammps`, `stat-agent`의 검토 원칙을 선별해 재사용함.
공식 **근거 비교 대시보드**와 선택형 **연구 보고서 작성** 스킬도 포함함. 대규모 계산이나 전체 카탈로그 배포를 자동 실행하지 않음.

- [재사용 범위·공식 예제와의 차이·진행자 명령](docs/instructor/catalog-reuse.md)
- [고정된 출처와 파일 hash](config/discovery-catalog.lock.json)

## 진행자 참고 자료

- [진행자 비용·배포 승인](docs/instructor/costs.md)
- [진행자 사전 준비](docs/instructor/setup.md)
- [운영·수동 정리 인계](docs/instructor/runbook.md)
- [참가자 권한과 격리 확인](docs/instructor/access.md)
- [결과 보관 후 리소스 정리](docs/instructor/cleanup.md)
- [Bookshelf·에이전트·Engine 서비스 계약](docs/instructor/service-contracts.md)
- [인덱싱할 원본 교육 자료와 출처](scenarios/materials-md/knowledge/README.md)

[mcp-config]: https://code.visualstudio.com/docs/agents/reference/mcp-configuration
[uv-install]: https://docs.astral.sh/uv/getting-started/installation/
