# GitHub Copilot + Azure Discovery 연구 실습

문헌과 실측 자료를 바탕으로 실험 조건을 정하고, **Microsoft Discovery**에서 계산한 결과를 원시 로그와 대조함.
**GitHub Copilot**으로 근거를 정리하고 수치를 검산한 뒤, 다음에 검증할 가설이나 실험 후보를 제안함.

**모든 실습에 Azure가 필수임.** 진행자에게 프로젝트 이름을 받고, 본인의 Microsoft Entra 계정으로 해당 Discovery 프로젝트에 접근할 수 있는지 확인함.

- 처음이라면 [Workbench에서 연구하기](#workbench에서-연구하기)를 따라 물 216분자 계산부터 시작함. 입문·고급실습은 PC에 개발 환경을 설치할 필요가 없음.
- 팀 설정 파일을 받았다면 [연결 준비](#연결-준비)를 마친 뒤 [팀별 3시간 분자동역학 실습](#팀별-3시간-분자동역학-실습)을 진행함.

## 실습 과정 한눈에 보기

| 과정                                                                                | 연구 질문                                                                              | 결과물                                             | 실행 환경·준비물                         | 소요 시간     |
|-------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|----------------------------------------------------|------------------------------------------|---------------|
| [입문: 물 216분자](labs/waterdemo/README.md)                                        | 계획한 조건으로 계산이 한 번만 실행됐는지 어떻게 확인할까?                             | 실행 기록, 온도·총에너지 그래프                    | Edge의 Workbench                         | 약 15분       |
| [고급실습 1: 계산기하](labs/advanced-geometry/README.md)                            | 볼록다각형의 Delaunay 삼각분할에서 경계와 대각선의 길이 합은 최솟값에 얼마나 가까울까? | 가설 사전등록, 반례 탐색·증명 검토 결과            | Workbench와 내장 터미널                  | 약 3시간 30분 |
| [고급실습 2: PFAS-Free 섬유 발수 가공제 후보 발굴](labs/advanced-textile/README.md) | 불소계 없이 세탁 10회 후에도 발수를 유지하려면 어떤 조건부터 시험할까?                 | 문헌 근거표, 초기 실험 12회 설계, 접촉각 계산 검토 | Workbench, 계산기 또는 스프레드시트      | 진행자 확인   |
| [고급실습 3: 에폭시 접착제의 다음 실험 고르기](labs/advanced-polymer/README.md)     | 배합 16개의 결과로 접착력이 높고 덜 뻣뻣한 후보 6개를 어떻게 고를까?                   | 두 선택 방법의 성과 비교, 실측 검산표              | Workbench, ZIP, 스프레드시트             | 진행자 확인   |
| [고급실습 4: 아크릴 필름의 고분자 구조 설계하기](labs/advanced-acrylic/README.md)   | 유리전이온도를 45 °C에 맞추려면 곁가지와 조성 중 무엇을 바꿀까?                        | 구조·조성 비교표, 실측 후보 2개                    | Workbench, ZIP, 계산기 또는 스프레드시트 | 진행자 확인   |
| [팀별 소재: 256원자 모델](#팀별-3시간-분자동역학-실습)                              | 계산 시간 간격을 바꾸면 에너지 오차와 실행시간이 어떻게 달라질까?                      | 원시 로그, 오차 그래프, 독립 검증 보고서           | 로컬 VS Code, 팀 설정 파일               | 설치 후 3시간 |

고급실습 1은 입문 또는 팀별 실습 00~03을 마친 뒤 진행함.
고급실습 2·3·4의 시연 영상은 대기 시간을 포함한 전체 실습 길이를 보여 주지 않음.

## 고급실습 2~4 예습과 검산

각 가이드의 **경로 A**는 제공 자료로 판정 기준을 익히고 수치를 검산하는 보조 활동임.
Azure 실습을 대신하지 않으며, 예시와 본인이 직접 실행한 결과를 구분해 기록함.

- [섬유 발수 가공제](labs/advanced-textile/README.md#실습-가이드): 계산값을 보기 전에 판정 기준을 적음. 가상 표면의 접촉각만으로 세탁 내구성이나 PFAS 불검출을 판단하지 않음.
- [에폭시 접착제](labs/advanced-polymer/README.md#진행-경로-고르기): `start.csv`만 먼저 엶. 실험계획법(DOE)으로 6개를 한 번에 고르고, 베이지안 최적화(BO)로 3개씩 두 번 고른 결과와 비교함.
- [아크릴 필름](labs/advanced-acrylic/README.md#실습-가이드): `evidence.html`에서 논문·특허의 근거를 찾음. 온도 예측값을 보기 전에 곁가지가 짧아지면 어떤 변화가 생길지 가설을 적음.

## Workbench에서 연구하기

1. Microsoft Edge 프로필과 [Discovery Studio](https://studio.discovery.microsoft.com/)에 같은 실습용 Entra 계정으로 로그인함.
2. **Projects**에서 배정된 프로젝트 행의 **⋯ → Open in workbench**를 선택함. 프로젝트 이름을 눌러 여는 웹 편집기와 다름.
3. 고급실습은 오른쪽 **GitHub Copilot Chat**에서 본인 GitHub 계정으로 별도 로그인함. 입문은 가운데 **Discovery Session**에서 진행함.

| 과정·시작 위치                                                                           | 가운데 Discovery 세션                                                                            | 오른쪽 GitHub Copilot Chat                                                                                                         |
|------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------|
| [입문](labs/waterdemo/README.md#a-브라우저에서-waterdemo-열기)                           | 기존 `LammpsWaterAgent`의 답변을 받고 Project data에서 계획 메모를 직접 열어 본 뒤 계산 1회 승인 | 필요할 때 진행 상황만 확인                                                                                                         |
| [고급실습 1](labs/advanced-geometry/00-setup.md)                                         | 문헌 검색부터 반례 탐색·증명 검토까지 에이전트에게 요청                                          | 논문 카드 정리와 독립 검산. Discovery 도구 호출은 끔                                                                               |
| [고급실습 2 · 경로 B](labs/advanced-textile/README.md#0-workbench와-github-copilot-준비) | 공유 세션에 검토한 결정과 근거를 기록                                                            | [진행자에게 받을 값](labs/advanced-textile/README.md#역할과-진행자에게-받을-값)을 확인하고 문헌 조사·실험 설계·계산·통계 검증 진행 |
| [고급실습 3 · 경로 B·C](labs/advanced-polymer/README.md#0-workbench와-개인-copilot-준비) | 경로 C에서만 `bo-doe` 에이전트에 추천 요청. 공유 세션에는 승인한 연구노트만 게시                 | 경로 B는 저장된 추천을 검산함. 경로 C는 검산 후 승인받은 분자동역학 계산도 요청함                                                  |
| [고급실습 4 · 경로 B](labs/advanced-acrylic/README.md#0-workbench-준비)                  | 공유 세션에 검토한 결론만 기록                                                                   | 구조 가설 수립, 계산 입력 검토, 조성 탐색과 후보 비교                                                                              |

## 시연 영상 및 실습 자료

고급실습 2는 [가이드의 기록표](labs/advanced-textile/README.md#실습-가이드)를 복사해 사용함.
고급실습 3·4는 아래 ZIP을 내려받아 압축을 모두 풂. GitHub에서 파일 화면이 열리면 `Download raw file`을 선택함.

- [고급실습 3: 배합 표와 3D 뷰어](labs/advanced-polymer/epoxy-evidence.zip) · [파일별 공개 순서](labs/advanced-polymer/README.md#실습-파일)
- [고급실습 4: 문헌·특허 근거표와 3D 뷰어](labs/advanced-acrylic/acrylic-evidence.zip) · [자료 사용법](labs/advanced-acrylic/README.md#실습-가이드)

<details>
<summary>시연 영상 보기: 고급실습 3·4는 후보를 직접 고르고 검산한 뒤 열기</summary>

- [고급실습 2: 섬유 발수 가공제, 16분 28초](labs/advanced-textile/README.md#시연-영상)
- [고급실습 3: 에폭시 접착제, 7분 42초](labs/advanced-polymer/README.md#시연-영상)
- [고급실습 4: 아크릴 필름, 11분 20초](labs/advanced-acrylic/README.md#시연-영상)

</details>

## 팀별 3시간 분자동역학 실습

로컬 VS Code에서 GitHub Copilot과 실습 명령으로 Azure Discovery에 연결함. [연결 준비](#연결-준비)를 먼저 마침.
분자동역학(MD) 프로그램 LAMMPS로 같은 초기 상태에서 같은 물리 시간 동안 계산하되, 한 단계의 시간 간격만 바꿔 비교함.

**입문의 물 216분자와 다른 실험임.** 교육용 256원자 Lennard-Jones 모델을 사용함.
두 실습의 입력 파일을 섞지 않으며, 이 모델의 결과를 실제 소재 물성으로 해석하지 않음.

| 실습                                         | 할 일과 산출물                                                           | 시간 |
|----------------------------------------------|--------------------------------------------------------------------------|------|
| [00 연결](labs/00-connect/README.md)         | 개인 계정으로 팀 프로젝트와 사용량을 조회하고 실제 응답 확인             | 15분 |
| [01 근거 검색](labs/01-evidence/README.md)   | 문헌 검색 서비스인 Bookshelf에서 출처와 인용을 보존한 근거표 작성        | 25분 |
| [02 실험 설계](labs/02-plan/README.md)       | 동일한 초기 상태 파일(restart)로 두 조건의 계산 계획 작성                | 25분 |
| [03 계산·검토](labs/03-compute/README.md)    | 원시 로그와 지표 표로 에너지 오차·실행시간 비교, 에너지·온도 그래프 검토 | 65분 |
| [04 에이전트 협업](labs/04-engine/README.md) | Discovery Engine의 작업(Task)과 공유 결과물(asset)을 확인하고 독립 검증  | 40분 |
| 결과 공유                                    | 결론의 한계와 다음 연구 질문 발표                                        | 10분 |

02단계 전에는 진행자에게 `.local/initial-state.json`과 실제 restart 파일을 받음.
04단계는 진행자가 배포와 실행 환경을 확인하고 실제 업로드 주소(URI)와 해시가 담긴 `.local/engine-inputs.json`을 제공한 뒤 진행함.
예시 설정이나 임의로 만든 파일로 대체하지 않음.

## 연결 준비

팀별 3시간 실습에만 필요한 로컬 설정임. Workbench에서 진행하는 입문·고급실습은 이 절을 건너뜀.

<details>
<summary>로컬 환경 설치 및 연결: VS Code, uv, Azure 로그인, Copilot 도구 설정</summary>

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
의존성이 바뀌면 위의 두 `uv pip` 명령을 순서대로 다시 실행함. `sync`가 실습 패키지도 제거할 수 있어 `install`까지 실행해야 함.

Copilot은 MCP라는 연결 규약으로 실습 도구를 호출함. 실습 명령과 MCP 서버는 `uv run --no-sync`로 실행하므로 시작할 때 의존성을 변경하지 않음.
`setup`은 저장소 루트에 `.mcp.json`을 생성함. 이 파일은 uv 실행 파일과 프로젝트의 절대 경로를
`mcpServers` 형식으로 지정함. 토큰을 저장하거나 전역 Copilot 설정,
기존 다른 MCP 서버를 변경하지 않음. 이전 Local harness에서는 [VS Code 호환 설정 안내][mcp-config]의 guided setup을 따름.

새 환경의 MCP 서버 이름은 `discoveryLab`임. 기존 `uv run --no-sync python -m postech_lab` 명령도 계속 지원함.
`setup`은 경로와 실행 설정이 일치하는 기존 `postechDiscovery`를 그대로 사용함. 이 경우 아래 요청에도 기존 이름을 사용함.
두 이름이 함께 있거나 설정이 다르면 파일을 덮어쓰지 않고 중단함. [연결 실습의 해결 방법](labs/00-connect/README.md#막혔을-때)을 따름.

### Copilot에서 연결하기

VS Code의 Copilot 채팅에서 **Chat: Open Customizations → MCP Servers**를 열고
`discoveryLab` 서버와 신뢰 요청을 확인함. 조직 정책에서 MCP 사용을 허용해야 함.
전체 도구 자동 승인은 사용하지 않음.

첫 요청:

> discoveryLab 도구로 내게 지정된 프로젝트와 현재 계산 사용량을 보여줘.
> 실제 서비스 응답을 사용하고, 리소스를 만들거나 계산을 시작하지 마.

도구 호출 내역에서 `GetProject`, `GetComputeUsage`의 응답을 확인함.
모델이 도구 호출 없이 답변만 생성했다면 연결을 확인한 것이 아님.
읽기 전용 설정에서는 생성·검색·실행 도구가 표시되지 않음.

전체 연결 점검:

```bash
uv run --no-sync python -m discovery_lab doctor --config .local/workshop.toml
```

**통과 조건:** `doctor`에서 프로젝트·에이전트 목록·사용량 조회가 모두 성공하고 Copilot의 실제 호출 내역이 확인됨.
[00 연결](labs/00-connect/README.md)에서 제출 항목을 확인한 뒤 진행자가 색인 완료를 알리면 [01 근거 검색](labs/01-evidence/README.md)으로 이동함.

인증 오류가 나면 개인 Azure 로그인을 확인함. HTTP 403은 지정 프로젝트·도구·저장소 권한을,
HTTP 500은 서비스 상태를 진행자에게 확인받음.

</details>

## 비용과 권한

GitHub Copilot 크레딧과 Azure 사용료는 별도임. 문헌 검색, 연구 에이전트, Discovery Engine, 계산과 저장에 Azure 비용이 발생할 수 있음.
원격 계산은 **Discovery Supercomputer**에만 제출함. 팀별 실습의 입력 관리·수치 검산·그래프 작성은 참가자 PC에서 진행함.

- 쓰기·검색·계산 전에 프로젝트, 도구, 입력 조건, 실행 횟수와 비용을 미리 확인함. 승인받은 작업만 한 번 실행하며 전체 도구 자동 승인은 사용하지 않음.
- 팀별 실습에서는 진행자가 제공한 `allow_writes` 설정을 유지함. 명령을 미리 본 뒤 승인받은 경우에만 `--execute`를 붙임.
- 시간 초과나 응답 유실 시 재제출하지 않음. 접수 기록과 작업 ID를 보존하고 기존 작업의 상태를 먼저 확인함.
- 승인 설정은 비용 상한이나 접근 권한을 대신하지 않음. 팀별 접근은 Entra 프로젝트 역할과 Blob 데이터 권한으로 제한함.
- 실제 환경값은 `.local/`에서 관리함. 기관명이나 계정 정보를 공통 자료에 넣지 않으며 토큰·키·비밀번호를 채팅이나 Git에 남기지 않음.

### 진행자 참고 자료

- [비용 산정과 배포 승인](docs/instructor/costs.md) · [사전 준비](docs/instructor/setup.md) · [참가자 권한과 격리 확인](docs/instructor/access.md)
- [운영과 수동 정리 인계](docs/instructor/runbook.md) · [결과 보관 후 리소스 정리](docs/instructor/cleanup.md)
- [Bookshelf·에이전트·Engine 서비스 계약](docs/instructor/service-contracts.md) · [인덱싱할 원본 교육 자료와 출처](scenarios/materials-md/knowledge/README.md)

## 공식 Discovery 자산과 개발자 안내

<details>
<summary>공식 Discovery 자산의 출처와 재사용 범위</summary>

팀별 분자동역학 과제는 [Chemistry and Materials 스타터킷](vendor/discovery/starter-kits/chemistry-and-materials/kit.json)의
LAMMPS timestep 비교 예제를 기반으로 함. `bookshelf-researcher`, `lammps`, `stat-agent`의 검토 원칙을 선별해 재사용함.
공식 **근거 비교 대시보드**와 선택형 **연구 보고서 작성** 스킬도 포함함. 대규모 계산이나 전체 카탈로그 배포를 자동 실행하지 않음.

- [재사용 범위·공식 예제와의 차이·진행자 명령](docs/instructor/catalog-reuse.md)
- [고정된 출처와 파일 해시](config/discovery-catalog.lock.json)

</details>

<details>
<summary>코드를 수정하는 경우에만 실행: 개발용 의존성 설치와 검증</summary>

[연결 준비](#연결-준비)의 로컬 환경에서 실행함. Discovery VM 내부의 컨테이너는 기존 Python으로
worker를 실행하며, VM에 uv를 설치하거나 실습 중 의존성을 다운로드하지 않음.

```bash
uv pip install --python .venv --constraint requirements.lock -e ".[dev]"
uv run --no-sync pytest -q
uv run --no-sync ruff check src tests tools scripts
uv run --no-sync ruff format --check src tests tools scripts
uv run --no-sync mypy src
```

</details>

[mcp-config]: https://code.visualstudio.com/docs/agents/reference/mcp-configuration
[uv-install]: https://docs.astral.sh/uv/getting-started/installation/
