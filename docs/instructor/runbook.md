# 진행자 운영·인계

## 수업 시작 전

기존 환경을 쓰는 참가자는 [waterdemo 3단계](../../labs/waterdemo/README.md)부터 진행한다.
최초 점검에는 `project="waterdemo"`인 읽기 전용 설정을 전달한다(진행자의 로컬 `.local/waterdemo.toml`;
학생은 자기 실습 폴더의 `.local/workshop.toml`로 저장). 토큰·다른 팀 설정은 전달하지 않는다.
12월 4일 리허설에서는 Studio의 `Projects`가 `No projects created yet.`로 보였지만,
`Workspaces`에서 배정된 워크스페이스를 선택하고 **Workbench의 Microsoft Discovery 확장에 로그인**하니
`Projects`에 `Open project waterdemo`가 표시됐다. 이 경우 새 프로젝트를 만들거나 추가 역할을 주지 않는다.
이 기록은 카드가 표시됐다는 증거다. 카드를 연 뒤 에이전트를 선택했는지, 답변을 받았는지는 각각 별도로 기록한다.
재로그인 후에는 Studio에서도 `Projects`에 `waterdemo`가 표시됐다. 이 경우 행의 **More actions for waterdemo → Open in workbench**를 사용한다.
`Opening Preview experience`가 열리면 대상이 `waterdemo`와 배정된 워크스페이스인지 대조하고 Workbench가 열릴 때까지 기다린다.
목록의 `Created By`는 프로젝트 생성자이지 현재 로그인 계정이 아니며 `Succeeded`도 계산 결과가 아니다.
①에는 참가자별 승인된 조사·대화 이름, ②에는 작은 파일을 쓸 수 있는 서비스 도구와 출력 asset/경로,
③에는 물 216분자 입력을 준비한다. `stc-discovery-swc`라는 Discovery 등록 이름만으로
실제 Blob 컨테이너나 쓰기 경로를 추정하지 않는다.
복구 후 Copilot 대화 실행을 승인한다면 참가자 권한과 대화 소유권을 확인한 뒤, 진행자가 별도의
`allow_writes=true` 설정을 배포하고 참가자는 `postechDiscovery` 서버를 재시작한다. 이 설정은
대화 전용 권한이 아니므로 전체 자동 승인을 켜지 않는다. ①에서 `CreateResponse` 한 건에만 명시적으로
승인하고 `GetResponse`로 읽는다. 파일 쓰기와 계산은 각각 ②·③의 승인을 따로 받는다.
진행자가 자기 계정으로 확인한 결과를 참가자 통과로 기록하지 않는다. 세 단계의 증거는
각각 **에이전트 응답 ID**, **서비스가 쓴 파일을 브라우저에서 읽은 내용**, **계산 ID·Succeeded·로그·결과**다.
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
  단, ①~③ 모두 **강사 관리자 계정 + API 경로**로만 검증했다. 참가자 계정 Workbench 경로는 미검증.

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

### 고급과정 계산기하(Discovery, 2026-12-04)

[고급과정 실습](../../labs/advanced-geometry/README.md)은 waterdemo와 같은 구조로 동작한다.
Copilot → `postechDiscovery` MCP → 프로젝트 `waterdemo`의 에이전트 3개 → 도구 `geometry-search-cpu`(Supercomputer `cpuv5`) 순서다.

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
