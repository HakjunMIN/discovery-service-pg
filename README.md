# POSTECH: GitHub Copilot + Azure Discovery 실습

학생은 **VS Code의 GitHub Copilot**을 연구 인터페이스로 사용합니다.
개인 Azure 계정으로 진행자의 기존 Discovery에 연결하며, 계산·자료 검색·연구 에이전트는
Azure Discovery에서 실행합니다. 로컬에 Discovery 대체 서비스를 만들지 않습니다.

> **전체 수업 준비는 아직 완료되지 않았습니다.** 2026-12-04 강사 계정으로 00의 CLI·MCP 연결과 02~03의 실제 VM 계산·다운로드·독립 수치 검토를 확인했습니다.
> 01은 영어 설명을 병기한 자료로 복구해 전체 인덱싱 100%와 한국어 검색·실제 문서 인용 2건을 확인했습니다. API가 제공하지 않은 인용 위치는 null로 남깁니다. 04는 팀 배포 manifest 미완료와 에이전트 부재로 실행 전 중단했습니다.
> [waterdemo 실습](labs/waterdemo/README.md)은 2026-12-07 게스트 계정으로 브라우저(Studio → Workbench)에서 대화·연구 메모 저장·물 216분자 계산(①②③)까지 통과했습니다. 단, 그 게스트는 넓은 역할을 가졌고 모든 프로젝트·세션이 보여 **게스트 격리는 미충족**입니다. 실제 결과와 차단 조건은 [진행자 리허설 기록](docs/instructor/runbook.md)을 따릅니다.

## 팀별 환경 준비 후: 3시간 소재 실습 순서

| 실습 | 산출물 | 시간 |
|---|---|---|
| [00 연결](labs/00-connect/README.md) | 개인 인증·실제 서비스 응답 | 15분 |
| [01 근거 검색](labs/01-evidence/README.md) | Bookshelf citation을 보존한 근거 표 | 25분 |
| [02 실험 설계](labs/02-plan/README.md) | 공통 restart·동일 물리 시간의 두 조건 | 25분 |
| [03 계산·검토](labs/03-compute/README.md) | 실제 LAMMPS 로그·수치 판정·그림 | 65분 |
| [04 에이전트 협업](labs/04-engine/README.md) | 서버 Task·실제 공유 asset·독립 검증 | 40분 |
| 결과 공유 | 한계와 다음 연구 질문 | 10분 |

별도 **고급과정**: [계산기하 연구를 Discovery에서](labs/advanced-geometry/README.md)(Librarian 추측 정리 → Runner의 Supercomputer 반례 탐색 → Copilot 독립 재검증 → Critic 증명 검토), 약 2시간 30분.

학생은 진행자가 제공한 팀 설정, 실제 공통 restart와 `initial-state.json`,
실제 업로드 URI와 hash를 포함한 `engine-inputs.json`을 사용합니다.
예시 설정이나 candidate preset은 실환경 검증 증거가 아닙니다.

## 공식 Discovery 자산 기반

[Chemistry and Materials 스타터킷](vendor/discovery/starter-kits/chemistry-and-materials/kit.json)의
LAMMPS timestep 비교 예제를 기반으로 초급 MD 과제를 구성합니다.
`bookshelf-researcher`, `lammps`, `stat-agent`의 검토 원칙을 선별해 재사용하며,
공식 **근거 비교 대시보드**와 선택형 **연구 보고서 작성** 스킬을 포함했습니다.
대규모 계산이나 전체 카탈로그 배포는 자동 실행하지 않습니다.

- [재사용 범위·공식 예제와의 차이·진행자 명령](docs/instructor/catalog-reuse.md)
- [고정된 출처와 파일 hash](config/discovery-catalog.lock.json)

## 연결 준비

필요한 도구: VS Code, Git, GitHub Copilot 이용 권한, Azure CLI, [uv][uv-install].
Python과 가상환경은 uv가 관리합니다. Python을 직접 설치하거나 가상환경을 활성화하지 않습니다.
GitHub 로그인과 Azure 로그인은 별개입니다. 진행자의 토큰·Storage key는 사용하지 않습니다.

1. 이 저장소를 로컬로 받아 VS Code에서 엽니다.
2. 진행자가 제공한 팀 설정을 `.local/workshop.toml`에 저장합니다.
3. 아래 명령으로 개인 환경을 준비합니다.

uv가 없다면 macOS/Linux에서는 공식 설치 프로그램을 사용합니다.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows PowerShell:

```powershell
winget install --id=astral-sh.uv -e
```

설치 후 터미널을 다시 열고 저장소 루트에서 실행합니다. 아래 명령은 두 운영체제에서 같습니다.

```bash
uv venv --python 3.12
uv pip sync --python .venv requirements.lock
uv pip install --python .venv --no-deps -e .
az login --tenant <진행자가-안내한-tenant-id>
uv run --no-sync python -m postech_lab setup --config .local/workshop.toml
```

`uv venv`는 처음 한 번 실행합니다. Python 3.12와 `requirements.lock`의 고정 버전을 사용합니다.
이 저장소는 uv의 가상환경·pip 호환 워크플로를 사용합니다. 패키지 원본은 각자의 환경 설정을
따르며, 진행자의 사내 패키지 피드 주소나 인증을 학생에게 요구하지 않습니다.
`setup`은 uv 실행 파일과 프로젝트의 절대 경로를 사용하는 **workspace-root `.mcp.json`**을 생성합니다.
CLI와 MCP는 `uv run --no-sync`로 실행하므로 시작할 때 의존성을 변경하지 않습니다.
의존성이 바뀌면 위의 두 `uv pip` 명령을 다시 실행합니다. `uv pip sync`가 실습 패키지도
제거할 수 있으므로 `uv pip install --no-deps -e .`까지 실행합니다.
토큰을 파일에 저장하지 않으며, 전역 Copilot 설정이나 기존 다른 MCP 서버를 변경하지 않습니다.
현재 VS Code Copilot의 `mcpServers` 형식을 사용합니다.
이전 Local harness는 [VS Code 호환 설정 안내][mcp-config]의 guided setup을 따릅니다.

## Copilot에서 연결하기

VS Code의 Copilot 채팅에서 **Chat: Open Customizations → MCP Servers**를 열고
`postechDiscovery` 서버와 신뢰 요청을 확인합니다. 조직 정책에서 MCP 사용이 허용되어야 합니다.
자동 승인 전체 허용은 설정하지 않습니다.

첫 요청:

> postechDiscovery 도구로 내게 지정된 프로젝트와 현재 계산 사용량을 보여줘.
> 실제 서비스 응답을 사용하고, 리소스를 만들거나 계산을 시작하지 마.

도구 호출 내역에서 `GetProject`, `GetComputeUsage`의 응답을 확인합니다.
모델이 답변만 생성하고 도구를 호출하지 않았다면 연결 확인이 아닙니다.
읽기 전용 설정에서는 생성·실행 도구가 표시되지 않습니다.

전체 연결 점검:

```bash
uv run --no-sync python -m postech_lab doctor --config .local/workshop.toml
```

인증 오류는 개인 Azure 로그인을 확인합니다. HTTP 403은 진행자에게 지정 프로젝트·도구·저장소 권한을
확인받습니다. HTTP 500은 성공으로 처리하지 않으며, 서비스 상태를 진행자가 확인해야 합니다.

## 실행 위치와 비용

| 역할 | 실행 위치 |
|---|---|
| 질문·코드 작성·결과 설명 | 학생의 GitHub Copilot |
| 자료 검색, 연구 에이전트, Discovery Engine | 진행자의 Azure Discovery |
| LAMMPS 계산 | Discovery 수퍼컴퓨터 VM |
| 입력 관리·수치 판정·그림 | 학생 PC의 uv 관리 환경 |

로컬 명령은 모두 uv로 실행합니다. Discovery VM 내부의 검증된 컨테이너는 기존 Python으로
worker를 실행하며, VM에 uv를 설치하거나 실습 중 의존성을 다운로드하지 않습니다.

코드 개발·검증 시에는 개발용 의존성도 함께 동기화합니다.

```bash
uv pip install --python .venv --constraint requirements.lock -e ".[dev]"
uv run --no-sync pytest -q
uv run --no-sync ruff check src tests tools scripts
uv run --no-sync ruff format --check src tests tools scripts
uv run --no-sync mypy src
```

Copilot의 3일 $100 크레딧과 Azure 사용료는 별도입니다.
클라이언트의 도구 목록·확인 입력은 편의 장치이며 권한 경계가 아닙니다.
실제 격리는 Entra 프로젝트 역할과 Blob 데이터 권한으로 적용합니다.

- [승인 설계](docs/superpowers/specs/2026-12-02-postech-materials-md-lab-design.md)
- [구현 계획](docs/superpowers/plans/2026-12-02-postech-materials-md-lab.md)
- [진행자 비용·배포 승인](docs/instructor/costs.md)
- [진행자 사전 준비](docs/instructor/setup.md)
- [운영·수동 정리 인계](docs/instructor/runbook.md)
- [참가자 권한과 격리 확인](docs/instructor/access.md)
- [결과 보관 후 리소스 정리](docs/instructor/cleanup.md)
- [Bookshelf·에이전트·Engine 서비스 계약](docs/instructor/service-contracts.md)
- [인덱싱할 원본 교육 자료와 출처](scenarios/materials-md/knowledge/README.md)

[mcp-config]: https://code.visualstudio.com/docs/agents/reference/mcp-configuration
[uv-install]: https://docs.astral.sh/uv/getting-started/installation/
