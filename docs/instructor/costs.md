# 비용 산정과 배포 승인

GitHub Copilot 크레딧은 Azure 리소스 비용을 결제하지 않는다. Bookshelf는 기존 CPU VM에 문서를 추가하는 기능이 아니라 별도 관리형 Search·SQL·Container Apps 인프라다.

## 최소 유지 기간 운영

진행자는 반나절 학생 실습과 추가 Azure 예산을 승인했다. 짧은 리허설 후 결과를 보관하고
실습 전용 리소스를 정리한 다음, 수업 직전에 별도 승인된 계획으로 다시 배포한다.
생성·인덱싱·점검·삭제에 걸리는 시간도 유지 기간에 포함하며, 수업 사이에 Bookshelf를
계속 켜 두는 방식으로 계산하지 않는다.

승인된 8시간 리허설의 $215.02는 수량·사용량 가정에 따른 **추정액**이다.
승인 안내의 "비용 상한" 표현은 정확하지 않았다. 관리형 리소스 수량이나 사용량을
강제로 제한하는 장치가 아니므로 실제 비용은 이 금액을 초과할 수 있다.
원래 승인 계획과 hash는 보관하고, 재배포 계획은 이 구분과 최신 상태를 반영한다.

## 현재 파악한 비용과 한계

초기 조사에서 나온 $5.178124/시간, 8일 $994.20은 **SQL HA와 별도 SQL 라이선스를 제외한 부분합**이다. 이 금액으로 배포 예산을 판단하지 않는다.

2026-12-02 보완 조사: Bookshelf가 요구하는 zone-redundant SQL Hyperscale은 [HA replica 최소 1개](https://learn.microsoft.com/en-us/azure/azure-sql/database/hyperscale-create-zone-redundant-database?view=azuresql)가 필요하며, [HA compute는 primary와 같은 단가](https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tier-hyperscale-replicas?view=azuresql)로 청구된다. 따라서 20 vCore primary + 20 vCore HA 1개를 비용 시나리오에 포함한다.

| Sweden Central 소매 단가 | 계산 기준 |
|---|---|
| Search S1 | $0.336/시간 × 2 replicas |
| SQL Hyperscale Gen5 compute | $0.200926/vCore·시간 × 40 vCore |
| SQL Hyperscale SQL License | $0.099966/vCore·시간; Global meter, 아래 표는 40 vCore 가정 |
| Container Apps Dedicated | $0.057077/vCPU·시간 + $0.004978/GiB·시간 |
| Dedicated 관리비 | $0.1/환경·시간 |
| E4 workload instance | 4 vCPU + 32 GiB; 실제 instance 수는 별도 확인 |
| E20s_v6 Linux 인덱싱 VM | $1.407/실행 시간; 디스크 등 별도 |

| E4 instance 수 가정 | 고정비/시간 | 72시간 | 192시간(8일) |
|---|---:|---:|---:|
| 1개 | $13.195284 | $950.06 | $2,533.49 |
| 2개 | $13.582888 | $977.97 | $2,607.91 |
| 3개 | $13.970492 | $1,005.88 | $2,682.33 |

SQL 라이선스는 지역 compute meter와 분리된 **Global** meter다. Sweden Central 필터만 사용하면 누락된다.
확인한 meter ID는 `5fb02b75-1418-4fd0-8c07-dd5949d007dd`, product는
`SQL Database SingleDB/Elastic Pool Hyperscale - SQL License`다.
Azure Hybrid Benefit이나 계약 할인을 임의로 적용하지 않는다.

이는 **SQL HA 1개, 라이선스 40 vCore, E4 instance 1~3개를 가정한 일반 소매 PAYG 시나리오이지 확정 배포 수량·최종 견적·비용 상한이 아니다.**
라이선스를 primary 20 vCore만 넣어 과소계산한 점검에서도 E4 1개·8일은 $2,149.63이다.
이는 제공 가능한 할인 구성이라는 뜻이 아니라, 라이선스 누락이 예산 판단에 미치는 영향을 보여주는 계산이다.
Container App replica 수와 청구되는 workload instance 수를 혼동하지 않는다.
실제 관리형 리소스 수량, 추가 HA, 저장소·백업·로그·네트워크, 인덱싱·검색·Engine 모델과 계산 비용은 추가된다.
수업 직전에 생성하면 유휴 유지비를 줄일 수 있지만 사전 리허설 시간도 확보해야 한다.

새 팀별 Project도 기존 Workspace의 무료 metadata로 간주하지 않는다.
[공식 quota 안내](https://learn.microsoft.com/en-us/azure/microsoft-discovery/concept-quota-reservation)에 따르면
각 Project는 Cosmos DB 최소 400 RU/s, autoscale 최대 4,000 RU/s를 요구한다.
세 Project의 추가 데이터베이스 비용을 실제 과금 구성·단가와 함께 포함해야 하며,
위 Bookshelf 고정비 시나리오에는 이 비용이 포함되지 않았다.

SQL zone redundancy/HA 추가 구성, 실제 Container Apps 인스턴스 수, 인덱싱 VM·모델, Engine·검색 모델, 저장소·네트워크·로그·백업 비용이 남아 있다. 이미 사용 중인 Workspace의 전체 비용과 이번 실습의 추가 사용량도 구분한다. 수업 3시간만이 아니라 **생성부터 실제 삭제 완료까지** 과금된다. 정리 시각은 자동 삭제 예약이 아니며, Azure Budget 알림도 자동 차단 장치가 아니다.

정리를 진행자가 직접 수행하는 경우에도 비용 계산용 유지 기간은 필요하다.
계획의 `cleanup_at`은 자동 삭제 명령이 아니다. 실제 삭제가 늦어지면 그 이후 과금도 계속된다.

공식 [Bookshelf 생성·인덱싱 안내](https://learn.microsoft.com/en-us/azure/microsoft-discovery/how-to-index-bookshelf-knowledgebase)를 기준으로 Small과 현재 쿼터를 확인한다. E20s_v6는 인덱싱 권장 구성이지 모든 작은 corpus의 검증된 최소 요구사항이 아니다.
현재 quota 안내는 Small에 D48s_v6를 제시하여 생성 안내의 E20s_v6와 차이가 있다.
두 문서의 권장 SKU를 근거로 D4s_v5의 성공이나 실패를 단정하지 않으며, 실제 indexing job 요구량과 실행 결과를 별도로 확인한다.

## 준비와 승인

`.local/instructor.toml`에 `config/instructor.example.toml`을 복사해 실제 값을 채운다. 실제 ID·그룹 매핑·가격 응답·계획·manifest는 `.local/`에만 둔다.

읽기 전용 inventory JSON은 `resources`에 실제 ARM GET 결과를 **resource ID → JSON object**로 담는다. `checks`에는 다음 키별 `{ "passed": true/false, "evidence": "조회 시각·근거 파일·판정" }`를 기록한다. 실패·미확인 항목을 true로 바꾸어 우회하지 않는다.

| 확인 키 | 필요한 근거 |
|---|---|
| `image_digest` | 기존 ACR 이미지의 실제 digest, worker/LAMMPS capability |
| `dedicated_search_subnet` | Bookshelf 전용 /27 이상 subnet, 주소 충돌·위임·기존 사용 확인 |
| `private_endpoint_capacity` | 기존 PE subnet의 여유 IP와 정책 |
| `identity_region_and_blob_access` | 동일 지역 UAMI 및 필요한 Blob data-plane 권한 |
| `indexing_vm_quota` | 선택 SKU의 지역·family quota 및 여유량 |
| `bookshelf_model_quota` | 실제 embedding·검색 모델별 생성/인덱싱 quota |
| `network_policy` | 공용 접근·CMK 정책 검토; 정책 완화로 배포 오류 우회 금지 |
| `role_definitions` | 해당 테넌트의 역할 ID와 actions/dataActions 확인 |
| `managed_dependencies` | Small 관리형 SKU·replica·HA·quota·비용 포함 여부 |

필요한 신규 Search subnet/인덱싱 nodepool은 `[[prerequisites]]`의 정확한 ID와 ARM body 파일로 추가한다. 기존 VNet 전체, 기존 CPU pool 설정, Workspace, 모델, 공유 identity는 수정하지 않는다. CMK가 필요한 환경은 key vault·권한까지 포함한 별도 계획이 필요하며 Disabled로 자동 전환하지 않는다.

단일 meter의 실제 소매 가격 근거를 저장한다. 서로 다른 가격이 섞이거나 값이 없으면 실패하며 0달러로 간주하지 않는다.

```bash
uv run --no-sync python scripts/instructor/prepare.py --price-region swedencentral \
  --price-meter VERIFIED-METER-ID --out .local/price-evidence.json
```

Global SQL 라이선스는 실제 API의 대소문자를 유지해 별도로 조회한다.

```bash
uv run --no-sync python scripts/instructor/prepare.py --price-region Global \
  --price-meter 5fb02b75-1418-4fd0-8c07-dd5949d007dd \
  --out .local/sql-license-price-evidence.json
```

`costs`는 단가 × 수량 × 기간 배수로 계산한다. 시간당 고정 비용은 `hours = "retention"`으로 지정한다. token/GB/요청 단위의 전체 예상 사용량을 `quantity`로 넣는 일회성 항목은 `hours = "1"`로 지정한다. 단가 단위와 수량 단위를 맞추고, HA 추가분과 미포함 항목을 `assumptions`에 명시한다. 가격이 확인되지 않은 항목을 0으로 채우지 않는다.

```bash
uv run --no-sync python scripts/instructor/prepare.py --config .local/instructor.toml \
  --inventory .local/inventory.json --out .local/deployment-plan.json
```

계획의 **모든 변경, 비용 행, 미확인 항목, 유지 기간, 권한 범위**를 검토한다. blocker가 없고 진행자가 그 계획을 승인한 경우에만 동일 명령에 `--apply APPROVED_PLAN_HASH`를 추가한다. 변경된 계획은 이전 hash로 실행되지 않는다.

배포는 정확한 ARM 요청을 순차 실행한다. 기존 리소스와 충돌하면 전체 사전 점검에서 중단한다. 요청 직전 manifest를 저장하고, 응답 유실·진행 중 상태에서는 자동 PUT 재시도를 하지 않는다. 같은 입력과 hash로 재실행하면 GET으로 대조한 뒤 남은 항목만 진행한다. 공유 환경에서 동시 배포하지 않는다. ARM provider의 조건부 요청 지원을 실제 적용 전에 확인한다.

`infra/*.bicep`는 핵심 리소스의 GA 스키마 검토·컴파일용 참조이다. 이 파일만 직접 배포하면 신규 prerequisite·RBAC·승인/정리 보호를 대체하지 못한다. 실제 실행 경로는 위 진행자 스크립트다. 컴파일이나 오프라인 테스트 통과를 실제 배포·인덱싱·학생 접근 성공으로 보고하지 않는다.
