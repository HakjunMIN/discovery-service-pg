# 참가자 접근과 팀 경계

학생은 개인 Entra 계정으로 로그인한다. 진행자 credential, Storage key, SAS, 서비스 계정을 공유하지 않는다. 게스트 초대와 그룹 가입은 실제 명단을 확인한 진행자가 처리하며, 이 코드는 게스트를 자동 초대하지 않는다.

`.local/groups.json`은 `{ "team1": "<Entra group object ID>", ... }` 형식이다. 세 팀의 그룹 ID는 서로 달라야 한다. `groups_file`을 생략하면 인프라만 계획하며, **학생 접근은 준비되지 않은 상태**다.

## waterdemo 실행 전 진단

**포털/ARM 조회, Discovery 대화 실행, Blob 쓰기·읽기는 서로 다른 검사다.** 대상은 팀 프로젝트가 아니라
허가받은 `waterdemo` 참가자다. [학생용 3단계](../../labs/waterdemo/README.md)의 ①부터 같은 계정으로 확인한다.
공유 프로젝트의 Contributor는 자기 대화만 사용할 수 있는 역할이 아니다. 기존 자료와 참가자 접근 범위가
승인되지 않았다면 수업에 개방하지 않는다. [공식 프로젝트 RBAC 안내](https://learn.microsoft.com/azure/microsoft-discovery/how-to-configure-project-rbac)를 따른다.

| 주체 | 확인할 범위와 최소 권한 | 통과 근거 |
|---|---|---|
| 참가자 | MCAPS 게스트 객체 → `waterdemo` 프로젝트. 필요한 `Microsoft Discovery Project Contributor - Preview`는 **별도 관리자**가 해당 프로젝트에 부여한다. 역할 할당을 위임받은 권한은 본인 실행 권한이나 자기 역할 부여 허가가 아니다. | 참가자 계정으로 기존 `LammpsWaterAgent`의 대화/응답 ID 확보 |
| 새 에이전트를 만드는 작성자 | 실제 작성 계정의 프로젝트 권한에 더해, 사용할 공유 도구의 `Microsoft Discovery Tools Reader - Preview`, 모델 배포의 `Microsoft Discovery Chat Model Reader - Preview`, 참조할 storage container/asset 권한을 **각 리소스 범위**에서 확인한다. | 승인된 도구·모델을 선택할 수 있음. 기존 에이전트 대화 성공으로 대체하지 않음 |
| 서비스의 파일 작성자 | Workspace/agent/compute에서 **실제로 사용하는 ID**에 출력 Blob 쓰기 권한과 네트워크 경로가 있어야 한다. 워크스페이스 ID의 `Storage Blob Data Contributor`를 확인했다면 중복 할당하지 않는다. | 고유 내용의 파일이 지정 출력 asset에 실제 생성됨 |
| 참가자 브라우저 | 자기 출력 Blob 읽기 권한, 승인된 네트워크 경로, 해당 웹 출처의 CORS. CORS는 RBAC·방화벽을 대체하지 않는다. | Studio/VS Code 웹에서 같은 파일을 열어 내용 일치 |

사용자가 **리소스 테넌트에 로그인한 뒤** `az ad signed-in-user show --query id -o tsv`로 실행 객체를 식별한다.
홈 테넌트 객체 ID나 이메일 문자열로 대체하지 않는다. 아래는 관리자의 **조회 전용** 명령이다.
`condition`, 그룹·상속 역할 및 해당 역할의 `dataActions`/`notDataActions`도 확인한다.
정확한 역할 이름이 목록에 없다고 모든 유효 권한이 없다는 뜻은 아니다. 조회 권한 부족은 미확인으로 남긴다.

```bash
az role assignment list --assignee "<실행자의 MCAPS 객체 ID>" --include-groups --include-inherited --scope "<waterdemo 프로젝트 ARM ID>" --query "[].{role:roleDefinitionName,scope:scope,condition:condition}" -o json
```

지정 운영자가 **직접** 실행할 경우, 별도 관리자가 객체와 범위를 확인한 후 해당 프로젝트의
**액세스 제어(IAM) → 역할 할당 추가**에서 Project Contributor를 부여하고, 전파 후 그 사용자가 ①을 수행한다.
기존 에이전트 실행만을 위해 Tools Reader·Chat Model Reader까지 추가할 필요는 없다. Storage asset을
목록에서 선택하는 권한(Discovery Storage Container Reader)과 결과 내용을 읽는 권한(해당 **Blob 컨테이너**의
Storage Blob Data Reader)은 별도다. 학생이 직접 업로드하지 않는 ②를 위해 Blob 쓰기 권한을 주지 않는다.

12월 3일 대조 결과: 지정 운영자에게 보인 것은 조건부 RBAC 관리자 역할이고 프로젝트 Contributor는 보이지 않았다.
반면 **이 점검을 실행한 CLI는 다른 사용자**로, 상속된 Discovery Platform Administrator가 있고
Discovery 사용자 토큰(`access_as_user`) 발급도 성공했다. 이 계정도 `GetProject`와 `GetComputeUsage`는 성공하고
`GetAgent(LammpsWaterAgent)`는 HTTP 500이었다. 지정 운영자의 프로젝트 역할 누락과 작성 계정의 500은
별개다. 학생에게 작성자의 넓은 역할을 복사하거나, 500을 근거로 역할을 늘리지 않는다.

### 게스트 권한 관측(2026-12-07)

- 대상: 게스트 `<강사 소유 게스트>#EXT#@mngenvmcap462649.onmicrosoft.com`(실습 테넌트 `Contoso`). 브라우저 ①②③ 통과([runbook](runbook.md#참가자-브라우저-리허설2026-12-07-게스트-계정)).
- 보유 역할: 리소스 그룹 `Microsoft Discovery Platform Contributor`, Storage Account/Blob Data Contributor, 워크스페이스 RBAC Administrator 등.
  위 표의 최소 권한(`Project Contributor - Preview`)보다 넓다. **이 통과는 최소 권한 경로의 증거가 아니다.** 최소 권한 게스트로 ①②③을 따로 확인한다.
- 프로젝트 격리 미충족: Studio `Projects`에 워크스페이스의 모든 프로젝트(`testp1`, `pmd4626r-a`, `waterdemo`)가 보였다.
- 세션 격리 미충족: Workbench `Shared sessions`에 강사 리허설·다른 실습 세션 8개가 모두 보였고, 참가자의 첫 질문도 즉시 목록 맨 위에 공개됐다.
  학생 README에 "다른 사람 세션을 열지 않는다"를 넣었고, 진행자 세션은 `instructor-…` 이름으로 구분한다. 권한 축소 전에는 공개 전제로 운영한다.

### Blob은 어느 위치에서 점검하는가

진행자는 결과 계정의 `blob` Private Endpoint NIC IP와 연결된 Private DNS A 레코드를 먼저 대조한다.
그다음 **실제 출발지별로** 아래 값을 기록한다. 호스트명은 평소 사용하는 `<계정>.blob.core.windows.net`이다.
사설 경로를 사용할 때에는 해당 PE IP로 해석돼야 한다. 승인된 공용 경로라면 실제 출구 IP와 허용 규칙을 대조한다.

| 출발지 | 확인 방법 |
|---|---|
| 참가자 브라우저가 실행되는 PC/승인된 VNet VM | 같은 호스트에서 `nslookup <Blob-host>`와 `curl -I --connect-timeout 5 https://<Blob-host>/`로 DNS·HTTPS를 확인하고, 브라우저에서 인증된 파일을 연다. 익명 HEAD의 400/403은 HTTPS 응답일 뿐 Blob 읽기 성공이 아니다. |
| Workspace/에이전트 | 승인된 실행 세션이나 서비스 운영자 진단에서 동일한 DNS·443 경로를 확인하고 ②의 실제 파일 쓰기로 검증한다. 관리형 Container Apps 환경에 인프라 서브넷이 표시되지 않으면 진행자 PC 결과를 대신 쓰지 않는다. |
| 계산 노드 | 승인된 계산 세션 안에서 동일한 이름의 DNS·443, 출력 mount/실제 Blob 결과를 확인한다. `cpuv5`가 PE와 같은 VNet이라는 사실만으로 노드의 DNS·라우팅·권한이 검증되지는 않는다. |

12월 3일 고객 Blob은 기본 거부, IPv4 허용 2개, VNet 허용 규칙 0개였다. Blob PE가 승인됐고,
해당 VNet의 Private DNS 링크와 A 레코드 → PE NIC IP 일치는 확인했다. 진행자 PC에서는 공인 IP로 해석됐다.
워크스페이스 관리 ID에는 결과 계정에 상속된 `Storage Blob Data Contributor`가 있었다. 관리형 Container Apps
환경에는 `infrastructureSubnetId`가 표시되지 않았다. Studio·VS Code용 CORS도 서비스 측 경로나 참가자 읽기의 증거는 아니다.
관리형 백엔드(Cosmos/Function Storage) 접속과 **고객 결과 Blob** 접속은 별도로 복구·검증한다.
반복 수업은 승인된 경로를 설계하며 임시 MCAPS 예외에 의존하지 않는다. 11월 13일 예외는 당일 18시까지였으며
이후에도 유효하다고 가정하지 않는다. `NetworkIsolation`은 생성 시 결정되며 기존 태그로 전환할 수 없다.

## Storage 네트워크 선행 조건

Discovery 연결 성공이나 Blob 역할 보유만으로 파일 전송이 가능해지지는 않는다.
학생 CLI는 개인 Entra 인증으로 Blob endpoint에 직접 입력을 업로드하고 결과를 내려받는다.
[공식 project storage 문서](https://learn.microsoft.com/en-us/azure/microsoft-discovery/how-to-configure-project-storage)에 따르면
Studio의 파일 열기·다운로드도 브라우저에서 Blob endpoint로 직접 접근하므로 Studio로 전환해도 네트워크 제약은 사라지지 않는다.

재사용 Storage는 처음에 `publicNetworkAccess=Disabled`여서 진행자 PC의 개인 인증을 사용한
읽기 전용 container metadata 요청도 네트워크 규칙에 의해 차단되었다.
**기존 Storage를 재사용한다. 반복 수업의 기준은 서비스 실행 환경과 참가자 양쪽에서 검증한 승인 경로다.**
별도 Storage는 생성하지 않고 배포·정리 코드가 공유 계정의 네트워크 설정을 자동 변경하지 않는다.

**정책 조건: 현재 테넌트의 상속된 Modify 정책은 예외가 없는 Storage 공개 접근을 `Disabled`로 변경한다.**
따라서 NAT IP 등록이나 `Enabled` 설정 시도만으로 접근이 열린다고 가정하지 않는다.
조직의 공식 예외 절차에서 정한 승인·조건을 충족하거나 기존 private endpoint에 도달하는 사설 연결이 필요하다.
임시 예외와 장기 정책 제외는 구분하며, 임시 예외의 사용 이력·기한·복구 책임을 확인한다.
배포·정리 코드는 정책을 비활성화하거나 공유 계정에 예외를 자동 추가하지 않는다.

2026-12-03 진행자 요청으로 접속지별 공인 IPv4를 허용 규칙에 등록하고 기본 거부를 유지했다.
최초 변경 후 IP 규칙만 반영되고 `publicNetworkAccess=Disabled`가 유지되었다.
이후 공식 임시 예외 절차와 기존 사용 이력을 확인하고 진행자의 명시적 승인으로 해당 Storage에만 예외를 적용했다.
이후 승인된 진행자 출구 IP 교체와 자택 출구 IP 추가를 적용했다.
현재는 `publicNetworkAccess=Enabled`, 기본 거부이고 명시적 IPv4 허용 규칙은 두 개다.
기존 private endpoint·Entra 인증·공유키/익명접근 금지 설정은 보존했다.
진행자 개인 Entra 인증으로 container·Blob 목록을 조회했고 실습 corpus 3개를 다운로드했다.
**이는 서비스 측 파일 쓰기, 학생 브라우저 읽기 또는 계산 노드 전송 성공을 의미하지 않는다.**
실제 주소·내부 절차·변경 전후 기록은 ignored `.local/` 운영 증거에만 보관한다.
네트워크 예외가 외부 학생의 테넌트 이용 허가를 대신하지 않으므로 해당 허가도 별도로 확인한다.

정책상 공개 endpoint 사용이 승인된 경우에도 모든 네트워크가 아니라
**선택한 네트워크와 IP만 허용**한다. 진행자가 변경 전 설정을 보관하고 다음 조건을 확인한다.

1. `publicNetworkAccess=Enabled`, `networkAcls.defaultAction=Deny` 상태에서 승인된 NAT 공인 IPv4 주소·범위만 IP 규칙에 추가한다. 변경 후 ARM 값을 다시 읽어 정책에 의해 `Disabled`로 바뀌지 않았는지 확인한다. **Disabled 상태에서는 IP 규칙만 추가해도 외부 접근이 열리지 않는다.**
2. 학생 PC의 내부 IP가 아니라 인터넷으로 나가는 실제 대학원·강의장 NAT IP를 사용한다. 사전 리허설 장소가 다르면 진행자 PC의 출구 IP도 별도로 필요하다. 실제 IP는 `.local/`에만 보관한다.
3. 현재의 `allowBlobPublicAccess=false`, `allowSharedKeyAccess=false`, HTTPS 전용 정책과 기존 private endpoint·DNS를 유지한다. 공개 endpoint 허용은 익명 파일 공개가 아니며, 개인 Entra 인증과 팀별 RBAC는 계속 필요하다.
4. 허용된 네트워크의 진행자·학생 PC와 Discovery 실행 환경에서 각각 실제 파일 전송을 확인한다. Discovery `doctor` 성공이나 IP 등록만으로 전송 성공을 간주하지 않는다.

12월 4일 오전에는 같은 진행자 CLI에서 실습 Blob `corpus/` 목록 조회도 `403 AuthorizationFailure`였다.
기본 거부·IPv4 규칙 2개·승인된 PE와 상속된 Blob 데이터 역할은 유지됐다. 전날의 다운로드로 오늘의
접속을 보증하거나, 403만으로 출구 IP 변경을 단정하지 않는다. 승인된 접속 위치·DNS와 데이터 역할을 함께 확인한다.
한시적 예외가 만료되면 공개 endpoint 접근이 차단될 수 있다. 수업은 예외 연장이 아니라 승인된 상시 경로를 검증한 뒤 시작한다.
실습 종료 후 결과를 보관한 다음 진행자가 다른 사용자의 변경·접속 요구를 확인하고
실습용 공개 접근·임시 예외·IP 규칙만 수동 정리한다.
공유 계정의 전체 설정을 과거 스냅샷으로 덮어쓰지 않는다.

## 팀별 권한

| 범위 | 그룹에 부여할 역할 |
|---|---|
| 자기 팀 Project | Microsoft Discovery Project Contributor - Preview |
| 실습 전용 Tool | Microsoft Discovery Tools Reader - Preview |
| 기존 Workspace의 정확한 `chatModelDeployments/{name}` | Microsoft Discovery Chat Model Reader - Preview |
| 기존 실행 nodepool | Azure Reader |
| 공통 Bookshelf | Microsoft Discovery Bookshelf Index Data Reader |
| 공통/자기 팀 Discovery storage container | Microsoft Discovery Storage Container Reader - Preview |
| 공통 입력 **Blob container** | Storage Blob Data Reader |
| 자기 팀 출력 **Blob container** | Storage Blob Data Contributor |

출력 metadata도 Reader로 제한하여 학생이 임의 Storage Asset 경로를 만들지 않게 한다. 공통 `inputs`, 팀별 `runs` asset은 진행자가 미리 만든다. 계정 전체 Blob Contributor, Platform Administrator/Contributor, 기존 Workspace 전체 Project Contributor는 부여하지 않는다.

Project 참조나 파일 경로 접두어는 Blob 권한 경계가 아니다. 개인 실행 UUID도 충돌 방지용일 뿐 같은 팀 구성원 사이의 보안 경계가 아니다. 이 실습은 공개 자료만 사용한다. 공통 compute의 서비스 identity가 갖는 권한까지 학생의 개인 Blob RBAC와 동일하다고 가정하지 않는다.

### 진행자 데모 계정의 추가 역할(고급실습 2)

[고급실습 2](../../labs/advanced-textile/README.md)의 녹화 데모는 진행자 계정 하나로 지식베이스 생성과 도구 실행을
모두 수행했다. Workspace 범위 역할만으로는 아래 두 호출이 403으로 거부되었다.

| 호출 | 거부 범위 | 부여한 역할과 범위 |
|---|---|---|
| Copilot의 지식베이스 생성 | Bookshelf 데이터 평면 | `bookshelves/<name>` 범위 Microsoft Discovery Platform Contributor |
| Copilot의 도구 실행(`SubmitToolRun`) | 리소스 그룹의 tool·supercomputer | 데모 리소스 그룹 범위 Microsoft Discovery Platform Contributor |

역할은 부여 직후 바로 반영되지 않는다. 도구 실행은 부여 약 1분 뒤 재호출이 통과했다. 이 역할은 진행자 데모 계정에만 부여한다.
참가자에게는 위 팀별 권한 표를 그대로 적용하고 Platform Contributor를 부여하지 않는다. 데모가 끝나면 두 할당을 회수한다.

출시 전 실제 외부 게스트로 자기 팀 조회·업로드·실행·Engine을 성공시키고, 다른 팀 Project/Blob 조회·수정 및 서비스 경유 다른 팀 asset 접근이 거부되는지 확인한다. 거부되지 않거나 Engine이 추가 metadata 쓰기 권한을 요구하면 수업 준비 완료로 표시하지 않는다. 넓은 Contributor 역할로 자동 우회하지 않고 최소 권한 또는 구조 변경을 별도 검토한다.
