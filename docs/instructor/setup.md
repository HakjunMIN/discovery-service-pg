---
title: 진행자 사전 준비
description: Discovery 실습의 고객별 환경과 검증한 도구를 준비하고 배포 범위를 확인하는 방법
---

## 고급실습 2 전용 환경

[섬유 발수 가공제 실습](../../labs/advanced-textile/README.md)은 아래 팀별 MD 리허설과 다른 환경을 사용한다.
조직별 전용 그룹에 Workspace, Supercomputer, CPU 풀, 프로젝트와 모델 배포가 모두
`Succeeded`인지 먼저 확인한다. 실패하면 배포 작업의 내부 오류와 correlation ID를 보존한다.
관리형 그룹에 역할이나 예외 태그를 임의로 추가하지 않는다.

GitHub Copilot을 사용하는 실습은 **Workspace 생성 요청**의 `tags`에
`discovery.workbench.enableGhcpAiFeatures`를 문자열 `True`로 넣는다.
확장 마켓플레이스도 사용할 때는 `discovery.workbench.enableExtensions`를 `True`로 설정한다.
두 태그는 프로젝트나 관리형 앱이 아닌 Workspace에 적용한다.

Workbench 접속 방식은 생성 전에 별도로 정한다. 사설 접속은 `NetworkIsolation=true`와
해당 VNet으로 연결되는 사설 경로가 필요하다. 인증된 공용 접속을 승인받은 데모만
**처음부터** `NetworkIsolation=false`로 생성한다. 기존 태그 값만 바꿔도 생성 당시의 네트워크는
바뀌지 않는다. [공식 Copilot 안내](https://learn.microsoft.com/azure/microsoft-discovery/how-to-copilot)에 따라
배포 후 Workspace 태그를 대조하고, Edge에서 프로젝트의 **Open in workbench**를 선택해
본인 GitHub 계정으로 로그인한다. 태그나 세션 `Ready`만으로 실제 Chat 응답을 대신하지 않는다.

1. [ACR 배포 정의](../../infra/textile-registry.bicep)는 [Bookshelf·색인 풀](../../infra/textile.bicep)과
   별도 승인 대상으로 관리한다. 기존 계산 풀 서브넷에
   `Microsoft.ContainerRegistry` [서비스 엔드포인트](https://learn.microsoft.com/azure/container-registry/container-registry-vnet)가 필요하다.
   기존 서비스 엔드포인트와 NAT를 유지하고 계산 서브넷 하나만 변경 대상으로 미리 검토한다.
   이 기능은 미리 보기다. ACR용 Private Endpoint와 병용하지 않는다.
2. Premium ACR의 공용 접근은 기본 거부다. `publisherIpv4`에는 승인한 기본 출구의 공인 IPv4를
   접두사 없이 전달한다. 예를 들어 회사 주소를 유지하면서 모바일과 자택 출구를 각각 승인받았다면
   `secondaryPublisherIpv4`에는 모바일, `tertiaryPublisherIpv4`에는 자택 공인 IPv4를 지정한다.
   생략한 선택 항목과 중복 주소는 규칙을 추가하지 않는다. 재배포할 때는 유지할 주소를 모두
   전달한다. 출구가 바뀌면 해당 주소만 재승인받아 교체한다. 통신사 대역은 허용하지 않는다.
   미리보기와 배포 후 ARM에서 승인한 `/32` 목록, 계산 서브넷 하나, 기본 거부, 우회·익명 pull·
   관리자 계정 비활성화를 확인한다. 같은 NAT 뒤에서는 IP만으로 사용자를 구분할 수 없다.
   게시자는 각 출구에서 인증 후 등록한 이미지 digest를 읽고, 노드는 별도로 `AcrPull`을 확인한다.
   ACR 규칙은 브라우저의 Blob 접근이나 Discovery 프로젝트 권한을 바꾸지 않는다.
3. 프로젝트 Blob은 비공개로 유지한다. Workbench Copilot이 OpenAlex에서 받은 CC BY PDF를
   Project data에 올리면 해당 폴더만 가리키는 Storage Asset으로 지식베이스를 만든다. 전체 프로젝트를 색인하지 않는다.
   OpenAlex 연결이 막힌 환경에서는 [출처 목록](../../scenarios/textile-dwr/knowledge/sources.json)의
   SHA-256과 일치하는 카드만 전용 corpus 경로에 저장하고 다시 읽어 검증한 뒤 대체 corpus로 쓴다.
   Bookshelf 데이터 평면은 Workspace 역할을 상속하지 않는다. 지식베이스를 만들 계정에 해당 Bookshelf 범위의
   Microsoft Discovery Platform Contributor가 있는지 미리 확인한다.
4. [에이전트 목록](../../scenarios/textile-dwr/agents.json)에 지정된 공식 커밋에서 필요한 다섯 디렉터리만
   준비한다. `bodoe`, `stat-agent`, `lammps-cpu` 도구 이미지는 각 `tools/<이름>/Dockerfile`로
   전용 ACR에 빌드하고 원격 digest로 등록한다. 도구별 설정의 `tool_id`와 `image_uri`에 같은 이름을 사용한다.
   예를 들어 LAMMPS 도구의 ARM ID는 `/tools/lammps-cpu`로 끝나며 이미지는
   `<registry>.azurecr.io/lammps-cpu@sha256:<검증한 값>`이다. 공식 `tool.yaml`의 정의 이름
   `lammpsCpu`는 그대로 두고 ARM 리소스 이름만 `lammps-cpu`로 정한다.

### 도구 등록 미리보기

도구별 설정에 `allow_writes = false`를 유지한다. 아래 명령은 Azure에 접속하지 않고
도구 하나의 등록 입력만 출력한다. `--execute`를 함께 사용할 수 없다.

```bash
uv run --no-sync python -m discovery_lab.textile --catalog .local/textile-preview/catalog \
  --agent lammps --config .local/textile-preview/lammps-cpu.preview.toml --render-tool
```

`bo-doe`와 `stat-agent`도 각자의 설정으로 출력한다. [도구 전용 Bicep](../../infra/textile-tools.bicep)의
`tools`에 세 JSON 객체를 배열로 전달하고 `homeRegion`에는 Discovery 제어 영역을 지정한다.
기존 그룹에서는 증분 모드로 `changes[].changeType`을 확인한다. 도구 3개 생성 이외에
예상하지 못한 변경이나 삭제가 있으면 중단한다. 같은 입력으로 전체 인프라를 다시 배포하지 않는다.

DOE 설계와 통계 검토의 실행 제한은 각각 20분이다. `lammps-cpu`는 공식 code environment를
그대로 사용하므로 에이전트가 `lammps_utils` 스크립트를 작성해 실행한다. 본 실행 전에 조건 하나로
짧은 스모크 테스트를 먼저 실행하게 하고, 조건 묶음 하나의 제한을 30분으로 정했다.
렌더링 단계에서 세 도구 모두 `max_resources`를 `min_resources`와 같게 맞춰 노드 하나의 CPU 2개로 제한한다.
이는 실측 시간이나 비용 상한이 아니다. 원격 실행 후 Tool Run과 로그에서 시간을 확인한다.
Workbench의 GitHub Copilot이 `CreateDiscoveryTool`로 같은 정의를 등록할 수도 있다.
이때도 이미지·타임아웃·자원 값을 위 렌더링 결과와 대조한 뒤 승인한다.

### 프로젝트 연결 미리보기

아래는 저장소 루트에서 실행하는 미리보기다. 실제 환경 설정과 기록은 `.local/`에만 둔다.

```bash
uv run --no-sync python -m discovery_lab knowledge prepare --config .local/textile.toml
uv run --no-sync python -m discovery_lab.textile --config .local/textile.toml \
  --catalog .local/textile-preview/catalog --agent lammps
```

프로젝트와 실제 연결 대상을 확인하고 승인받은 명령에만 `--execute`를 붙인다.
`knowledge prepare`는 KB 등록만 수행한다. 인덱싱, 검색, 외부 OAuth 동의, 계산은 포함하지 않는다.
등록 성공과 실제 Workbench에서의 도구 호출·이미지 pull·지식 그래프 검증은 각각 별도다.

HTTP 202는 접수다. 같은 설정과 원본 카탈로그, 등록 저널을 보존한다. 응답이 늦거나 유실되면
재등록하지 말고 아래처럼 `--status`로 기존 작업과 최종 등록 정의를 조회한다.
저널이 없거나 상태가 불확실하면 먼저 해당 프로젝트에서 operation ID와 에이전트를 대조한다.

```bash
uv run --no-sync python -m discovery_lab.textile --catalog .local/textile-preview/catalog \
  --agent lammps --config .local/textile-preview/lammps-cpu.preview.toml --status
```

### 진행자 실증과 참가자 확인

관리형 Workbench의 `Ready`와 브라우저 연결 성공을 구분한다. `Open in workbench`에서 연결 주소
검증 오류가 나면 주소를 직접 조작하지 않는다. 진행자는 별도 승인 후 Studio의 Projects에서 프로젝트
이름을 눌러 기본 웹 화면의 Shared Session을 확인할 수 있다. 기존 대화를 이어서 사용한다.
Studio의 Entra 계정, 웹 화면의 실제 작성자, GitHub Copilot 계정을 각각 확인한다. 작성자 표시명만으로
게스트 실행을 입증할 수 없다. 상태 조회 403을 이유로 모든 프로젝트에 상속되는 역할을 일괄 부여하지 않는다.

도구 실행 전 계획과 청구 조건을 대조한다. 메시지를 보내자마자 실행될 수 있다. `Ask permission`이
뜨면 실제 도구·노드풀·인수·마운트가 승인 범위와 같을 때만 해당 호출의 `Proceed`를 누른다.
`GetUserInput`의 `Confirmed`는 질문에 대한 답변이다. 에이전트가 승인을 요청했다고 답해도
실제 계산 도구와 코드가 표시되지 않으면 실행으로 기록하거나 요청을 반복하지 않는다.
`Confirmed`, Tool Run의 `Succeeded`, 응답의 `completed`, `ShareResource` 성공, Storage Asset의
경로 일치, 참가자의 실제 파일 열기, 독립 검산을 따로 기록한다. 도구가 ID를 답변에 제공하지 않으면
Agent Logs와 `ListToolRuns`에서 같은 프로젝트의 시각·도구·출력 경로를 대조한다.

기본 웹 화면에 Chat이 보이더라도 GitHub Copilot 답변을 받기 전에는 연동 성공이 아니다.
별도 VS Code 확장을 쓸 때는 승인받은 공개 정보만 전달한다. Project data에서
`Unable to access storage`가 뜨면 [Blob 경로와 읽기 권한](access.md#storage-네트워크-선행-조건)을
확인한다. 진행자의 원격 로그 검산은 참가자의 브라우저 열기를 대신하지 않는다.

## 팀별 MD 실습 기록

팀별 MD의 초기 상태를 준비할 때는 검증한 이미지 digest를 `--image-digest`로 전달한다.
인수가 없으면 `DISCOVERY_IMAGE_DIGEST`를 사용하고, 미설정 시에만 기존
`POSTECH_IMAGE_DIGEST`를 읽는다. 새 입력은 전체 에너지 기준, 단위와 restart 해시를
`DISCOVERY_` 표식으로 기록한다. 기존 `POSTECH_` 로그도 검증할 수 있지만 한 로그에
두 형식이 섞이면 거부한다. 이전 기록을 수정하지 않는다.

현재 상태는 **코드·로컬 계산·실행 이미지 게시 완료, 실습 인프라 배포·리허설 미완료**다.
학생의 Copilot을 인터페이스로 사용하고 실제 검색·계산·에이전트는 기존 Discovery에 연결한다.
기존 프로젝트, Workspace, 모델, CPU pool 설정은 변경하지 않는다.

## 승인할 구성

| 재사용 | 신규 실습 구성 |
|---|---|
| Workspace·수퍼컴퓨터·기존 CPU pool | 팀별 프로젝트 3개 |
| 고정 digest의 원본 LAMMPS 이미지 | 실행 오류 보정용 파생 이미지·제한형 MD 도구 |
| 기존 Storage account | 공통/팀별 Blob container·Discovery 등록·asset |
| 기존 chat model deployment | 팀별 Literature·Planner·Runner·Critic, 총 12개 |
| 검토한 기존 identity·PE subnet | Small Bookshelf 1개·교육 KB 1개 |
| 기존 VNet | 전용 Search subnet·별도 인덱싱 nodepool 필요 여부 검토 |

이 표는 승인 대상 구성안이며 생성 완료 목록이 아니다.
공식 Chemistry and Materials 스타터킷·Bookshelf researcher·LAMMPS·통계 검토 원칙을 선별 재사용한다.
전체 공식 카탈로그를 일괄 배포하거나 confirmation을 비활성화하지 않는다.

**Storage는 기존 계정을 재사용한다.** 처음에는 private-only였고 상속 정책이 공개 접근을
`Disabled`로 강제했다. 공식 임시 예외를 진행자 승인으로 해당 계정에만 적용하여
현재는 공개 endpoint·기본 거부·진행자가 승인한 출구 IPv4 두 개 허용 상태다
([접근 조건](access.md#storage-네트워크-선행-조건)).
학생 NAT IP는 아직 등록하지 않았다. 이 설정은 리허설 당시 상태이며 반복 수업의 전제가 아니다.
수업에는 [관리형 백엔드·고객 Blob·참가자별로 승인된 연결 경로](access.md#waterdemo-실행-전-진단)가 필요하다.
배포 도구는 기존 공유 계정의 정책·공개 접근·방화벽 설정을 변경하지 않는다. 별도 Storage를 생성하지 않는다.

**리허설은 첫 project의 `Failed` 상태에서 중단됐다(2026-12-03).** 최초 장애 조사에서
워크스페이스 관리 리소스 그룹의 Cosmos DB 2개와 Storage 3개는 공개 접근 `Disabled`이며
private endpoint가 없다. Container Apps 환경의 VNet 설정도 없고, Function의 Storage 403과
CogLoop의 Cosmos 방화벽 403이 관측됐다. 이는 백엔드 네트워크 장애의 근거지만,
프로젝트 실패의 유일한 원인이나 워크스페이스의 모든 과거 기능 실패까지 입증하지는 않는다.
**실습용 LAMMPS Tool 정의(1.0.0)는 이후 별도 승인으로 등록됐다.** Azure에서 `Succeeded`와
승인된 이미지 digest를 확인했다. 등록은 계산 실행이 아니다. VM·Engine 리허설은 하지 않았다.
Tool과 Small Bookshelf는 각각 독립 manifest에서 소유하므로 기존 전체 계획을 그대로 재실행하지 않는다.
**Small Bookshelf도 독립 배포됐다.** Azure 리소스와 생성 작업 모두 `Succeeded`이며,
진행자 Entra 인증으로 지식베이스 목록을 조회했다(HTTP 200, 0개). 문서 인덱싱·검색은 아직 실행하지 않았다.
정리 목표 시각은 12월 4일 00:30 KST다. 자동 삭제되지 않으며 유지하면 과금이 계속될 수 있다.
팀 A 프로젝트는 `Failed`, B·C는 미생성으로 팀 에이전트를 등록하지 않았다.
Azure 지원에는 진행자 로컬 배포 기록의 실패 correlation ID를 전달한다. 공용 프로젝트에 대신 등록하지 않는다.

사용자는 이 5개 공유 백엔드의 별도 수정 범위를 승인했다. 다만 공개 접근을 켜도 진행자 IP에
한정되지 않으며, 관리형 리소스 수정의 지원 여부와 임시 예외 자격은 확인되지 않았다.
2026-11-13 예외는 당일 18시에 만료됐다. 당시 Activity Log의 예외 작업은 지금 적용되는 승인이 아니다.
앞서 제출한 agentthread Cosmos DB 변경은 이후 완료됐다. 공개 접근은 `Enabled`,
IP 규칙은 비어 있고 로컬 키 인증은 비활성화돼 있다. 팀 프로젝트는 여전히 `Failed`이고
에이전트 목록 조회도 HTTP 500이다. 12월 3일 점검 시 `database` Cosmos와 관리형 Storage 3개는
공개 접근 `Disabled`였다. 반복 운영은 서비스·네트워크 담당자와 지원되는 영구 경로를 설계하며,
임시 예외 연장이나 관리형 계정의 공개 전환으로 해결하지 않는다.
배포 도구는 관리 리소스 그룹의 태그·네트워크 설정을 바꾸지 않는다.
12월 3일 승인된 진행자 출구 IP에서 실습 Blob 컨테이너 목록 조회와 corpus 다운로드가 성공했다.
12월 4일 오전 재점검은 [진행자 Blob 목록 조회 403](access.md#storage-네트워크-선행-조건)으로 중단됐다.
리허설 계산 목록은 비어 있지만 Investigation 조회는 HTTP 500이므로,
Blob 자료 아카이브만 완료되었으며 프로젝트 결과 export·Engine 정지는 확인되지 않았다.
완전한 export·Engine 정지를 확인한 것으로 처리하거나 삭제 검증을 우회하지 않는다.

## 실행 이미지 사전 확인

현재 원본 이미지의 `lmp -h`는 `libgomp.so.1`을 찾지 못해 종료 코드 127로 실패했다.
GNU OpenMP 라이브러리 파일은 존재하지만 로더가 요구하는 SONAME 링크가 누락되어 있었다.
[`Dockerfile.openmp`](../../tools/md/Dockerfile.openmp)는 기존 바이너리·라이브러리 교체나
패키지 다운로드 없이 이 링크 하나만 추가한다. 원본 이미지와 vendor 파일은 변경하지 않는다.

`APPROVED_BASE_IMAGE`에는 확인한 `registry/repository@sha256:...`,
`LOCAL_IMAGE_TAG`에는 기존 태그와 충돌하지 않는 새 로컬 이름을 지정한다.

```bash
docker build --platform linux/amd64 --network=none --pull=false \
  --build-arg BASE_IMAGE="$APPROVED_BASE_IMAGE" \
  -f tools/md/Dockerfile.openmp -t "$LOCAL_IMAGE_TAG" tools/md
docker run --rm --platform linux/amd64 --network none \
  --cpus 2 --memory 4g --entrypoint lmp "$LOCAL_IMAGE_TAG" -h
```

수정 이미지로 로컬 Docker에서 공통 restart 생성, 동일 물리 시간의 800/400-step 비교,
원시 로그 재분석까지 실행했다. 버전은 `22 Jul 2025 - Update 6`이며 필수 `lj/smooth/linear`를 제공한다.
이는 **Azure VM·Engine 검증이나 수업 성능 기준이 아니다.** preset은 candidate를 유지한다.
원본 이미지의 Miniconda 지원 종료 예고 경고도 남아 있으므로 장기 운영 적합성을 보증하지 않는다.

실습 전용 파생 이미지는 승인받은 별도 ACR repository/version tag에 게시했다.
게시 기록과 **레지스트리에서 확인한 digest**는 진행자의 `.local/image-publication.json`에 보관한다.
게시된 digest로 로컬 계산도 다시 수행했지만 Azure VM·Engine은 시작하지 않았다.
최종 배포 계획에는 이 원격 digest를 사용한다. 새 버전은 게시 대상을 다시 승인받고
원본 태그를 덮어쓰지 않는다. 로컬 image ID를 확인 없이 원격 ACR digest로 사용하지 않는다.

## 적용 전 확인

1. [비용 계획](costs.md)에 따라 실제 SKU, HA·instance 수, 유지 기간과 변동 사용량을 계산한다.
2. 최신 ARM 결과를 `.local/`에 보관한다. 기존 리소스의 상태·endpoint·image digest가 바뀌면 재계획한다.
3. Bookshelf 전용 subnet, UAMI의 같은 지역·Blob 권한, provider별 quota와 네트워크 정책을 확인한다.
4. `config/instructor.example.toml`을 바탕으로 실제 설정과 근거를 작성한다. 모르는 비용이나 quota를 0/통과로 넣지 않는다.
5. 전체 변경·가격·가정을 검토하고 정확한 plan hash를 승인한 뒤에만 적용한다.

새 환경의 예시 접두어는 `discovery-md`다. 진행자가 정한 `prefix`(3~14자)를 사용하고
학생에게는 예시 이름이 아닌 실제 배포의 프로젝트·도구·저장소 식별자를 전달한다.
기존 환경의 이름과 설정, manifest·journal은 바꾸지 않는다. 새 정의의 표시 이름·태그가
기존 배포와 달라 승인 해시나 요청이 일치하지 않으면 중단한다. 진행자가 원래 배포 버전과
기록을 대조하기 전에는 새 journal을 만들거나 작업을 재제출하지 않는다.

`az quota`가 Microsoft.Quota 미등록 오류를 내면 등록이나 quota 증가를 자동 수행하지 않는다.
Compute 자체 usage/SKU API 등 지원되는 읽기 경로로 확인하고 출처를 구분한다.
quota 여유, SKU 지역 지원, 특정 zone 제한과 실제 VM 할당 성공은 서로 다른 근거다.
Discovery nodepool 공개 스키마에 없는 zone 속성을 임의로 추가하지 않는다.

## 배포 후 준비

[서비스 계약](service-contracts.md)의 순서대로 corpus 업로드·인덱싱·검색,
전문 에이전트 배포, 실제 VM 공통 restart 생성, 직접 비교와 Engine 비교를 수행한다.
생성된 managed 모델의 실제 배포·quota도 확인한다. 기존 공유 모델 설정을 자동 변경하지 않는다.

Bookshelf 문서 기준 생성 최소 quota는 embedding·GPT-5.2·GPT-5-mini 각각 200k TPM이다.
인덱싱 전 embedding 2M TPM이 요구되며 검색 권장치는 GPT-5.2 2M, GPT-5-mini 10M TPM이다.
권장치 미달을 무제한 사용 가능으로 해석하지 않는다. 실제 소규모 검색·동시 사용을 검증한다.
모델 배포 유형과 quota 단위가 다를 수 있으므로 `Tokens Per Minute (thousands)` 값은 1,000배하여 해석한다.

참가자 명단을 나중에 받는 경우 `groups_file` 없이 인프라 계획만 준비할 수 있다.
이것은 참가자 접근 준비 완료가 아니다. 실제 그룹을 받은 뒤 별도 승인된 역할 할당을 수행하고
[게스트 격리](access.md)를 검증한다. 임의의 계정·그룹 ID를 만들어 넣지 않는다.

배포 이후에도 `.local/readiness.json`의 `ready`는 필요한 live 증거가 모두 확보되기 전까지 false다.
운영과 인계는 [runbook](runbook.md)을 따른다.
