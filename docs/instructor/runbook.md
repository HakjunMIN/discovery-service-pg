# 진행자 운영·인계

## 수업 시작 전

기존 환경을 쓰는 참가자는 [waterdemo 3단계](../../labs/waterdemo/README.md)부터 진행한다.
최초 점검에는 `project="waterdemo"`인 읽기 전용 설정을 전달한다(진행자의 로컬 `.local/waterdemo.toml`;
학생은 자기 실습 폴더의 `.local/workshop.toml`로 저장). 토큰·다른 팀 설정은 전달하지 않는다.
참가자 기본 경로는 브라우저다(2026-12-07 게스트 계정으로 ①②③ 통과, [기록](#참가자-브라우저-리허설2026-12-07-게스트-계정)).
Studio 로그인(계정 메뉴의 `Current directory`가 실습 테넌트) → `Projects`의 **More actions for waterdemo → Open in workbench**
→ Workbench Restricted Mode **Manage → Trust** → "Discovery Microsoft (Server)" 로그인 **Allow** → 탭이 닫히면 Studio에서 다시 Open in workbench.
12월 4일에는 Studio `Projects`가 `No projects created yet.`로 보인 적이 있다. 이때 `Workspaces`에서 배정된 워크스페이스를 선택하고
Workbench의 Microsoft Discovery 확장에 로그인하니 `Open project waterdemo`가 표시됐다. 새 프로젝트를 만들거나 추가 역할을 주지 않는다.
목록의 `Created By`는 프로젝트 생성자이지 현재 로그인 계정이 아니며 `Succeeded`도 계산 결과가 아니다.
① 세션은 참가자가 첫 질문으로 직접 만들고 `waterdemo-<실행ID>`로 이름을 바꾼다(진행자 세션은 `instructor-…`로 구분).
②는 `LammpsWaterAgent`의 `WriteResource`, ③은 이미지의 `/opt/water216` 번들과 에이전트 v2 지시문을 쓴다.
수업 30분 전 Supercomputer AKS를 시작하고(아래 ③ 차단 요인 3), 지시문이 v2인지 `waterdemo_agent.py status`로 확인한다.
`stc-discovery-swc`라는 Discovery 등록 이름만으로 실제 Blob 컨테이너나 쓰기 경로를 추정하지 않는다.
복구 후 Copilot 대화 실행을 승인한다면 참가자 권한과 대화 소유권을 확인한 뒤, 진행자가 별도의
`allow_writes=true` 설정을 배포하고 참가자는 `discoveryLab`(기존 환경은 `postechDiscovery`) 서버를 재시작한다. 이 설정은
대화 전용 권한이 아니므로 전체 자동 승인을 켜지 않는다. ①에서 `CreateResponse` 한 건에만 명시적으로
승인하고 `GetResponse`로 읽는다. 파일 쓰기와 계산은 각각 ②·③의 승인을 따로 받는다.
진행자가 자기 계정으로 확인한 결과를 참가자 통과로 기록하지 않는다. 세 단계의 증거는
각각 **에이전트 응답 ID**, **서비스가 쓴 파일을 Project data에서 읽은 내용**,
**실행 1회(Agent Logs)·온도/총에너지·그래프·출력 경로**다.
권한이나 네트워크 오류는 [실행 주체별 진단](access.md#waterdemo-실행-전-진단)에 따라 구분한다.
프로젝트·사용량은 보이는데 `GetAgent`가 500이면 운영자는 시간·작업 이름·요청 ID와 관리형
`database` Cosmos/Function Storage의 403을 서비스 담당자에게 전달한다. 복구 판정은 방화벽 설정
변경이 아니라 **같은 프로젝트에서 단건 조회가 성공한 뒤 참가자가 ①의 답변을 받는 것**이다.
아래는 별도의 팀별 소재 실습 준비 조건이다.

현재 live 준비 완료가 아니다. 아래 단일 VM 리허설과 별개로 실제 완료 배포 manifest,
학생 계정의 KB 검색, Engine 결과, 학생 도구 확인 경로와 게스트 격리 증거가 더 필요하다.
추가 Azure 비용과 Copilot 크레딧을 구분하고 생성된 관리형 인프라의 실제 SKU·개수를 확인한다.
새 배포의 과금이 예상보다 높으면 후속 유료 실행을 중단하고 진행자가 대응을 결정한다.

학생에게 팀별 `workshop.toml`, 실제 `initial-state.json`/restart, 실제 `engine-inputs.json`을 배포한다.
공통 설정으로 다른 팀 저장소를 열어주지 않는다. 코드 저장소에는 실제 참가자 매핑·토큰·결과를 커밋하지 않는다.
팀당 Engine 조작자 한 명을 정하고 기본 경로에서 학생의 Studio 사용을 요구하지 않는다.

기존 Storage의 네트워크 접근은 진행자가 직접 준비한다. 사설 경로이면 실제 VNet/VPN의 DNS·도달성을 확인한다.
선택 네트워크용 공개 endpoint가 별도로 승인된 경우만 [NAT IP 허용 조건](access.md#storage-네트워크-선행-조건)에 따라
강의장과 사전 리허설 장소의 출구 IP를 구분한다. 두 방식 모두 실제 파일 업로드·다운로드를 확인한다.
`publicNetworkAccess=Disabled` 상태의 IP 등록만으로는 외부 접근이 가능하지 않다.
상속된 정책은 예외가 없는 계정의 공개 접근을 `Disabled`로 강제한다. 리허설의 한시적 예외를
수업 선행 조건으로 삼지 않는다. 수업 전 실제 네트워크 설정과 서비스·참가자 경로를 다시 검증한다.
검증되지 않으면 중단하며 예외를 재적용하거나 정책·예외 태그를 임의로 바꾸어 우회하지 않는다.
원본 LAMMPS 이미지의 실행 오류와 파생 이미지 게시 조건은 [이미지 사전 확인](setup.md#실행-이미지-사전-확인)을 따른다.

### 에이전트 조회 HTTP 500 진단 기록(2026-12-04)

- 증상: ARM `GetProject`는 성공, 데이터플레인 `ListAgents`/`GetAgent`만 `HTTP 500 InternalServerError`.
  Workbench는 "Add or create an agent"만 표시. 사용자 권한 문제가 아니다.
- 원인: `NetworkIsolation=false` 워크스페이스의 관리형 `cosmos-dwsp-database-920lfxaa`가
  `publicNetworkAccess=Disabled`이고 PE도 없어 서비스가 접근 불가. MCAPSGov 정책
  `CosmosDB_PublicNetwork_Modify`(modify)가 11-14에 강제했다. 같은 워크스페이스에 프로젝트를 새로 만들어도 동일하다.
- 리허설 조치(2026-12-04, 소유자 승인): 태그 `SecurityControl=Ignore` **먼저** 추가 → 그다음
  `publicNetworkAccess=Enabled`, `ipRules=[0.0.0.0, 강사 IP]`. 태그 없이 바꾸면 정책이 저장 시 `Disabled`로 되돌린다.
  적용 후 `doctor` 500 해소, Workbench에서 `LammpsWaterAgent` 선택 가능 확인.
- 결과 Blob `stdiscovery462649swc` 403 `AuthorizationFailure`는 RBAC가 아니라 스토리지 방화벽이다. 출구 IP를 `ipRules`에 추가해 해결한다.
  NSG는 기본 규칙뿐이라 원인이 아니다.
- 이 조치는 정책 예외이므로 수업 선행 조건이 아니다. 수업 직전 `doctor --agent LammpsWaterAgent`로 재확인한다.
  변경·롤백 명령은 `.local/classroom-20261204/rehearsal.json`의 `remote_changes_20261204`에 있다.

### 대화·파일·계산 리허설 기록(2026-12-04, API 경로)

- **대화 생성 500:** 관리형 함수 `func-dwsp-copilot-*`이 `stdwspfuncq*` 스토리지 403으로 기동 실패(12-02부터).
  같은 방식(태그 먼저 → `publicNetworkAccess=Enabled`, `defaultAction=Allow`)으로 해결. 공유 키는 꺼져 있어 Entra 전용이다.
  Container Apps 출구 IP가 고정이 아니라 IP 허용 목록으로는 안 된다.
- **② 파일 쓰기 403:** 프로젝트 스토리지 방화벽이 Discovery 백엔드(같은 지역 내부 주소 `100.100.x`)를 막는다.
  IP·VNet(5개 서브넷) 규칙으로는 해결되지 않았고, 리소스 인스턴스 규칙은 `Microsoft.Discovery/workspaces`를 받지 않는다.
  `defaultAction=Allow`(공유 키·익명 접근 꺼짐 확인 후)로 해결. 진단은 Blob 진단 설정의 `StorageBlobLogs`에서
  `CallerIpAddress`와 `RequesterObjectId`로 한다. CORS는 Studio/vscode.dev 규칙이 이미 있다.
- **WriteResource 규칙:** 경로 없이 파일 이름만, 영문·숫자·`.`·`_`만. 실제 위치는
  `discoveryoutputs/<프로젝트>/<investigation>/<대화 ID>/writes/<파일>`.
- **③ 계산 차단 요인 3가지:**
  1. 도구 이미지 `lammps-cpu:catalog-0fecd3c`는 `libgomp.so.1` 누락으로 `lmp` 종료코드 127.
     → 도구 `lammps-water-cpu` 이미지를 검증된 `postech-materials-md:openmp-20261203`으로 교체(API `2026-02-01-preview` PUT).
  2. `mpirun/prterun`은 컨테이너가 root라 거부된다. → 도구 설명에 "`lmp -in` 직접 실행" 지침 추가.
  3. 슈퍼컴퓨터 AKS `aks-dscmp-*`가 11-13부터 **Stopped**(자동 중지 주체). 도구 실행이 `NotStarted`에 머문다.
     → 수업 시작 30분 전 `az aks start` 후 `powerState=Running` 확인. 수업 후 `az aks stop`.
- **사람 확인(HITL):** 에이전트가 `GetUserInput`으로 되물으면 Workbench에서 답한다. MCP `SubmitResponseUserInput`은
  현재 서버가 `api-version`을 빼서 400이 난다. Copilot 경로에서는 입력 생성 방법까지 첫 질문에 모두 적어 되묻지 않게 한다.
- **에이전트 작성 입력 금지:** 에이전트가 LAMMPS 입력을 직접 쓰면 SHAKE용 `bond_coeff`/`angle_coeff` 누락·오기로
  2회 실패했다. → 검증 번들(`tools/water216/`)을 이미지 `postech-materials-md:water216-20261204b`의 `/opt/water216/`에 넣고,
  도구 설명과 학생 프롬프트에서 `run_water216.py /app/outputs 2000` 한 줄만 실행하게 했다. 에이전트가 실행기를 건너뛰고
  `lmp -in in.water216`을 직접 돌려도 되도록 입력에 기본값 `variable steps index 2000`을 넣었다.
- **③ 통과:** 실행 `496c3789…` `Succeeded`, 2000 스텝 6.4초, 마지막 Temp 282.19 K / TotEng -2011.06(로컬 Docker와 동일).
  Blob `toolOutputs/<guid>/`에 `log.lammps`, `thermo.csv`, `temp_energy.png`, `summary.json` 확인.
  이 절은 **강사 관리자 계정 + API 경로** 기록이다. 참가자 계정 Workbench 경로는 아래 12-07 기록을 따른다.

### 참가자 브라우저 리허설(2026-12-07, 게스트 계정)

- 계정: 게스트 `<강사 소유 게스트>#EXT#@mngenvmcap462649.onmicrosoft.com`, 실습 테넌트 `Contoso`. Playwright Edge, A 경로.
- 세션 `waterdemo-r1207a`(GUID `911097ca-6cc8-4506-b62a-2e08e69e7e4c`), investigation `216-e7164e`.

| 단계 | 프롬프트 | 결과 | 증거 |
|---|---|---|---|
| ① | 학생용 ① | 약 50초, 도구 호출 없음(에이전트 v1) | 응답 `resp_44032d15b6ab415eb3be1be4dc68e89f` |
| ② 도구 이름형 | 아래 사전 점검 ② | 7단계 약 4분, `probe_r1207a.txt`를 Project data에서 열어 내용 일치 | Blob `…/writes/probe_r1207a.txt` |
| ② 연구형 | 학생용 ② | 7단계 약 3분, 승인 요청 없음, `plan_r1207a.txt` 72 bytes, Project data(Refresh 후)에서 내용 일치. v2 | Foundry `resp_0e734445…f33e410` |
| ③ 연구형 | 학생용 ③ | `GetUserInput` 실행 전 확인 → `예` → `Executepython3Code` 1회(번들 한 줄 그대로) → ShareResource·PreviewResource, 15단계 약 11분. 잡 02:35:40–02:39:59Z, 계산 6.38초, Temp 282.19143·TotEng -2011.0604(기준값과 같음). v2 | Foundry `resp_0e734445…63b5bb4b`, `toolOutputs/a0fc0436-3753-44e3-be69-faef55f36f78/` |

- ③ 소요 내역: 제출 후 계산 노드 준비 4~5분(`cpuv5` 최소 0대), 계산 약 6초, Workbench가 완료를 반영하기까지 2~3분.
- 학생 ②③ 프롬프트를 연구형 문장으로 교체했다. 도구 이름·`discovery://` URI·`subprocess` 한 줄은 연구자 질문이 아니므로
  아래 강사 사전 점검으로 옮겼다.
- `LammpsWaterAgent` v2를 적용했다. 기존 세션에도 다음 질문부터 v2가 쓰였다(Raw Log `agent_reference.version`).
- Supercomputer AKS가 Stopped였다. 02:02Z 시작 → ③ 완료 후 중지.
- **격리 미충족:** 게스트에게 워크스페이스의 모든 프로젝트(`testp1`, `pmd4626r-a`, `waterdemo`)와 강사 리허설을 포함한
  모든 Shared sessions가 보인다. 이 게스트는 넓은 역할을 갖고 있어 최소 권한 경로는 검증하지 않았다([access.md](access.md#게스트-권한-관측2026-12-07)).
- Workbench 오른쪽 Chat은 GitHub Copilot 채팅이다. 새 채팅의 세션 대상 기본값은 `Copilot`이고, Science Orchestrator
  에이전트는 세션 대상을 `Local`로 바꿔야 보인다([아래 점검](#workbench-chat의-science-orchestrator-점검2026-12-07-오후-강사-workbench)).
  리허설 중 Discovery 작업 상태 질문에 답했다. 00~04 실습의 "로컬 VS Code 필수" 전제를 바꿀지는 별도로 검토한다.
- 증거: `.local/participant-browser-20261207/`(`lab-fixes.md` F1–F27, 스크린샷 `pb-*`, `agent-update/`, `step3/summary.json`).

**강사 사전 점검 프롬프트**(플랫폼 기능을 도구 이름으로 분리 확인할 때만. 학생에게 배포하지 않는다)

> ② WriteResource로 `probe_<실행ID>.txt` 파일 하나에 `waterdemo <실행ID>` 한 줄만 저장해 줘. 같은 이름이 있으면 중단해. 계산 도구는 실행하지 마. 저장 후 GetResourceContext의 정확한 discovery:// URI와 visible 여부, PreviewResource로 읽은 실제 내용을 알려 줘.

> ③ `lammps-water-cpu` 도구로 검증된 물 216분자 번들을 `cpuv5` 노드풀에서 한 번만 실행해 줘. 스크립트는 다음 한 줄만 실행해야 해: `import subprocess,sys; sys.exit(subprocess.call(['python3','/opt/water216/run_water216.py','/app/outputs','2000']))`. 입력 파일을 새로 만들거나 수정하지 마. 도구 실행 승인이 필요하면 기다려. 작업 ID를 남기고, 끝나면 `summary.json`의 마지막 온도와 총에너지, 생성된 파일 목록을 알려 줘. 응답이 끊기면 재제출하지 마.

**`LammpsWaterAgent` 지시문 확인·갱신**

```bash
W="uv run --no-sync python scripts/instructor/waterdemo_agent.py --config .local/geometry-instructor.toml"
$W status   # 읽기 전용: 버전·모델·HITL·도구
$W upsert   # agents/waterdemo/lammps_water.json으로 새 버전 생성, 재시도 없음
```

- 설정은 `project="waterdemo"`, `allow_writes=true`여야 한다. 도구 ID는 설정의 `tool_id`와 같은 루트에서 만든다.
- 호출·응답 JSON은 `--evidence`(기본 `.local/waterdemo-agent/`)에 남는다.
- 2026-12-07 v1 → v2: operation `f43dd440-53e7-4a60-8e40-a3b070a140a9` Succeeded, 모델·도구·HITL 동일.
- v2는 실행 전 `GetUserInput`으로 확인을 받는다. Copilot(MCP) 경로에서는 답할 수 없으므로(`SubmitResponseUserInput` 400)
  같은 세션을 Workbench에서 열어 답한다.

### Workbench Chat의 Science Orchestrator 점검(2026-12-07 오후, 강사 Workbench)

- 대상: 강사 Workbench(`f4qpfw6xwdd3e`) 오른쪽 Chat, GitHub 로그인 `HakjunMIN`, 프로젝트 `waterdemo`. 크레딧은 이 GitHub
  계정의 Copilot 사용량이며 Azure 비용과 합산하지 않는다. 참가자 Workbench의 GitHub 로그인·Copilot 사용 가능 여부는 확인하지 않았다.
- **에이전트 목록:** 새 채팅의 세션 대상 기본값은 `Copilot`이고 에이전트는 `Agent`·`Ask`·`Configure Custom Agents`뿐이다.
  입력창 왼쪽 아래 세션 대상을 `Local`로 바꾸면 `Agent`·`Ask`·`Plan`·`Science Orchestrator`가 보인다.
  VS Code 1.146은 `Local` 대상을 deprecated로 바꿨고 2027년 2월에 제거한다([GitHub Changelog 2026-11-16](https://blog.github.com/changelog/2026-11-16-vs-code-retires-the-local-harness-in-february-2027/)).
  제거 전에 `Copilot` 대상에서 이 에이전트가 보이는지 다시 확인한다.
- **정의 파일:** 플랫폼이 넣은 `/workspace/.github/agents/science-orchestrator.agent.md`(수정하지 않음). 미리보기가
  `Failed to parse frontmatter — Implicit keys need to be on a single line at line 3, column 1`을 표시한다(4행 `tools:` 뒤 공백 없음).
  `Copilot` 대상 목록에서 빠지는 원인으로 의심하지만 로그로 확인하지 않았다.
- **지시문과 도구 목록 불일치:** 본문은 에이전트 호출(`CreateConversation`·`CreateResponse`·`SubmitResponseUserInput` 등)·`SubmitToolRun`·
  기존 에이전트 재사용을 금지하고, 새 에이전트를 HITL Disabled로 만들며 Engine 시작 전 사용자 승인을 요구한다.
  frontmatter `tools:`에는 금지된 `CreateConversation`·`CreateResponse`·`SubmitResponseUserInput`·`SubmitToolRun`과
  `CancelResponse`·`CancelToolRun`·`DeleteAgent`가 남아 있다. Workbench 설정 `Discovery-Studio > Mcp > Platform`이 꺼져 있어
  Engine 등 플랫폼 도구는 점검 범위 밖이었다.

| 실행 | 설정 | 질문 | 관측 | 시간·크레딧 |
|---|---|---|---|---|
| S1 | 사용자가 먼저 실행, 채팅 제목 "현재 실험 상태". 세션 목록에 남지 않아 세션 대상·에이전트·원문 미확인 | 진행 상황 | `discovery-context.json` 읽기 → `ListInvestigations` → `ListToolRuns`×2. 최신 계산 Succeeded, 종료 11:39:59 KST, 약 4분 19초(③ 잡 02:35:40–02:39:59Z와 같은 시각), 실행 중 계산 없음, 최신 세션 `waterdemo-r1207a`(Created). Engine 상세는 Platform MCP가 필요하다고 안내 | 1분 29초, 11.6 |
| 오발송 | ⇧⌘Enter로 `Copilot` 대상·`Allow all` 채팅이 열림 | S2와 같음 | Ask User 실패, 답변 없음 | 7.1 |
| S2 | `Local` + Science Orchestrator + Default permissions | waterdemo README 질문 A | 9단계. `ListInvestigations`·`GetInvestigation`·`ListToolRuns`·`GetToolRunStatus`(HTTP 500 `ToolRun.Status.Unavailable`)·로컬 `file_search`. 세션 → `216-e7164e` 대응, 최신 실행 `af6daa3e271b44e89bfb238c3cebcbd6` Succeeded(세션과의 연결은 확인 불가). 파일 읽기 도구가 없어 Step·Temp·TotEng 미보고. 생성·계산 없음 | 2분 1초, 12.4 |
| S3-1 | S2와 같음 | 질문 B | 도구 호출 없이 예제 위치·성공 기준·제약·계획 방식(A/B/Hybrid)을 되물음 | 22초, 8.4 |
| S3-2 | S2와 같음. 도중 사용자가 `Allow all`로 전환 | 질문 C | 조회 도구 5개를 각각 Allow Once. `Allow all` 전환 뒤 저장된 `ListAgents` 결과를 로컬 `node -e`로 2회 읽음(확인 없음, Azure 호출 아님). 기존 자원 표 + 7단계 Hybrid 계획(CPU 계산은 4단계만, 5단계는 기록 완결성 게이트), 새 역할은 "미생성 제안" | 3분 9초, 18단계, 9.5 |

- 합계 49.0 크레딧(Copilot). S1·S2·S3의 모델 표시는 `GPT-6.1 Sol`이다(오발송 채팅은 미확인). Discovery 쪽 생성·계산은 없었다. 기존 인프라의 상시 비용은 별개다.
- 권한은 점검 뒤 `Default permissions`로 되돌리고 화면에서 확인했다.
- S1의 최신 실행 시각은 ③ 잡과 같다. S2의 `af6daa3e…`가 그 실행인지는 ID로 대조하지 않았다.
- **위임 예시는 넣지 않았다.** Science Orchestrator 지시문이 에이전트 호출·계산 제출을 금지하고,
  ①~③의 통과 증거(응답 ID·실행 1회)는 가운데 세션에만 남는다.
- 12-07 오전 참가자 Workbench의 Chat 모델은 `Discovery Foundry / Gpt-5.4`로 표시됐다(F10). 이 모델을 고를 때의 과금 주체는 확인하지 않았다.

### 00~04 소재 실습 리허설(2026-12-04, 강사 CLI·MCP 경로)

`waterdemo`가 아니라 팀 프로젝트 `pmd4626r-a`, Tool·Bookshelf `pmd4626r`, 기존 `cpuv5`에서 실행했다.
별도 설정을 사용했고 기존 `.mcp.json`은 덮어쓰지 않았다. 증거는 작업트리의
`.local/labs-00-04-20261204-1501/`에 보관한다. 이 디렉터리의 실제 계정 설정·결과를 학생 ZIP이나 Git에 넣지 않는다.
`summary.json`은 단계별 판정, `final-service-state.json`은 최종 서비스 응답,
`evidence-sha256.json`은 보관 증거 31개의 해시다. 아래 최초 검증의 조회 시각은 15:39 KST(06:39 UTC)다.
이후 01 복구 시도는 별도 기록으로 구분한다.

| 실습 | 관측 결과 | 판정 범위 |
|---|---|---|
| 00 연결 | `doctor`와 생성된 stdio MCP의 initialize·도구 목록·프로젝트·에이전트·사용량 조회 성공 | 강사 연결 확인. 학생 Copilot UI·게스트 격리는 미검증 |
| 01 근거 검색 | KB 생성 Succeeded, 문서 3/3 전처리·실패 0. 이후 Supercomputer 인덱싱 Failed, 인덱싱 진행률 0% | 검색 미실행·citation 없음. 문서 처리 완료를 전체 인덱싱 성공으로 취급하지 않음 |
| 02 실험 설계 | 실제 VM에서 공통 restart 생성·다운로드 후 800/400-step 계획 생성 | 동일 restart, timestep 0.0025/0.005, 물리 시간 2, 2 CPU·4 GiB·GPU 없음 |
| 03 계산·검토 | 실제 비교 작업 Succeeded, 원시 로그 다운로드·독립 재분석·그림 생성 | `numeric_valid=true`, `scientific_verdict=supported`, issues 없음 |
| 04 Engine | 팀 프로젝트 ARM Failed, 에이전트·Investigation 목록 비어 있음. 완료 manifest 검사에서 중단 | 서버 Task·Engine은 생성·시작하지 않음. 배포 복구 및 승인 갱신 필요 |

01의 실패 operation은 `indexingrun769a09dd99dcbe387df0459075f3cab6`이다.
06:29:46 UTC에 `InternalServerError` / `Internal.Unhandled`를 관측했고,
서버 메시지는 `Indexing failed during Supercomputer indexing.`이었다.
correlation ID는 `d3ec6a18-4cef-4f44-8d4c-ba599a0dba37`이다.
15:39 KST까지는 같은 접수 journal을 보존했으며 새 인덱싱·유료 검색을 제출하지 않았다.
문서 전처리 성공과 인덱싱 실패를 분리하고, 서버 내부 실패 원인은 아직 확정하지 않는다.

공통 초기 상태 준비 작업은 `7f1c8e34c5834a8184f3e77b78478157`,
비교 작업은 `cf7100d6e25247dab21b425624a7b88c`다. 계산을 재제출하지 않고 기존 operation을 조회했다.
실제 256-atom LJ restart의 SHA-256은
`2c895bb962692e17e71c4494281a156af2aea17edea84e849824fc05c2221151`이다.
원시 로그와 보고서는 `실행 01/raw/`, `실행 01/report/`, 독립 재분석은 `재분석 01/`에 있다.

| timestep | 완료 step / 물리 시간 | 최대 정규화 에너지 변동 | 프로세스 시간 / LAMMPS Loop time |
|---|---|---|---|
| 0.0025 | 800 / 2 | 0.0001754390 | 1.8933초 / 0.228947초 |
| 0.005 | 400 / 2 | 0.0007033038 | 1.7938초 / 0.130728초 |

이 짧은 단일 seed 비교에서는 작은 timestep의 에너지 변동이 더 작았다. 온도는 **LJ 단위**이며 Kelvin이 아니다.
프로세스 시간은 시작 오버헤드를 포함하므로 LAMMPS 순수 계산 시간과 섞지 않는다.
실제 소재 물성·통계적 성능 우위·전체 수업 준비 완료의 증거로 확대 해석하지 않는다.

실행 중 드러난 어댑터 오류 네 가지를 회귀 테스트와 함께 수정했다.

- 서비스가 반환한 compact operation ID에 하이픈을 추가해 상태 조회가 404가 되던 문제: 원래 ID를 보존한다.
- Blob의 `hdi_isfolder=true` 디렉터리 marker를 파일로 내려받아 충돌하던 문제: marker만 제외하고 정상적인 빈 파일은 보존한다.
- KB에 서비스가 추가한 `indexerType=LGR` 태그 때문에 소유한 정의를 거부하던 문제: 요청한 태그는 대조하고 추가 태그는 허용한다. 변경·중복 태그와 추가 corpus는 계속 거부한다.
- Bookshelf의 실제 `indexingrun…` ID를 잘못된 UUID 길이 제한으로 거부하던 문제: 접두사 있는 operation 이름을 허용하되 HTTPS·호스트·KB·API 버전 범위 검사는 유지한다.

최초 KB 생성은 관리형 SQL Hyperscale Gen5 20 vCore·Search 등 실제 과금 리소스를 만들었다.
SQL은 최종 조회에서 Online, zone redundancy 사용, HA replica 1개였다.
기존 Bookshelf에 대한 무료 작업으로 취급하지 않는다. [유지 기간·비용](costs.md)과 별도 수동 정리가 필요하다.
Bookshelf 및 supercomputer Log Analytics 조회는 Network Security Perimeter에 거부됐다.
격리된 사용자 kubeconfig로 Kubernetes 읽기도 시도했지만 nodes·pods·events 권한이 거부됐다.
AKS의 Running이나 API `/readyz` 응답만으로 인덱싱 워크로드가 정상이라고 판단하지 않는다.
읽기 가능한 로그 경로에서 위 correlation/operation을 조사해야 하며,
작은 `cpuv5`의 메모리 부족이 원인이라고 추정만으로 단정하지 않는다.
진단을 위해 정책·네트워크를 완화하거나 역할·nodepool 크기를 늘리지 않았다.
마지막 사용량 조회는 active/pending job 모두 0이며 이번 초기화·비교 작업은 Succeeded,
인덱싱은 Failed다. Engine은 시작하지 않았다. 공유 AKS나 관리형 인프라는 임의 중지·삭제하지 않았다.
이번 소스 수정은 이전에 만든 waterdemo r4 ZIP에 자동 반영되지 않는다.

### 01 인덱싱 복구 조사(2026-12-04)

증거는 `.local/lab01-recovery-20261204-1546/`에 별도로 보관한다.
원래 실패한 하위 작업은 `790aff92e59e41418bad86baef11a0e2`이며 컨테이너 종료코드는 1이었다.
동일 corpus의 명시적 재시도에서도 하위 작업 `dd74803487ac44a3993ce897387a889d`가 실패했다.
이번에는 실행 직후 로그를 확보하여 실패 지점을 확인했다.

- 인덱서는 `dataset_language=en`, `regex_english`, `en_core_web_md`로 실행됐다.
- 전처리 결과 JSON 세 개를 실제로 읽고 17개 text unit에서 명사구를 추출했다.
- `tune_graph` → `prune_graph` → `numpy.percentile`에서 빈 edge 배열을 처리하지 못해
  `IndexError: index -1 is out of bounds for axis 0 with size 0`가 발생했다.
  파이프라인은 7.87초 만에 종료코드 1로 끝났다. 메모리 부족이나 스케줄링 실패라는 증거는 아니다.
- 재시도 correlation은 `88ffe7ca-974e-43ea-9bcd-5e9d2562964d`다.
  API는 첫 시도와 같은 `indexingrun769a09dd99dcbe387df0459075f3cab6` ID를 재사용했다.
  첫 실패 스냅샷과 재시도 요청 시각·하위 작업 ID를 따로 보존했다.

같은 CPU pool의 진단 작업 `d818706fd39e46c5a00986193e06d41b`에서는
workload identity 토큰 발급, 관리형 Blob 목록, 모델 metadata 조회가 HTTP 200이었고
SQL 사설 주소의 TCP 1433 연결도 성공했다. 이 진단 자체가 모델 추론·SQL 전체 권한을 검증한 것은 아니다.
NSP에는 기존 고객 subscription 허용 규칙이 있었다. 역할·방화벽·NSP·VM 크기를 바꾸지 않았다.
AppLens와 로그 조회 권한이 제한됐지만, 승인 없는 AKS Reader 부여나 관리자 자격 증명으로 우회하지 않았다.

한국어 중심 v1과 영어 명사구 추출의 불일치를 줄이기 위해, 같은 TXT 세 개에 영어 설명을 추가한
v2 corpus를 만들었다. 한국어 설명·질문과 교육적 한계는 유지하며 한·영 절을 독립 근거로 세지 않는다.
기존 Blob의 v1 해시를 대조하고 ETag 조건부 교체 후 v2 해시를 다시 확인했다.
인프라를 바꾸거나 같은 실패 입력을 반복 제출하는 대신 변경된 corpus로 한 번 검증한다.
`corpus-v2/`에 변경·인덱싱·검색 증거를 보관하며, 전체 인덱싱 성공 전에는 유료 검색을 허용하지 않는다.
서비스의 빈 그래프 예외 처리 자체를 수정한 것은 아니며, 다른 언어·다른 corpus의 지원 범위로 일반화하지 않는다.

**복구 결과:** 하위 작업 `8543173c51374516babba617c5803297`은 Succeeded다.
같은 영어 추출 설정에서 노드 21개·edge 64개의 그래프를 만들었으며 임베딩과 SQL 저장까지
10개 단계가 모두 성공했다. 인덱서 파이프라인 시간은 30.86초다.
16:28:44 KST에 Bookshelf operation과 KB의 Succeeded,
처리 문서 3·실패 0·전체 3·진행률 100%를 확인한 뒤 한국어 질문 한 건을 제출했다.
상태 조회의 로컬 ReadTimeout은 기존 operation 조회를 재개했으며 업로드·인덱싱을 다시 제출하지 않았다.

검색 `search0-c66cf0a9-d4da-4edd-bd2f-30a85de1118d`도 Succeeded이며
답변 passage 1개와 `nve-limits.txt`·`md-basics.txt`의 실제 Blob URL 인용 2건을 반환했다.
다만 API가 `FileCitation`을 반환하고 offset을 생략하여 기존 어댑터가 `startOffset` KeyError를 냈다.
어댑터와 타입을 수정해 미제공 offset을 `null`로 보존하고, 기존 offset 제공 형식과 잘못된 범위 검사도 유지했다.
같은 검색 journal로 기존 결과만 다시 읽었다. 새로운 유료 검색을 만들지 않았다.
문서 인용은 확인했지만 답변의 모든 문장에 정확한 인용 위치가 제공된 것은 아니다.
`[Data: Sources (...)]` 미해결 표식은 그대로 남겨 검토 대상으로 구분한다.
이 복구는 **강사 CLI의 01 완료**이며 학생 UI·게스트 권한이나 04 Engine 완료를 뜻하지 않는다.
16:39 KST에 새 제출 없이 KB와 검색 operation을 다시 GET해 Succeeded·3/3·100%·`FileCitation` 2건을
재확인했고(`live-reverify.json`), 업로드 후 Blob 해시가 리포의 `sources.json` 해시와 일치함을 대조했다.

### 고급과정 계산기하 리허설(2026-12-04, 강사 CLI 경로)

[고급과정 실습](../../labs/advanced-geometry/README.md)을 기존 도구 `pmd4626r`, 노드풀 `cpuv5`, 고정 이미지 digest로 실행했다.
새 이미지·도구·권한·네트워크 변경은 없었다. command는 `python3 -I /inputs/geometry.py --input /inputs --output /outputs` 하나만 추가 허용된다.

| 프리셋 | operation | 플랫폼 | 원격 실행 시간 | C0 | C1(≤2.0) | C2(≤2.0) | 로컬 재검증 |
|---|---|---|---|---|---|---|---|
| random (15,500개) | `b5583252b7354b73ba7acb12c021f28b` | Succeeded | 23.4초, Python 3.14.7 | refuted | no_counterexample_found(최대 1.924) | no_counterexample_found(최대 1.053) | verified |
| extreme (27개) | `08c9566743d6457680a5380ed6d594ba` | Succeeded | 6.8초, Python 3.14.7 | refuted | refuted(n=80, 3.113, DT=부채꼴) | no_counterexample_found(최대 1.041) | verified |

- 제출 08:08Z, 두 작업 모두 약 10분 안에 Succeeded. 대부분 노드 기동 대기(NotStarted)였다. 수업에서는 시작 직후 제출한다.
- 원격 비율은 같은 프리셋의 로컬 실행(Python 3.9·3.11)과 소수 6자리까지 같았다(seed 고정, 정수 술어).
- Shapely 2.2.0/GEOS 3.14.1 로컬 대조: extreme 비퇴화 27개 모두 Delaunay 일치. n=80에서 정확 구현 565ms, GEOS 0.9ms.
- 증거: `.local/geometry-20261204-1708/`(`request.json`, `receipt.json`, `status.json`, `raw/`, `verification.json`, `bench-extreme.json`, `SHA256SUMS`).
- 한계: Copilot Chat 프롬프트 응답과 학생 계정 권한, CGAL 선택 과제는 검증하지 않았다.
- 이 절은 v1(강사 CLI 경로) 기록이다. 현재 실습은 아래 Discovery 경로를 쓴다.

### 고급과정 계산기하(Discovery)

[고급과정 실습](../../labs/advanced-geometry/README.md)은 **외부 문헌 → 가설 → 실험 → 독립 검증 → 판정**을 한 Workbench 세션에서 진행한다.
학생은 **Discovery Studio → Projects → `waterdemo` → More actions → Open in workbench**로 연다. 이 경로라야 Workbench의 GitHub Copilot Chat이 연결된다.
Discovery 에이전트 요청은 모두 가운데 Session에서 보낸다. 학생이 Discovery 실행에 CLI나 Copilot의 Discovery MCP를 쓰지 않는다(Copilot Chat Configure Tools에서 끈다).

**리소스(프로젝트 `waterdemo`)**

| 종류 | 이름 | 연결 | 정의 |
|---|---|---|---|
| 에이전트 | `GeometryScoutAgent` | 모델 web_search(외부 문헌) | `agents/geometry/scout.json` |
| 에이전트 | `GeometryLibrarianAgent` | KB `geometry-notes` | `agents/geometry/librarian.json` |
| 에이전트 | `GeometryPlannerAgent` | KB `geometry-notes` + `geometry-literature` | `agents/geometry/planner.json` |
| 에이전트 | `GeometryRunnerAgent` | 도구 `geometry-search-cpu`(노드풀 `cpuv5`) | `agents/geometry/runner.json` |
| 에이전트 | `GeometryCriticAgent` | KB `geometry-notes` + 세션 공유 파일 | `agents/geometry/critic.json` |
| Bookshelf KB | `geometry-notes` | asset `pmd4626r-common/geometry-corpus`, 3/3 | `scenarios/geometry-mwt/knowledge/` |
| Bookshelf KB | `geometry-literature` | asset `pmd4626r-common/geometry-literature`, 7/7 | `scenarios/geometry-mwt/literature/` |
| 저장소 스킬 | `discovery-geometry`, `geometry-paper-card`, `geometry-preregistration` | 학생이 `geo-lab/.github/skills/`에서 `/workspace/.github/skills/`로 복사 | `.github/skills/` |
| 서드파티 스킬 | `sympy`, `scientific-critical-thinking`(K-Dense-AI, MIT), `azure-microsoft-discovery`(MicrosoftDocs) | 학생이 고정 커밋에서 설치. 저장소에 커밋하지 않는다 | [0-2](../../labs/advanced-geometry/00-setup.md#0-2-터미널에-실습-저장소와-스킬-준비) |

`waterdemo`는 DAS 프로젝트가 아니라 Discovery 프로젝트 스킬 목록이 `400: Skills cannot be listed in a non-DAS project.`로 실패한다.
그래서 스킬은 Workbench의 GitHub Copilot Chat이 읽는 `.github/skills/`로 제공한다.

**진행자 준비(수업 전날, 진행자 계정)**

```bash
S="uv run --no-sync python scripts/instructor/geometry_discovery.py --config .local/geometry-instructor.toml"
az aks start -g mrg-dscmp-sc-discovery-swc-1t9u4q -n aks-dscmp-1t9u4q   # 도구 실행과 KB 색인 모두 AKS Running 필요
az storage blob upload-batch --auth-mode login --account-name stdiscovery462649swc \
  -d pmd4626r-common --destination-path geometry-literature -s scenarios/geometry-mwt/literature/inputs --overwrite
$S --kb geometry-literature kb-create && $S --kb geometry-literature kb-index   # 7/7·100% 확인 전 수업 금지
$S agents                         # 다섯 에이전트 Upsert → Succeeded
$S status                         # KB 2개, 에이전트 5개 상태
uv run --no-sync python -c "import json; from discovery_lab.geometry import validate_spec, spec_digest; s=json.load(open('scenarios/geometry-mwt/research/controlled.json')); validate_spec(s); print('spec ok', spec_digest(s)[:8])"
```

- storage asset `geometry-literature`는 Blob 경로 `pmd4626r-common/geometry-literature`를 가리키는 ARM 리소스로 먼저 만든다(2026-12-07 생성).
- 에이전트 정의를 바꾸면 `$S agents --only <role>`로 해당 에이전트만 다시 배포한다. 학생 Workbench에서는 **F1 → Developer: Reload Window** 후 목록에 반영된다.
- 학생이 저장소와 스킬을 받으려면 변경을 `main`에 push해야 한다.
- 마지막 점검: `spec ok 7b65f545`, AKS `powerState=Running`, cpuv5 노드 1대 Ready. 첫 Runner 요청은 노드 기동으로 10분 가까이 걸릴 수 있다.
- 수업 후 `az aks stop -g mrg-dscmp-sc-discovery-swc-1t9u4q -n aks-dscmp-1t9u4q`. 진행자 관리자 계정도 이 AKS에 kubectl 권한이 없다(Forbidden). 권한을 넓히지 않는다.

**controlled 기대값(진행자만 보관, 학생에게 미리 주지 않음)**

controlled.json(spec `7b65f545`, seed 20261207)의 family·n별 최대 W(DT)/W(MWT). 로컬 재생은 Mac 2.6초, Workbench 터미널 7.7초.

| family | n=20 | n=40 | n=60 | n=80 | 최대 비율 witness의 `dt_is_fan` |
|---|---|---|---|---|---|
| pushed | 1.403419 | 2.002519 | 2.567810 | 3.113401 | True |
| near_circle | 1.143001 | 1.107268 | 1.134149 | 1.095301 | False |
| uniform | 1.838887 | 1.974947 | 2.560871 | 3.106031 | False(bbox 세로/가로 0.84~0.98) |

- max W(GT)/W(MWT)는 1.0064~1.0206. 판정 C0·C1 refuted, C2 no_counterexample_found.
- **핵심 관찰:** uniform witness는 부채꼴이 아닌데도 n=60·80에서 C1을 깬다. "부채꼴 DT만 2배를 넘는다"는 기제 가설은 이 자료로 기각된다. 학생이 사전등록 카드의 기각 조건으로 직접 판정해야 한다.
- extreme 기준: n=80, 3.1134014853027026, 부채꼴 꼭짓점 76. 3-2 임계 n 예시 명세(seed 7)는 spec `a93f6849`, n=40에서 처음 2.002519.

**Workbench 검증 기록(2026-12-07, 관리자 계정, 세션 "볼록다각형(convex polygon)에서 Delaunay…")**

| 단계 | 응답 ID | 결과와 관찰 |
|---|---|---|
| Scout | `resp_03fe2e465ba69c22006b1682991fb08190858326da72aac990` | 약 1분 30초, web_search 4회, Sources 6. 1987 Algorithmica(10.1007/BF01840358) 저자를 Levcopoulos·Krznaric로 잘못 표기(실제 Levcopoulos·Lingas). 1996 IPL DOI를 "찾지 못함"(실제 10.1016/0020-0190(95)00200-6). 2025 IEEE Access(10.1109/ACCESS.2025.3626029)를 새로 찾음 |
| Planner | `resp_03fe2e465ba69c22006b16851e753481909e8477c4cb03c0de` | 약 4분 30초, KB 두 개 검색, Sources 9. 자료 ID를 `geo-1`처럼 축약. lit-lingas1986 요약에서 근거 없는 "GT/MWT 유계" 가설 도출. 제안 명세는 `validate_spec`을 통과했지만 uniform box=1000이 n=60·80에서 `RuntimeError: could not sample a strictly convex polygon` |
| Runner controlled #1 | `resp_03fe2e465ba69c22006b1687e2d7ec8190b997fd7e3e176113` | Runner v3. 도구 실행 10:12:18~10:15:40Z, 종료 코드 1. 에이전트가 SPEC JSON을 큰따옴표 문자열로 감싸 wrapper가 Python `SyntaxError`로 시작 전에 실패. 응답 헤더는 Completed. 재시도하지 않음 |
| Runner controlled #2 | `resp_03fe2e465ba69c22006b168ad4819c819095703503ec50f6ed` | Runner v4, `run_controlled_r2.py`. 전송 10:21:43Z, 최종 답변 10:31:00Z(9분 20초, 15 steps). 도구 실행 10:23:58~10:24:29Z, 탐색 elapsed 4.567 s(python 3.14.7). spec `7b65f545`, completed true, self_check_issues 없음, C0·C1 refuted, C2 no_counterexample_found, 최대 3.113401484728904(n=80). 12칸 모두 위 기대값과 소수 6자리 일치. 계산 뒤 UpdateResourceDetails → ShareResource → PreviewResource ×2 → WriteResource에 약 6분 |
| Copilot Chat 스킬 | (Copilot Chat, Discovery 응답 아님) | Workbench 터미널에서 0-2 스킬 6개 설치 성공(10:38:40Z). `/geo` 입력 시 실습 스킬이 목록에 표시. `/scientific-critical-thinking`으로 4-4 감사 1회: 1분 20초, 단계는 Read skill scientific-critical-thinking → Read skill postech-geometry-discovery(자동) → Read memory, 승인 요청·Discovery 도구 호출 없음, 응답 하단 `GPT-6.1 Sol • 10.5 credits`. 일부러 넣은 기제 단정과 "C2 참"을 정확히 지적 |

- 수정: Runner 지시문과 2-4 요청에 SPEC을 `r'''…'''`로 넣으라는 규칙을 추가하고 `agents --only runner`로 재배포(v4). 종료 상태가 확인된 실패라 파일 이름 `run_controlled_r2.py`로 한 번만 다시 보냈다.
- Runner 요청은 Workbench 확인 대화상자 없이 바로 실행된다. 보내기 버튼이 승인이다.
- 응답 헤더 `assistant Completed`는 도구 실패와 무관하게 표시된다. 본문의 종료 코드와 Agent Logs Raw Log로 판단한다.
- 같은 대화에서 같은 스크립트 이름을 다시 쓰면 도구가 계산 제출 전에 거부한다(비용 없음). 재전송 시 `_r2`를 붙인다.
- 출력은 `discoveryoutputs/waterdemo/<investigation-slug>/<conversation-id>/toolOutputs/<id>/`에 저장된다. 최종 답변 아래 Generated files 카드(controlled 8개)에서 미리보기, Show in project data, Download all을 쓴다.
- Workbench 컨테이너는 시작 때 `/workspace/.github/`에 `copilot-instructions.md`(과학 요청은 Discovery MCP 사용을 강제), `agents/science-orchestrator.agent.md`, 스킬 `ask-discovery`·`ask-discovery-engine`을 넣는다. Copilot Chat Configure Tools에는 `discovery-agents`가 보였다(검증 시점에는 체크 해제, 도구 미로드). 학생 안내는 "켜져 있으면 끈다"로 했고, `postech-geometry-discovery` 스킬에 Copilot Chat에서 Discovery 도구·기본 스킬을 쓰지 않는다는 규칙을 넣었다. Copilot은 이 스킬을 자동으로 읽었다.
- Copilot Chat 스킬은 `/workspace/.github/skills/`에서만 읽힌다. 0-2의 `cp`는 새 스킬이 `main`에 push된 뒤에만 성공한다.
- 이전 세션 `geo-adv1207w`의 extreme 요청(`resp_269278240070407989fe970b27b43a75`)은 `An unexpected error occurred`(correlation `22acc303-167b-4ccb-b147-859757df2e24`)로 끝났다. 원인은 진행자가 02:47Z에 AKS를 stop한 것이었다.

### 고급과정 계산기하 Discovery API 리허설(2026-12-04, 과거 기록)

아래는 강사·Copilot CLI/MCP를 사용한 과거 리허설의 증거다. 현재 학생 절차가 아니며, 학생이 이 경로로 Discovery 실험을 제출하지 않는다.

[고급과정 실습](../../labs/advanced-geometry/README.md)은 프로젝트 `waterdemo`의 세 에이전트와
도구 `geometry-search-cpu`(Supercomputer `cpuv5`)를 사용한다.

**리소스**

| 항목 | 값 |
|---|---|
| 도구 | `rg-discovery/providers/Microsoft.Discovery/tools/geometry-search-cpu`, v1.0.1, 1 CPU·2 GiB·GPU 0, 이미지 `postech-materials-md:geometry-20261204` |
| 에이전트 | `GeometryLibrarianAgent`(KB), `GeometryRunnerAgent`(도구), `GeometryCriticAgent`(KB). 정의는 `agents/geometry/*.json` |
| 지식베이스 | `geometry-notes`(Bookshelf `pmd4626r`, storage asset `pmd4626r-common/geometry-corpus`), v2 corpus 3/3, 100% |
| 수업용 investigation | `geo-workshop`. 학생(팀)마다 대화 1개를 직접 만든다 |
| 출력 위치 | `stdiscovery462649swc/discoveryoutputs/waterdemo/<investigation>/<conversation>/toolOutputs/<id>/` |

**진행자 준비(수업 1일 전)**

```bash
tools/geometry/build.sh geometry-20261204          # 이미지 빌드·자체 시험
az acr login -n acrdiscovery462649swc
docker push acrdiscovery462649swc.azurecr.io/postech-materials-md:geometry-20261204
az rest --method put --body @tools/geometry/tool-definition.json \
  --url "https://management.azure.com/subscriptions/<sub>/resourceGroups/rg-discovery/providers/Microsoft.Discovery/tools/geometry-search-cpu?api-version=2026-02-01-preview"
az storage blob upload-batch --auth-mode login --account-name stdiscovery462649swc \
  -d pmd4626r-common --destination-path geometry-corpus -s scenarios/geometry-mwt/knowledge/inputs --overwrite
S="uv run --no-sync python scripts/instructor/geometry_discovery.py --config .local/geometry-instructor.toml"
$S status
$S kb-create && $S kb-index   # 각각 약 10분, kb-index는 완료까지 기다린다. 3/3·100% 전 수업 시작 금지
# 로컬 시간 초과로 끊기면 재제출하지 말고: $S --operation <runId> kb-wait
$S agents                                    # 세 에이전트 Upsert → Succeeded
$S --investigation geo-workshop investigation
```

- 도구 PUT은 Accepted → Succeeded까지 약 80초 걸린다. 에이전트는 도구를 ID로만 참조하므로 도구를 바꾼 뒤 `agents --only runner`를 다시 실행한다.
- KB 재색인은 같은 runId를 재사용한다. corpus를 바꾸면 Blob 해시를 `sources.json`과 대조한다.
- 학생 설정은 `config/geometry.example.toml`을 복사해 `setup` → `doctor --agent GeometryRunnerAgent`로 확인한다.

**리허설 결과(진행자 계정, 2026-12-04)**

| 단계 | 경로 | ID | 결과 |
|---|---|---|---|
| random 프리셋 | 강사 스크립트 | 도구 실행 `28998f172d32418b8d0223610e99aef2` | Succeeded, 로컬 docker 결과와 바이트 단위 동일 |
| extreme 프리셋 | 강사 스크립트 | 응답 `resp_febe7d7d…`, 도구 실행 `7756922259024815955cada3f6b905c9` | Succeeded, n=80·3.1134014853027026, `geometry verify` verified |
| 0-2 에이전트 표 | Copilot CLI 1.0.120 | 대화 없음(읽기 전용) | PASS, 71초 |
| 0-3 대화 생성 | Copilot CLI | `5c9d29ff-b4e8-4dda-b88b-2f7bee854e2d`(`geo-ghcptest`) | PASS |
| 1-2 Librarian | Copilot CLI | `resp_145df9342ebe4d20ae2a04c8734fc066` | 수치 누설 없음. 명세 필드를 지어냄 → 지시문 수정 |
| 1-2 Librarian 재시험 | 강사 스크립트 | `f0baba19-3ca6-4991-8757-1f703134280d`, `resp_3edc1a9a723c4ff8b3a0c2320fc90efb` | PASS, KB에서 명세 형식을 검색하고 지어내지 않음 |
| 3-2 custom 명세 | Copilot CLI | 응답 `resp_afcb4bdd6e0e4570a825a31c74896751`, 도구 실행 `a517f16316654e59a2adc12a5716c86e` | Succeeded(1 CPU, 계산 1.5초, 제출~완료 약 4분). n=38~41 비율이 로컬 기준선과 같음, C1 처음 깨지는 n=40 |
| 4-1 Critic | Copilot CLI | 대화 `9f98c019-5104-4b61-852d-26f202cf1de2`, `resp_14dc0ed3795d4b08904501d044eabda0` | PASS. `GetResourceContext`·`PreviewResource`로 extreme 결과를 읽고 n=80·3.1134014853027026·`dt_is_fan` 인용 |

- Copilot CLI 비용: 단계당 7~37 AI Credits. 대부분 `GetResponse` 반복 조회 비용이라 조회 간격을 늘렸다(Runner 3분 뒤 2분 간격).

- Copilot이 waterdemo용 `postech-engine` 스킬을 잘못 고른 사례가 있어 `postech-geometry-discovery` 스킬을 추가했다.
- 도구를 2 CPU → 1 CPU로 낮췄다(계산이 단일 프로세스). 노드 1대(할당 가능 3 CPU)에서 동시 3건이 돈다.
  노드풀 최대 수는 올리지 않는다. 수업은 대화당 3~4명 팀으로 운영하고 재제출을 막는다.
- 첫 제출은 노드 기동으로 약 10분 걸릴 수 있다. 수업 시작 10분 전에 random 프리셋을 한 번 제출해 노드를 깨운다.
- 증거: `.local/geometry-discovery-20261204/`(`provision*/`, `ghcp/`, `remote-*/`, `run-custom-a517.json`, `tool-put-v101.json`).

**한계**

- 참가자(비관리자) 계정 경로는 검증하지 않았다.
- `SubmitResponseUserInput`이 400을 반환해 에이전트 HITL을 끄고, 승인은 Copilot 쪽에서 받는다.
- 에이전트는 도구 실행 ID를 모른다. "Tool execution started at" 시각으로 `ListToolRuns(reverse)`와 대조한다.
- LLM 답변은 실행마다 다르다. 문서의 통과 기준으로 판정하고 문장 일치를 요구하지 않는다.

### 고급실습 2 섬유 발수 데모 운영 기록(2026-12-24, 진행자 Workbench)

[고급실습 2](../../labs/advanced-textile/README.md)를 Workbench의 GitHub Copilot으로 녹화하면서 확인한 장애와 조치다.
도구 실행 ID는 `ListToolRuns`와 `GetToolRunStatus`로 확인했다.

| 증상 | 근거 | 원인 | 조치 |
|---|---|---|---|
| 인덱싱 Failed, "couldn't confirm whether your tool run was submitted" | 인덱싱 tool run `acfc65d9…` | Supercomputer AKS의 power state가 Stopped였다. 정지 주체는 활동 로그로 확인하지 못했다 | AKS를 시작한 뒤 같은 지식베이스를 다시 인덱싱했다. 재실행 `e0eb3630…` Succeeded |
| 이미지 pull 실패 "Failed to pull container image" | 사전 점검 `f399aa49…` | ACR 방화벽에 AKS LB IP를 넣었으나 노드 서브넷은 NAT Gateway로 나간다 | ACR IP 규칙에 NAT Gateway 공용 IP를 허용했다. 기존 규칙은 유지했다 |
| `SyntaxError: Non-UTF-8 code starting with '\x8b'` | 사전 점검 `c812ef03…` | MCP 스키마 설명과 달리 플랫폼은 `encodedFile`을 gunzip하지 않는다 | gzip 없이 평문 UTF-8을 base64로 보냈다. `92d2940b…` Succeeded |
| `mkdir: invalid option -- 'n'` | 임시 도구 사전 점검 | command를 셸 없이 토큰으로 나눠 실행한다. `;`, `>`, `&&`가 동작하지 않는다 | 셸 문법이 필요한 처리는 inline 스크립트 안에 넣는다. 공식 lammps-cpu 정의는 그대로 사용했다 |
| LAMMPS 본 실행 exit code 1, Lost atoms | `f582b769…` | 원자가 z 상단 경계 밖으로 빠져나가 1,900개가 1,899개로 줄었다 | `fix cap all wall/reflect zhi EDGE`를 추가하고 상자를 키운 뒤 스모크부터 다시 실행했다. `4b00219e…` Succeeded |
| Workbench 입력창에서 여러 줄 프롬프트가 점점 들여써짐 | s07 녹화 | Shift+Enter 뒤 이전 줄의 들여쓰기가 다음 줄에 누적된다 | 줄 앞 공백 없이 입력하고 전송 전에 들여쓰기를 확인했다 |

- 공식 `lammps-cpu` 정의의 command에는 리디렉션과 `tail`이 이어지지만 셸 없이 실행되어 Python 인자로만 넘어간다.
  녹화에서는 inline 스크립트가 결과 파일을 `/output`에 직접 썼다.
- 녹화에서는 lammps-cpu 이미지를 태그로 등록했다. 태그는 다른 이미지를 가리킬 수 있으므로 운영에서는 ACR digest로 등록한다.
  `python -m discovery_lab.textile --render-tool`은 저장소 이름이 다르거나 digest가 없는 `image_uri`를 거부한다.
- 실패한 run은 자동으로 재제출하지 않았다. 원인을 확인하고 조치한 뒤 새 run을 제출했고 실패 run ID도 근거 표에 남겼다.

## 진행 중

| 상황 | 조치 |
|---|---|
| 검색·계산·Engine 시작 | 대상 프로젝트·도구·조건·과금을 확인하고 명시적으로 승인 |
| NotStarted/Running | 기존 operation 조회, 재제출 금지 |
| HTTP 403 | 역할·Blob 범위와 네트워크/DNS·실제 출구 IP를 구분해 확인, 자동 권한 확대·방화벽 개방 금지 |
| 공개 접근 변경 후에도 Disabled | 적용 정책과 공식 예외를 확인하고 중단, 설정 반복 변경·정책 우회 금지 |
| HTTP 500 또는 접수 불확실 | journal·request/operation ID 보존, 실제 서버 작업과 대조 |
| 숫자 실패·로그 누락 | 보고서에 근거 부족으로 남김, 모델 문장으로 성공 처리 금지 |
| Engine 중지 미확인 | Active일 수 있음을 알리고 서버 상태와 활성 계산을 별도로 추적 |

15개 제출의 대기·콜드 스타트·실제 계산 시간을 따로 기록한다.
기존 CPU pool의 최대 노드 수를 임의로 올리지 않는다.
예산 알림·CLI 플래그·프롬프트는 강제 과금 차단 장치가 아니다.

## 수업 종료·수동 정리

Engine의 관측 상태 Inactive와 모든 활성 계산의 terminal 상태를 각각 확인한다.
학생 PC 종료만으로 서버 종료를 간주하지 않는다.
요청/receipt/상태/원시 로그/수치 보고서/Task·asset provenance와 KB citation을 먼저 보관한다.

리소스 삭제는 진행자가 [정리 절차](cleanup.md)를 검토해 별도 승인한 뒤 수동 실행한다.
자동 삭제 일정은 기본으로 만들지 않는다. Bookshelf 고정비는 사용하지 않는 동안에도,
진행자가 실제 삭제를 완료할 때까지 발생한다. 기존 공유 리소스는 삭제 대상이 아니다.
Storage 네트워크 변경은 자동 정리에 포함하지 않는다. 진행자가 공유 사용자와의 영향을 확인한 뒤
실습용 IP 규칙·공개 접근 변경만 수동 정리하고 기존 private endpoint·DNS는 유지한다.
