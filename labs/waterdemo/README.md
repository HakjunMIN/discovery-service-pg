# waterdemo: 기존 에이전트로 물 216분자 계산하기

참가자는 **새 에이전트를 만들지 않고** `waterdemo`의 `LammpsWaterAgent`를 사용한다.
이 실습은 `materials-md`의 256원자 Lennard-Jones 비교 실험과 다르다. 그 실험의
입력·restart·팀 설정을 여기에 사용하지 않는다.

| 단계 | 연구자가 하는 일 | 확인할 것 | 예상 시간 |
|---|---|---|---|
| ① | 계산 전에 필요한 입력·출력을 에이전트에게 묻는다 | 에이전트 답변 + 응답 ID | 1분 |
| ② | 계산 계획을 메모로 프로젝트에 남긴다 | Project data에서 연 메모 내용 | 3분 |
| ③ | 계획대로 검증된 예제를 Supercomputer에서 1회 계산한다 | 온도·총에너지 값, 그래프, 실행 1회 | 10~12분 |

**검증 기록**

- 2026-12-07: **참가자 게스트 계정으로 브라우저(A 경로)에서 ①②③ 모두 통과**(Edge).
  ③ 결과 Temp 282.19143 K, TotEng -2011.0604로 강사 기준값과 같았다.
- 2026-12-04: 강사 API 리허설. 기준 작업 `496c3789a69a42908c638a962bf584dc`(2000 step,
  마지막 온도 약 282.19 K, 총에너지 약 -2011.06).
- 강사 기준 결과나 다른 사람의 ID를 자신의 결과로 제출하지 않는다. 같은 입력이므로 값은 같게 나와야 정상이다.

## 경로 선택

| 경로 | 필요한 것 | 상태 |
|---|---|---|
| **A. 브라우저(권장)** | Edge/Chrome, 진행자가 준 실습 계정 | 2026-12-07 게스트 계정으로 ①②③ 통과 |
| B. 로컬 VS Code Copilot | VS Code, 개인 GitHub 계정, Azure CLI, uv | 연결 확인까지. ③의 실행 전 확인 질문은 Workbench에서 답해야 함 |

A 경로는 설치가 필요 없다. 아래 "A. 브라우저에서 waterdemo 열기"로 바로 간다.
B 경로는 [부록 B](#부록-b-로컬-vs-code-copilot-경로)를 먼저 마친다.

## A. 브라우저에서 waterdemo 열기

1. [Discovery Studio](https://studio.discovery.microsoft.com/)에 진행자가 준 실습 계정으로 로그인한다.
   오른쪽 위 계정 메뉴에서 **이메일**과 **Current directory**가 실습 테넌트(2026-12 기준 표시 이름 `Contoso`)인지 확인한다.
   다르면 같은 메뉴의 **Switch directory**로 바꾼다. 조직 관리자 동의나 디바이스 등록을 요구하면 중단하고 진행자에게 알린다.
   비밀번호·MFA 코드는 공유하지 않는다.
2. 왼쪽 **Projects**에서 `waterdemo` 행의 **More actions for waterdemo → Open in workbench**를 선택한다.
   다른 프로젝트 행이 보여도 열지 않는다. `Opening Preview experience` 화면이 약 1분 표시된 뒤
   새 탭에 VS Code 모양의 화면(주소 `…azurecontainerapps.io/?folder=/workspace`)이 열린다. 이 탭이 **Workbench**다.
   - `No projects created yet.`라면 **New project를 누르지 않는다.** **Workspaces**에서 배정된 워크스페이스를 선택한다. 여기도 비어 있으면 1번의 계정·테넌트를 다시 확인한다.
3. 처음 열면 위쪽에 **Restricted Mode** 배너가 보이고 Discovery 기능이 꺼져 있다. 배너의 **Manage → Trust**를 누른다
   (`/workspace`는 서비스가 만든 빈 작업 폴더다).
4. "The extension 'Microsoft Discovery' wants to sign in using **Discovery Microsoft (Server)**" 대화상자가 뜨면 **Allow**를 누른다.
   새 탭이 잠깐 열렸다 닫히면 정상이다. Workbench 탭까지 닫혔다면 Studio의 **Projects**에서 **Open in workbench**를 한 번 더 누른다. 이번에는 로그인된 상태로 열린다.
5. 왼쪽 **Discovery** 패널 위쪽에 `waterdemo`와 워크스페이스 이름이 보이면 준비 완료다.
   계정 확인은 1번의 Studio 계정 메뉴로 한다. Workbench 왼쪽 아래 Accounts 메뉴에는 Microsoft 계정이 표시되지 않는다.

```text
┌ Discovery 패널 ──────────┬ 세션(가운데) ─────────────────────┬ Chat(오른쪽) ─────┐
│ waterdemo                │ [Session] [Tasks] [Agent Logs]     │ GitHub Copilot    │
│ ws-…-swc                 │                                    │ (선택, 아래 참고) │
│ GitHub Copilot chat      │   … 질문과 답변 …                  │                   │
│ New session              │                                    │                   │
│ Project data   ← ② 확인  │ Ask anything                       │                   │
│ Shared sessions          │ [LammpsWaterAgent ▾]          [↑]  │                   │
└──────────────────────────┴────────────────────────────────────┴───────────────────┘
```

**Shared sessions**에는 진행자와 다른 참가자의 세션도 보인다. 자기 세션만 연다.

## ① 에이전트에게 계산 준비 묻기 — 파일·계산 없음

1. 왼쪽 **New session**을 누른다. 가운데 `Ask anything` 아래 에이전트 선택(기본값 `Discovery`)을 눌러 **`LammpsWaterAgent`**로 바꾼다.
2. 아래 질문을 보낸다.

   > 물 216분자 계산에 필요한 입력과 예상 출력 파일을 한 문장으로 설명해 줘. 지금은 파일을 만들거나 계산 도구를 실행하지 마.

3. 질문 문장으로 새 세션이 만들어지고 **Shared sessions** 맨 위에 나타난다. 세션 제목 옆 **Edit name**을 눌러
   `waterdemo-<실행ID>`로 바꾸고 체크 표시로 저장한다. `<실행ID>`는 이번에만 쓰는 영문·숫자 값이다(예: `r1207a`).
   이 이름은 ②·③에서 결과 폴더 이름으로도 쓰인다.
4. 약 1분 뒤 답변이 나온다. 응답 중에는 `LammpsWaterAgent is now responding`이 보이고, 완료된 답변 머리글은
   `Discovery`로 표시될 수 있다(정상). 도구 호출이나 승인 요청은 없어야 한다. 승인 요청이 뜨면 승인하지 않는다.
   답변 예: 데이터 파일(원자 좌표·결합)·힘장 설정·입력 스크립트가 필요하고, `log.lammps`·열역학 출력·궤적 파일이 나온다.
5. 가운데 **Agent Logs (Foundry)** 탭에서 이 답변의 **Copy Response ID**로 응답 ID를 복사하고,
   **Open log details**의 Raw Log(JSON)에서 `"agent_reference": {"name": "LammpsWaterAgent", …}`를 확인한다.

**통과:** 자기 계정·자기 세션에서 `LammpsWaterAgent`의 답변을 받았다. 응답 ID와 답변 요지를 기록한다.
에이전트 목록 조회나 GitHub Copilot 자체 답변만으로는 통과가 아니다.

## ② 계산 계획을 메모로 남기기 — 계산 없음

같은 세션에서 `LammpsWaterAgent`가 선택된 상태로 보낸다. `<실행ID>`는 ①과 같은 값이다.
파일 이름에는 영문·숫자·`_`·`.`만 쓴다(`-`·`/`·한글 불가). 개인 정보는 넣지 않는다.

> 이번 계산 계획을 메모로 프로젝트에 남겨 줘. 파일 이름은 plan_<실행ID>.txt, 내용은 "물 216분자 예제, 2000스텝, cpuv5 노드풀에서 1회 실행 예정. 목적: 온도와 총에너지가 안정적으로 출력되는지 확인." 계산은 아직 하지 마. 저장한 뒤 Project data 어디서 열 수 있는지 알려 줘.

- 약 3분 걸린다(에이전트가 같은 이름 확인 → 저장, 7단계). 승인 요청은 없다.
- 답변에 "메모를 저장했습니다. 계산은 아직 실행하지 않았습니다." 문구와 파일 카드가 나온다.
  답변이 말하는 `writes` 폴더나 `discovery://…` 주소는 화면 경로와 다르다. 아래 경로로 확인한다.

**Project data에서 직접 열기:**

1. 왼쪽 **Project data**를 연다. 방금 만든 파일이 안 보이면 위쪽 **Refresh project data**를 누른다.
2. 왼쪽 저장소 트리에서 `stc-discovery-swc` → `waterdemo` → **Session outputs** → `waterdemo-<실행ID>`(①에서 바꾼 세션 이름) →
   GUID 이름 폴더 → `plan_<실행ID>.txt`를 연다. 위쪽 **Session outputs** 바로가기는 로딩이 오래 걸릴 수 있으니 트리를 쓴다.
3. 새 탭에 열린 내용이 질문에 적은 문장과 같은지 대조한다.

**통과:** Project data에서 자기 세션 폴더의 메모를 열었고 내용이 일치한다. 채팅에 표시된 내용만으로는 통과가 아니다.

- **저장 실패**(`Access to the storage account was denied` 등): 진행자에게 전달한다(서비스 쪽 Blob 권한·네트워크 문제).
- **저장 성공, 열기만 실패:** 참가자 Blob 읽기 권한과 브라우저의 VPN·방화벽 문제일 수 있다. 진행자에게 **저장과 열기 중 어디에서** 막혔는지 전달한다.

②가 실패하면 ③은 실행하지 않는다.

## ③ 계획대로 계산하고 결과 해석하기 — 계산 1회

같은 세션에서 보낸다. 실제 Supercomputer 계산 비용이 발생하므로 **한 번만** 보낸다.

> 방금 저장한 계획대로 검증된 물 216분자 예제를 2000스텝 한 번만 돌려 줘. 끝나면 마지막 온도와 총에너지, 생성된 파일 목록을 알려 주고, 이 짧은 계산으로 무엇을 말할 수 있고 무엇은 말할 수 없는지도 한 줄로 정리해 줘.

1. 약 1분 뒤 **실행 전 확인** 질문이 나온다. 예:
   `실행 전 확인: 도구=lammps-water-cpu, 노드풀=…/nodePools/cpuv5, 분자수=216, 스텝수=2000. 검증된 예제를 1회만 제출합니다. 진행할까요? (예/아니오)`
   값이 계획과 같으면 `Reply to continue`에 **`예`**를 한 번만 보낸다. 다르면 `아니오`로 답하고 진행자에게 알린다.
2. `lammps-water-cpu-Executepython3Code In Progress`가 **약 8분** 유지된다. 계산 노드 준비(4~5분), 계산(약 6초),
   결과 반영(2~3분) 시간이다. 정상이므로 질문을 다시 보내거나 **Stop execution**을 누르지 않는다.
3. 보낸 뒤 10~12분이면 답변이 나온다. 확인할 값:
   - 마지막 Step `2000`, 온도 Temp 약 `282.19`, 총에너지 TotEng 약 `-2011.06`
   - 파일: `log.lammps`, `thermo.csv`, `temp_energy.png`, `summary.json`(그 밖에 `in.water216`, `water216.data`, `lmp_stdout.txt`)
   - "말할 수 있는 것 / 말할 수 없는 것" 한 줄(예: 짧은 데모 계산의 정상 종료와 출력 생성은 확인, 평형 물성·통계적 신뢰성은 주장 불가)
4. 답변 아래 **Generated files** 패널에서 `temp_energy.png`를 눌러 온도·에너지 그래프를 확인한다.
   `Files saved to` 경로는 `…/toolOutputs/<GUID>/`이고, Project data의 자기 세션 폴더에서도 같은 파일을 열 수 있다.
5. **Agent Logs (Foundry)**에서 `lammps-water-cpu-Executepython3Code` 항목이 **1개**인지(재제출 없음) 확인하고,
   최종 답변의 **Copy Response ID**를 기록한다.

**통과:** 실행 1회로 온도·총에너지 값과 그래프를 자기 세션에서 확인했다. 작업 ID는 화면에 표시되지 않으므로
에이전트가 알려 준 시작·종료 시각과 `Files saved to` 경로를 함께 기록한다.

입력(`water216.data`, `in.water216`)은 도구 이미지의 `/opt/water216/`에 미리 검증되어 있고,
`LammpsWaterAgent`(v2)는 이 번들만 실행하도록 설정되어 있다. 에이전트가 입력 파일을 새로 쓰려 하거나 입력을 달라고 되물으면
"`/opt/water216` 번들을 그대로 써"라고 답한다. 확인 질문에 이상한 값이 있거나 `In Progress`가 20분 넘게 바뀌지 않으면
진행자에게 알린다(Supercomputer가 꺼져 있으면 작업이 시작되지 않는다). 새 입력 작성이나 재제출로 우회하지 않는다.

## 선택: 오른쪽 Chat의 Science Orchestrator — 생성·계산 없음

①~③ 통과와 관계없는 선택 활동이다. 오른쪽 **Chat**은 Workbench 안의 GitHub Copilot이고, 사용량은 Workbench에
로그인한 **개인 GitHub 계정의 Copilot 크레딧**으로 계산된다(Azure 사용료와 별개). 왼쪽 아래 **Accounts**에
GitHub 계정이 없으면 이 절은 건너뛴다. 메모 저장과 계산은 가운데 세션(①~③)에서만 한다.

1. Chat 위쪽 **New Chat**(+)을 누른다.
2. 입력창 왼쪽 아래 세션 대상 단추(처음 값 `Copilot`)를 눌러 **Local**로 바꾼다.
   `Copilot` 그대로면 에이전트 목록에 `Agent`·`Ask`만 있고 Science Orchestrator가 없다.
3. 에이전트 선택에서 **Science Orchestrator**를 고른다.
4. 권한 선택이 **Default permissions**인지 확인한다. `Allow all`·`Autopilot`으로 바꾸지 않는다
   (점검 중 `Allow all`에서 터미널 명령이 확인 없이 실행됐다).
5. 도구 실행 확인이 뜨면 도구 이름을 읽는다. 조회 도구(`List…`·`Get…`)는 **Allow in this Session** 옆 ▾에서
   **Allow Once**를 고르고, 그 밖의 도구(생성·전송·제출·시작·취소·삭제)는 **Skip**을 누른다.
   `Allow Tools from Microsoft.Discovery.McpServer…` 항목은 고르지 않는다.

**질문 예시**(2026-12-07 강사 Workbench에서 그대로 보낸 문장, 시간·크레딧은 그때 관측값)

A. 지난 계산 결과 묻기 — `waterdemo-r1207a`를 자기 세션 이름으로 바꾼다.

> waterdemo-r1207a 세션의 최근 물 216분자 계산 결과를 확인해 줘. 결과 파일 summary.json을 직접 읽어 마지막 Step·온도·총에너지와 생성된 파일 목록을 알려 주고, 어떤 도구로 읽었는지도 밝혀 줘. 새로 만들거나 계산하지 마.

B. 계획 세우기

> 물 216분자 예제로 온도와 총에너지가 안정적으로 출력되는지 확인하려고 해. 이 프로젝트에 있는 에이전트·도구로 단계별 계획을 세우고, 각 단계에 쓸 에이전트·도구와 Azure 비용이 드는 단계를 표로 보여 줘. 아직 아무것도 만들거나 실행하지 마.

C. B의 되묻기에 답하기 — 같은 채팅에서 보낸다.

> 1) 예제는 이 프로젝트의 lammps-water-cpu 도구에 들어 있는 검증된 /opt/water216 번들(물 216분자, 2000스텝)이야. 2) 성공 기준은 온도·총에너지가 누락이나 오류 없이 2000스텝까지 기록되는지만 봐. 평형 물성은 판단하지 않아. 3) lammps-water-cpu 도구와 cpuv5 노드풀을 쓰고, 비용 상한은 미정이니 비용 발생 여부만 표시해. 4) Hybrid. 목록 조회만 하고 계획 표를 보여 줘. 에이전트·작업·조사 생성, Engine 시작, 계산은 하지 마.

| 질문 | 관측(2026-12-07) | 읽는 법 |
|---|---|---|
| A | 2분 1초, 12.4 크레딧. `ListInvestigations`·`GetInvestigation`·`ListToolRuns`·`GetToolRunStatus` 사용. 세션을 내부 이름 `216-e7164e`와 연결하고 최근 실행이 `Succeeded`라고 했으나, 실행 상세 조회가 HTTP 500(`ToolRun.Status.Unavailable`)이었고 `summary.json`을 읽을 도구가 없어 Step·온도·총에너지를 **답하지 않았다** | `Succeeded`는 플랫폼 상태다. 값은 ③ 답변과 **Generated files**에서 확인한다. 읽지 못한 값을 지어내지 않는지 본다 |
| B | 22초, 8.4 크레딧, 도구 호출 없음. 예제 위치·성공 기준·비용 조건·계획 방식(A/B/Hybrid) 4가지를 되물었다 | 되묻기는 이 에이전트의 정해진 절차다. C처럼 답한다 |
| C | 3분 9초, 9.5 크레딧. `ListAgents`·`ListChatModelDeployments`·`ListDiscoveryTools`·`ListSupercomputers`·`ListNodepools`를 각각 Allow Once로 허용. 기존 `LammpsWaterAgent`·`lammps-water-cpu`·`cpuv5`(Standard_D4s_v5, 0~1대)·모델 `gpt-5-4`를 표로 정리하고, 7단계 계획에서 CPU 계산 비용은 4단계(예제 실행)에만, 나머지는 모델 사용료로 표시했다 | 계획의 새 역할은 "미생성 제안"이다. waterdemo는 새 에이전트를 만들지 않으므로 생성·Engine 시작·계산 요청은 승인하지 않는다 |

Science Orchestrator로 `LammpsWaterAgent`에게 질문을 넘기는 예시는 넣지 않았다. 이 에이전트의 지시문은 다른 에이전트 호출과
계산 제출을 금지하고, ①~③의 통과 증거(응답 ID·실행 1회)는 가운데 세션에만 남는다.

## 자주 묻는 것

| 현상 | 대응 |
|---|---|
| 위쪽에 "Select an account to store your working changes in the cloud" | VS Code 클라우드 저장 안내다. **Esc**로 닫는다. 로그인할 필요 없다 |
| 오른쪽 **Chat** 패널 | Workbench 안의 GitHub Copilot 채팅이다(개인 GitHub 로그인, Copilot 크레딧). ①~③은 가운데 세션에서 한다. "지금 슈퍼컴퓨터 작업이 진행 중이야?"처럼 진행 상황을 물을 수 있다. 질문 예시는 [선택 절](#선택-오른쪽-chat의-science-orchestrator--생성계산-없음) |
| Chat 에이전트 목록에 `Science Orchestrator`가 없음 | 새 채팅은 세션 대상 `Copilot`으로 열린다. 입력창 왼쪽 아래 세션 대상을 **Local**로 바꾼다 |
| 답변 머리글이 `Discovery` | 에이전트 선택이 `LammpsWaterAgent`였다면 정상. Agent Logs의 Raw Log로 확인한다 |
| 다른 사람의 세션·프로젝트가 보임 | 열거나 수정하지 않는다 |
| `Session outputs`가 계속 `Loading files…` | 왼쪽 저장소 트리(`stc-discovery-swc` → `waterdemo` → `Session outputs`)를 쓴다 |

## 부록 B. 로컬 VS Code Copilot 경로

필요한 도구는 [VS Code](https://code.visualstudio.com/download), GitHub Copilot을 쓸 수 있는 개인 GitHub 계정,
[Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), [uv](https://docs.astral.sh/uv/getting-started/installation/)다.
진행자가 제공한 학생 ZIP을 새 폴더에 풀고 `pyproject.toml`이 보이는 폴더를 VS Code로 연다.
VS Code에서 개인 GitHub 계정으로 로그인한 뒤 터미널에서 다음을 실행한다.
PowerShell과 macOS 터미널에서 명령은 같다. Python을 직접 설치하거나 가상환경을 활성화하지 않는다.

```bash
uv venv --python 3.12
uv pip sync --python .venv requirements.lock
uv pip install --python .venv --no-deps -e .
```

진행자가 **따로 제공한 읽기 전용 설정**을 이 폴더의 `.local/workshop.toml`로 저장한다.
`project = "waterdemo"` 및 `allow_writes = false`인지 확인한다. 다른 팀 설정이나 공용 VM의 다른 사용자 로그인 세션을 쓰지 않는다.
아래 `<…>`는 진행자가 알려 준 값으로 바꾼다.

```bash
az login --tenant "<MCAPS-테넌트-ID>"
az account set --subscription "<실습-구독-ID>"
az account show --query "{tenant:tenantId,subscription:id,user:user.name}" -o table
az account get-access-token --tenant "<MCAPS-테넌트-ID>" --scope https://discovery.azure.com/access_as_user --query expiresOn -o tsv
uv run --no-sync python -m discovery_lab setup --config .local/workshop.toml
uv run --no-sync python -m discovery_lab doctor --config .local/workshop.toml --agent LammpsWaterAgent --json
```

토큰 명령은 만료 시각만 표시한다. Cloud Shell에서 `unsupported MSI token audience`가 나오면
개인 사용자로 로그인한 로컬 CLI를 사용한다. `doctor`는 작업을 시작하지 않는다.
`setup` 후 VS Code Copilot의 MCP 서버 목록에서 `discoveryLab`(기존 환경은 `postechDiscovery`)을 확인하고
“위 실습 서버로 내 프로젝트 이름을 확인해 줘. 변경이나 계산을 하지 마.”라고 입력해
`GetProject` 호출과 `waterdemo` 응답을 확인한다. 도구 내역이 없으면 Copilot 자체 답변이다.
`doctor --json` 실패 시 `checks.errors`를 확인한다. `GetAgent`가 403이면 **그 CLI 사용자**의 권한을,
500이면 실패 시각·도구·요청 ID(있을 때)를 진행자에게 전달한다.

Copilot에서 ①~③ 질문을 보내려면 진행자가 대화 실행을 승인하고 `allow_writes=true` 설정을 따로 배포해야 한다.
쓰기 도구가 보이지 않으면 임의로 켜지 않는다. 승인된 경우 `CreateResponse` 호출 전에 대상과 비용을 확인·승인하고,
`GetResponse`로 같은 대화·응답 ID의 실제 답변을 읽는다. 질문 문장은 A 경로와 같다.
③에서 에이전트가 보내는 **실행 전 확인 질문은 Copilot(MCP)으로 답할 수 없다**(`SubmitResponseUserInput` 400, 2026-12-04 기록).
같은 세션을 Workbench에서 열어 `예`로 답한다. 계산 결과는 `GetToolRunStatus`로 그 실행을 조회한다.
