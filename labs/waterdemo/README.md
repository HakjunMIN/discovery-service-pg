# waterdemo: 기존 에이전트로 물 216분자 계산하기

참가자는 **새 에이전트를 만들지 않고** `waterdemo`의 `LammpsWaterAgent`를 사용한다.
이 실습은 `materials-md`의 256원자 Lennard-Jones 비교 실험과 다르다. 그 실험의
입력·restart·팀 설정을 여기에 사용하지 않는다.

2026-12-04 강사 API 리허설에서는 기존 에이전트 응답·파일 쓰기/읽기와 물 216분자 계산을 확인했다.
기준 작업 `496c3789a69a42908c638a962bf584dc`는 2000 step을 완료했고,
마지막 온도는 약 282.19 K, 총에너지는 약 -2011.06이었다.
이는 **강사 계정의 기준 결과**이지 참가자 계정의 Copilot·Workbench 통과 증거가 아니다.
참가자는 아래 ①~③을 자신의 경로에서 확인하며, 이 작업 ID를 자신의 실행 결과로 제출하지 않는다.

## 0. 새 실습 폴더 준비하기

필요한 도구는 [VS Code](https://code.visualstudio.com/download), GitHub Copilot을 쓸 수 있는 개인 GitHub 계정,
[Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), [uv](https://docs.astral.sh/uv/getting-started/installation/)다.
진행자가 제공한 학생 ZIP을 새 폴더에 풀고 `pyproject.toml`이 보이는 폴더를 VS Code로 연다.
저장소 복사본으로 진행할 때도 동일하다. VS Code에서 개인 GitHub 계정으로 로그인한 뒤 터미널에서 다음을 실행한다.
PowerShell과 macOS 터미널에서 명령은 같다. Python을 직접 설치하거나 가상환경을 활성화하지 않는다.

```bash
uv venv --python 3.12
uv pip sync --python .venv requirements.lock
uv pip install --python .venv --no-deps -e .
```

진행자가 **따로 제공한 읽기 전용 설정**을 이 폴더의 `.local/workshop.toml`로 저장한다.
ZIP만 받았다면 `.local` 폴더를 만들고 설정을 전달받아야 한다. `project = "waterdemo"` 및
`allow_writes = false`인지 확인한다. 다른 팀 설정이나 공용 VM의 다른 사용자 로그인 세션을 쓰지 않는다.

## 연결 확인: 내 계정으로 로그인하기

아래 `<…>`는 진행자가 알려 준 값으로 바꾼다. 최초 확인은 읽기 전용이다.

```bash
az login --tenant "<MCAPS-테넌트-ID>"
az account set --subscription "<실습-구독-ID>"
az account show --query "{tenant:tenantId,subscription:id,user:user.name}" -o table
az account get-access-token --tenant "<MCAPS-테넌트-ID>" --scope https://discovery.azure.com/access_as_user --query expiresOn -o tsv
uv run --no-sync python -m postech_lab setup --config .local/workshop.toml
uv run --no-sync python -m postech_lab doctor --config .local/workshop.toml --agent LammpsWaterAgent --json
```

토큰 명령은 만료 시각만 표시한다. Cloud Shell에서 `unsupported MSI token audience`가 나오면
인증된 Workbench 또는 개인 사용자로 로그인한 로컬 CLI를 사용한다. 포털에서 프로젝트가 보이는 것,
토큰 발급, 에이전트 조회, 에이전트 **실행**은 각각 다른 확인이다. `doctor`는 작업을 시작하지 않는다.
`setup` 후 VS Code Copilot의 MCP 서버 목록에서 `postechDiscovery`를 확인한다. 질문에
“`postechDiscovery`로 내 프로젝트 이름을 확인해 줘. 변경이나 계산을 하지 마.”라고 입력해
`GetProject` 호출과 `waterdemo` 응답을 확인한다. 도구 내역이 없으면 Copilot 자체 답변이다.

**로그인한 브라우저에서 기존 프로젝트 찾기** (12월 4일 Edge에서 확인):

1. [Discovery Studio](https://studio.discovery.microsoft.com/)에 개인 실습 계정으로 로그인하고 왼쪽 **Projects**를 연다. `waterdemo` 행의 워크스페이스를 확인한 뒤 **More actions for waterdemo → Open in workbench**를 선택한다. `Opening Preview experience` 화면에 `waterdemo`와 배정된 워크스페이스가 표시되는지 확인한다.
2. `No projects created yet.`라면 **New project를 누르지 않는다.** 대신 **Workspaces**에서 배정된 워크스페이스를 선택한다. 여기도 비어 있다면 로그인 계정과 테넌트를 확인한다. 어느 경로든 `vscode.dev/discovery`가 열리면 그 탭이 **Discovery Workbench**다.
3. 처음에는 `Microsoft Discovery` 확장이 Microsoft 로그인을 요청할 수 있다. 주소와 확장 이름을 확인하고 같은 실습 계정으로 직접 로그인한다. Workbench 왼쪽 아래 **계정(Accounts)** 메뉴에서 본인의 **이메일 전체와 `(Microsoft)`**를 확인한다. Edge 프로필이나 Studio 표의 `Created By`는 이 계정이 아니다. 조직 관리자 동의나 디바이스 등록을 요구하면 중단하고 진행자에게 알린다. 비밀번호·MFA 코드는 공유하지 않는다.
4. Workbench의 **Projects** 화면이 나오면 `Workspace:`가 맞는지 확인하고 `waterdemo` 카드(**Open project waterdemo**)를 연다. **Actions for waterdemo**는 카드 열기 버튼이 아니다. 다른 프로젝트나 **Delete project**를 선택하지 않는다. 목록이 그대로면 프로젝트 진입 성공으로 기록하지 말고, 현재 화면과 오류 문구(있다면)를 진행자에게 알린다.

기록에는 **어느 계정의 어떤 경로**에서 확인했는지 구분한다. Studio 로그인, Workbench 프로젝트 표시,
Copilot의 에이전트 조회는 서로 다른 증거다. `doctor --json` 실패 시 `checks.errors`를 확인한다.
`GetAgent`가 403이면 **그 CLI 사용자**의 권한을, 500이면 실패 시각·도구·요청 ID(있을 때)를 전달한다.
CLI가 다른 계정이면 오류를 참가자 Workbench의 결과로 기록하지 않는다. **실제로 사용할 경로에서
기존 에이전트를 확인할 수 없으면 질문·파일 쓰기·계산을 제출하지 않는다.**

## ① 에이전트에서 응답 받기 — 파일·계산 없음

프로젝트가 `waterdemo`인지 확인하고 **기존 `LammpsWaterAgent`**를 선택한다.
Copilot에서는 진행자가 배정한 대화 이름과 아래 질문을 주고, `postechDiscovery`의 `CreateResponse`를
호출하기 전에 대상과 비용을 확인·승인한다. `GetResponse`에서 같은 대화·응답 ID의 실제 답변을 읽는다.
기본 설정은 읽기 전용이다. Copilot에서 직접 질문하려면 진행자가 대화 실행을 승인하고 해당 설정을
배포해야 한다. 쓰기 도구가 보이지 않으면 임의로 켜지 않는다. 대신 Workbench/Studio 대화 실행이
별도로 허용된 경우만 같은 개인 계정과 배정된 대화로 진행한다. 새 대화나 다른 참가자의 대화를 사용하지 않는다.
①에서 파일·계산 도구 승인 요청이 뜨면 승인하지 않는다.

> 물 216분자 계산에 필요한 입력과 예상 출력 파일을 한 문장으로 설명해 줘. 지금은 파일을 만들거나 계산 도구를 실행하지 마.

**통과:** 참가자 자신의 계정으로 해당 에이전트의 서버 응답을 받았다. 대화/응답 ID와 답변을 기록한다.
에이전트 목록 조회, GitHub Copilot 자체의 답변 또는 스크립트 생성만으로는 통과가 아니다.

## ② Discovery가 쓴 작은 파일을 참가자 브라우저에서 열기

`LammpsWaterAgent`에는 Discovery 내장 파일 기능(`WriteResource`·`GetResourceContext`·`PreviewResource`)이
있다. `WriteResource`는 **경로 없이 파일 이름만** 받으며 영문·숫자·`.`·`_`만 쓴다(하이픈 `-`와 `/` 불가).
파일은 프로젝트 출력 저장소의 `<프로젝트>/<investigation>/<대화 ID>/writes/<파일명>`에 저장되고,
에이전트는 `discovery://resources/<스토리지 컨테이너>/paths/writes/<파일명>` 형태의 URI로 알려 준다.
`<실행ID>`는 이번에만 쓰는 영문·숫자 값으로 바꾼다(예: `r1204a`). 개인 정보는 넣지 않는다.
새 도구 배포나 계산으로 대신하지 않는다.

> WriteResource로 `probe_<실행ID>.txt` 파일 하나에 `waterdemo <실행ID>` 한 줄만 저장해 줘. 같은 이름이 있으면 중단해. 계산 도구는 실행하지 마. 저장 후 GetResourceContext의 정확한 discovery:// URI와 visible 여부, PreviewResource로 읽은 실제 내용을 알려 줘.

참가자가 자기 계정으로 Studio 또는 VS Code 웹에서 **그 파일을 다시 열고 실제 한 줄을 대조**한다.
기록할 것: discovery:// URI, 기대한 내용과 읽은 내용, 사용한 브라우저 네트워크. SAS가 포함된 URL은 공유하지 않는다.
에이전트가 채팅에 내용을 표시하거나 참가자 PC에서 직접 업로드한 것은 Discovery 쓰기의 증거가 아니다.

- **쓰기 실패**(`Access to the storage account was denied` 등): 실행 주체의 Blob 권한과 **그 실행 환경**의 DNS·443 경로를 확인한다. 워크스페이스 ID에 이미 있는 역할을 다시 부여하지 않는다.
- **쓰기 성공, 브라우저만 실패:** 참가자 Blob 읽기 권한과 브라우저의 VPN/VNet·방화벽·CORS를 확인한다. 승인된 VNet 안의 VM에서 브라우저를 쓰는 것은 **사용자 쪽 경로만** 바꾼다.

②가 실패하면 ③은 실행하지 않는다. 진행자에게 **쓰기와 읽기 중 어디에서** 막혔는지 전달한다.

## ③ `lammps-water-cpu` 계산 1회 — ①·② 통과 후에만

에이전트가 제시한 프로젝트, 도구, `cpuv5` 노드풀, 물 **216분자** 입력 및 출력 위치를 확인하고
진행자의 계산 비용 승인 후 **한 번만** 제출한다. 기존 팀의 계산을 재사용하거나 취소하지 않는다.

> `lammps-water-cpu` 도구로 검증된 물 216분자 번들을 `cpuv5` 노드풀에서 한 번만 실행해 줘. 스크립트는 다음 한 줄만 실행해야 해: `import subprocess,sys; sys.exit(subprocess.call(['python3','/opt/water216/run_water216.py','/app/outputs','2000']))`. 입력 파일을 새로 만들거나 수정하지 마. 도구 실행 승인이 필요하면 기다려. 작업 ID를 남기고, 끝나면 `summary.json`의 마지막 온도와 총에너지, 생성된 파일 목록을 알려 줘. 응답이 끊기면 재제출하지 마.

입력(`water216.data`, `in.water216`)은 도구 이미지 안의 `/opt/water216/`에 미리 검증해 두었다.
에이전트가 LAMMPS 입력을 직접 쓰게 두면 결합 계수 누락 같은 오류로 실패하는 일이 리허설에서 반복되었으므로,
위 프롬프트처럼 **번들 실행 한 줄만** 시킨다. 이는 입력 조건을 고정하기 위한 것이며 도구 실행 승인을
생략하는 지시가 아니다. 입력 파일을 달라고 되물으면 현재 승인된 대화에서 "`/opt/water216` 번들을 그대로 써"라고 답한다.
번들이 없거나 확인 질문에 답할 수 없는 경로라면 중단하고 진행자에게 알린다. 새 입력 생성이나 미검증 클라이언트 전환으로 우회하지 않는다.

**통과:** 같은 작업 ID에서 `Succeeded`를 확인하고, 실제 LAMMPS 로그와 저장된 결과 파일(CSV·그래프 등)을
참가자 경로에서 열 수 있다. Copilot에서는 `GetToolRunStatus`로 **그 ID**를 조회한다. 채팅의 `Completed`,
스크립트 asset, 계산 미제출 상태의 그래프는 계산 완료 증거가 아니다. ②까지 통과했는데 ③에서 막혔다면
`cpuv5` 할당/대기 상태, **이미지를 실제로 가져오는 ID의** `AcrPull` 권한, 이미지 pull·작업 로그,
계산 노드에서 Blob으로 나가는 경로 순으로 확인한다. 레지스트리가 저장소별 권한 방식이라면
`AcrPull`을 추가하는 대신 그 이미지 저장소에 적용되는 pull 권한을 확인한다.
