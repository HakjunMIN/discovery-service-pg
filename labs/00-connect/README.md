# 00. 개인 계정으로 Discovery 연결하기

**목표:** 모델의 답변이 아니라 실제 서비스 응답으로 팀 프로젝트 연결을 확인한다. 약 15분.

`waterdemo` 참가자는 대신 [기존 LammpsWaterAgent 실습](../waterdemo/README.md)을 사용한다(브라우저만으로 진행, 로컬 설치 불필요).
아래 순서는 팀별 소재 실습 프로젝트를 배정받은 경우에 해당한다.

> 참고(2026-12-07 관측): Studio의 **Open in workbench**로 여는 웹 Workbench에도 `GitHub Copilot chat (Preview)`와
> 오른쪽 Chat 창이 있어 Discovery 작업 상태를 물어볼 수 있다. 00~04는 아직 로컬 VS Code 기준으로만 검증했다.
> 이 Chat은 Workbench에 로그인한 개인 GitHub 계정의 Copilot 크레딧을 쓴다. Science Orchestrator 에이전트는 입력창의
> 세션 대상을 `Local`로 바꿔야 보인다([waterdemo 선택 절](../waterdemo/README.md#선택-오른쪽-chat의-science-orchestrator--생성계산-없음)).

## 먼저 구분할 것

| 구분 | 계정·실행 위치 | 비용·역할 |
|---|---|---|
| Copilot 대화·코드 작성 | 개인 GitHub 계정, VS Code | 개인·조직의 Copilot 플랜과 사용 한도 적용 |
| Bookshelf·연구 에이전트·Engine | 개인 Entra 계정으로 접근하는 진행자의 Discovery | 별도 Azure 비용, 진행자 배포 모델 |
| LAMMPS | Discovery 수퍼컴퓨터 VM | 별도 Azure 계산 비용 |
| 수치 판정·그림 | 학생 PC의 uv 관리 환경 | 모델 판정이 아닌 결정론적 코드 |

Copilot에서 선택한 모델과 Discovery 에이전트의 모델은 별개다. Copilot은 계정·조직 정책에
표시되는 모델을 사용하며, 모델 선택이 Azure 모델 배포를 바꾸지는 않는다.

## 준비와 연결

[저장소 설치 안내](../../README.md#연결-준비)에 따라 uv 환경·패키지 설치와 개인 Azure 로그인을 준비한다.
이하 명령은 저장소 루트에서 uv로 실행한다. macOS와 Windows 모두 같은 명령을 사용하며
가상환경 활성화나 Python 경로 지정은 필요하지 않다.
공백·한글이 있는 경로는 큰따옴표로 감싼다.

진행자가 제공할 파일은 `.local/workshop.toml`이다. `config/workshop.example.toml`은
연결 필드 예시일 뿐, 완성된 팀 실습 설정이 아니다. 기존 다른 프로젝트 설정을 복사하지 않는다.

```bash
uv run --no-sync python -m discovery_lab setup --config .local/workshop.toml
uv run --no-sync python -m discovery_lab doctor --config .local/workshop.toml --json
```

`setup`은 로컬 `.mcp.json`을 생성한다. `doctor`는 읽기 전용으로
`GetProject`, `ListAgents`, `GetComputeUsage`를 호출한다. 리소스 생성·계산은 하지 않는다.
도구 하나가 실패해도 다른 읽기 결과는 보존하며, 일부만 성공하면 종료 코드는 2다.
VS Code의 MCP 서버 목록에서 `discoveryLab`(기존 환경은 `postechDiscovery`) 신뢰 요청을 확인하고 Copilot에 요청한다.

> 내 팀 프로젝트와 계산 사용량을 실제 Discovery 도구로 조회해줘.
> 프로젝트 이름과 호출한 도구를 보여줘. 생성·검색·계산은 실행하지 마.

**완료 근거:** 지정 프로젝트 응답, agent 목록 응답, 사용량 응답이 모두 성공하고,
Copilot 도구 실행 내역에 실제 호출이 있다. 빈 agent 목록은 조회 성공일 수 있지만
실습 에이전트 배포 완료를 뜻하지 않는다.
프로젝트 조회가 HTTP 200이어도 `properties.provisioningState=Failed`이면 배포 완료가 아니다.
진행자에게 상태를 전달하고 새 프로젝트·에이전트를 임의로 만들지 않는다.

## 막혔을 때

| 현상 | 대응 |
|---|---|
| uv를 찾을 수 없음 | 공식 안내로 uv 설치 후 터미널과 VS Code 재시작 |
| MCP에서 모듈을 찾을 수 없음 | 저장소 설치 안내의 두 `uv pip` 명령을 실행한 뒤 MCP 서버 재시작 |
| `discoveryLab`·`postechDiscovery` 설정 충돌 | `.mcp.json`을 백업하고 진행자와 uv·저장소·설정 파일 경로를 확인한다. 두 이름을 함께 등록하지 않는다. 다른 서버는 그대로 두고 확인된 설정 하나만 남긴 뒤 `setup` 재실행 |
| 인증 오류 | 진행자가 안내한 tenant로 개인 `az login`을 다시 수행 |
| HTTP 403 | 진행자에게 프로젝트·도구·Blob 데이터 권한 확인 요청 |
| HTTP 500 | 서비스 장애로 기록하고 중단. 다른 모델의 답변으로 대체하지 않음 |
| 채팅 답변만 있고 도구 호출 없음 | 연결 확인 실패. MCP 서버·조직 정책 점검 |

토큰·비밀번호·Storage key를 채팅이나 Git에 넣지 않는다. 오류 해결을 위해
전체 도구 자동 승인이나 공용 저장소 접근 권한을 켜지 않는다.

**제출:** 프로젝트 이름, 성공/실패, 오류가 있다면 상태 코드. 토큰은 제출하지 않는다.
다음: 진행자가 KB 인덱싱 완료를 확인한 후 [01. 근거 검색](../01-evidence/README.md).
