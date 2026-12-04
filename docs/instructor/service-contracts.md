# Bookshelf·에이전트·Engine 운영 계약

현재 구현은 실제 Discovery GA API를 호출하는 어댑터다. 오프라인 HTTP fixture 통과는 Azure 배포, 실제 계산, 게스트 권한 검증을 의미하지 않는다. 실환경에서 확인된 범위와 남은 차단 조건은 [진행자 리허설 기록](runbook.md)을 따른다.

## 사전 준비 순서

1. 최종 비용·유지 기간을 승인한 배포 계획을 적용하고 완료 manifest를 확보한다.
2. 공통 Blob의 `corpus/`에 이용 권한이 확인된 TXT/HTML 자료만 업로드한다. 별도 `corpus` Storage Asset을 사용하며 코드·restart 폴더를 인덱싱하지 않는다.
3. `index_knowledge`로 KB metadata 생성과 **최초 인덱싱 한 번**을 요청한다. 반환값은 비동기 operation URL이지 완료 판정이 아니다.
4. `knowledge_status`와 KB의 `lastIndexingRun.indexingMetrics`를 확인한다. Succeeded라도 문서 실패·누락·빈 corpus가 있으면 실습 준비 완료가 아니다.
5. `prepare_team_agents`로 Literature·Planner·Runner·Critic을 준비한다. `gpt-5-4`는 deployment name이며 ARM ID를 model 필드에 넣지 않는다.
6. 실제 VM에서 만든 공통 초기 상태로 `build_worker_bundle`을 생성·업로드한다. 입력 resource URI는 실제 `GetResourceContext`에서 확보한다. directory URI의 끝 `/`를 유지한다.
7. `create_investigation`은 입력·제약·검증 기준을 포함한 **서버 Task 네 개**를 생성한다. Engine을 시작하지 않는다.
8. 별도 승인 후 `start_engine`을 호출한다. 기본 모델, 전체 인덱싱, 준비한 Task, 실제 agent 정의와 도구 confirmation을 다시 확인한다. 종료 후 반드시 `stop_engine`의 관측 상태가 `Inactive`인지 확인한다.

## 실행·수치 판정

- Runner는 지정된 Python code environment에 준비된 `execution.code`를 그대로 전달한다. `execution.command`는 읽기용 미리보기다. 둘을 각각 실행하지 않는다.
- 명시적인 input/output mounts와 팀의 `outputStorageContainerName`을 사용한다. 프로젝트의 default container 선택 순서에 의존하지 않는다.
- worker는 전체 bundle·초기 상태 해시와 Task의 timestep·duration을 대조한 후 동일 restart로 조건별 계산을 수행한다. 서버에서는 표·검증 JSON·보고서를 생성하며, 이미지의 Matplotlib 설치에 의존하지 않도록 그래프는 로컬 분석에서 생성한다.
- 수치 검증과 로컬 재분석은 같은 `analyze_output` 구현을 사용한다. Critic의 긍정적 문장이나 플랫폼 성공 상태로 수치 실패를 덮어쓰지 않는다.
- 결과는 `UpdateResourceDetails` 후 `ShareResource`로 공유하고 `taskResult.storageAssetIds`에 연결한다. 채팅의 “저장했다”는 문장만으로 공유 완료를 인정하지 않는다.
- `shared_output_assets`는 서버 Task에 기록된 asset ID의 팀 범위를 확인한다. Blob 존재·내용·다운로드 가능 여부와 게스트 접근 검증은 별도로 필요하다.
- 학생 CLI `engine status`는 실제 Task 목록을 포함한다. `engine fetch`는 Runner가 공유한 asset만 내려받고 승인 bundle·초기 상태·조건을 대조한 뒤 원시 로그를 재검증한다. Critic 평가와 독립 수치 판정은 별도 필드다. 지정 Blob container와 다르면 실패하며 권한을 자동 확대하지 않는다.

## 과금·복구

Bookshelf Search/Indexing, 계산, Engine reasoning은 별도 Azure 과금 경로다. Copilot 크레딧과 합산하지 않는다. `allow_writes=false`에서는 변경·과금 요청을 차단한다.

POST 직전에 `.local` journal을 기록한다. 연결 중단·응답 유실·5xx 이후 자동 재제출하지 않는다. 같은 journal로 검색을 다시 호출하면 기존 operation만 조회한다. 응답을 잃어 operation/task ID를 확보하지 못했다면 request ID로 진행자가 대조해야 한다. 다른 journal을 만들어 같은 작업을 반복하지 않는다.

기존 agent/KB/investigation이 있는데 소유 journal이 없거나 정의가 다르면 덮어쓰지 않는다. 한 명의 진행자만 같은 이름을 배포한다. 이 preflight는 원격 동시 생성에 대한 원자적 잠금이나 Azure RBAC 대체물이 아니다.

Bookshelf는 KB 생성 시 `indexerType` 같은 태그를 추가할 수 있다. 요청한 태그와 저장소 참조는
그대로 대조하되 서버가 추가한 태그를 정의 불일치로 취급하지 않는다.
KB 생성 응답의 `provisioningState=Accepted`는 인덱싱 준비 완료가 아니다.
같은 생성 journal을 보존하고 `Succeeded`를 확인한 뒤 최초 인덱싱을 요청한다.
Bookshelf operation ID는 `indexingrun…`·`searchrun…` 접두사를 포함할 수 있다. UUID 길이를 가정하거나
ID를 다시 포맷하지 않고 반환된 URL을 보존한다. 조회는 설정된 HTTPS endpoint·KB·API 버전으로 제한한다.
실환경에서는 **명시적 재인덱싱도 이전과 동일한 operation ID/URL을 반환**했다.
ID만으로 시도를 구분하거나 이전 오류가 원격 URL에 계속 남아 있다고 가정하지 않는다.
진행자가 terminal 상태와 원인을 확인하고 복구를 실행할 때에는 이전 KB·operation·로그를 먼저 보관하고,
복구 journal의 요청 시각·request ID·실제 하위 tool run ID로 시도를 구분한다.
학생의 최초 인덱싱 보호 장치를 해제하거나 실패 시 자동 POST 재시도 루프를 추가하지 않는다.

인덱싱의 `InternalServerError`만으로 방화벽·메모리 부족을 단정하지 않는다.
2026-12-04 리허설에서는 하위 tool run이 실행 중이거나 막 끝났을 때 GA 상태 응답의
`result.toolReport.logs`를 보관하여 `tune_graph`의 빈 edge 배열 예외를 확인했다.
오래된 작업의 `<no logs found>`는 오류가 없다는 뜻이 아니다.
전처리 재사용 시 처리 문서 지표가 0이어도 실제 그래프 입력에는 기존 문서가 존재할 수 있으므로,
문서 수 지표와 인덱서의 입력 로딩 로그를 함께 대조한다.

Engine의 “한 번만 계산” 프롬프트와 학생 클라이언트는 Azure 비용 상한이 아니다. 실제 도구 확인은 유지되며, Engine은 터미널 종료 후에도 동작할 수 있다. 조회 제한 시간 초과도 서버 작업 취소를 뜻하지 않는다. 중지 오류 또는 관측 상태 `Active`는 **중지 미확인**이다.

아직 확인해야 할 항목: 실제 code-environment 호출, tool confirmation 처리 인터페이스, 생성된 결과 Blob 경로, metadata Reader로 공유 가능한지, 다른 팀 접근 거부, 실제 처리 시간. 권한 부족을 이유로 자동 Contributor 확대나 공용 storage 권한 부여를 하지 않는다.

## 계약 근거

- [공식 agent deployer, 고정 commit](https://github.com/microsoft/discovery/blob/08cb6df3a04448a59b9527b48ce8244e21a42319/.github/skills/discovery-services-agent-deployer/scripts/deploy-discovery-agent.ps1): `POST /projects/{project}:upsertAgent`, top-level confirmation/KB binding, Foundry prompt definition. 자동 POST retry와 일괄 confirmation Disabled는 재사용하지 않는다.
- [Workspace GA OpenAPI](https://github.com/Azure/azure-rest-api-specs/blob/main/specification/discovery/data-plane/Microsoft.Discovery.Workspace/stable/2026-06-01/discovery-workspace.json): Investigation PUT, Task POST, Task dependency/assignee/result, Engine Active/Inactive. 위 agent upsert 경로는 이 공개 OpenAPI에 포함되어 있지 않다.
- [KB metadata PATCH](https://learn.microsoft.com/en-us/rest/api/discovery/dataplane/bookshelf/knowledge-bases/create-or-update?view=rest-discovery-dataplane-bookshelf-2026-06-01), [인덱싱](https://learn.microsoft.com/en-us/rest/api/discovery/dataplane/bookshelf/knowledge-bases/start-indexing?view=rest-discovery-dataplane-bookshelf-2026-06-01), [검색](https://learn.microsoft.com/en-us/rest/api/discovery/dataplane/bookshelf/knowledge-bases/search?view=rest-discovery-dataplane-bookshelf-2026-06-01), [operation 상태](https://learn.microsoft.com/en-us/rest/api/discovery/dataplane/bookshelf/knowledge-bases/get-operation-status?view=rest-discovery-dataplane-bookshelf-2026-06-01).
- [데이터 mount와 공유](https://learn.microsoft.com/en-us/azure/microsoft-discovery/how-to-data-handling-with-tools-agents), [Engine 기본 모델](https://learn.microsoft.com/en-us/azure/microsoft-discovery/concept-discovery-engine).

검색 인용의 `source_id`는 API의 실제 `fileName`을 보존한 값이다. 파일명 대신 인증이 필요한 Blob URL일 수도 있다.
실환경의 `FileCitation`과 기존 `file_citation` 형식을 처리하고 원래 type·index·passage index를 보존한다.
offset이 제공되면 범위를 검증하고 보존한다. 둘 다 미제공이면 `start_offset`/`end_offset`을 `null`로 내보낸다.
0이나 추정 위치로 대체하지 않으며, 한쪽 offset만 있거나 잘못된 범위·type이면 오류로 처리한다.
문서 인용과 문장별 위치 검증은 다르다. 답변의 미해결 `[Data: Sources (...)]` 표식을
citation 목록과 임의로 매핑하거나 URL·페이지·원문 인용문을 만들어내지 않는다.
