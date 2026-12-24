# 01. Bookshelf에서 가정과 한계 찾기

**목표:** 검색 결과와 연구 주장을 구분하고 출처를 보존한다. 약 25분.
진행자가 전용 Bookshelf를 만들고 모든 교육 자료의 인덱싱 성공을 확인해야 시작할 수 있다.

> 2026-12-04 강사 리허설에서 인덱서의 빈 그래프 예외를 확인하고, 한국어 자료에 영어 설명을 병기해 복구했다.
> 문서 3/3 전체 인덱싱 100%, 아래 한국어 질문의 답변과 실제 문서 인용 2건을 확인했다.
> 이는 강사 CLI 검증이다. [진행자 기록](../../docs/instructor/runbook.md)을 확인하고
> 본인에게 배정된 KB와 검색 승인이 준비된 뒤 아래 유료 검색을 실행한다.

KB 생성의 `provisioningState=Succeeded`나 `documentsProcessed=documentsTotal`만으로는 충분하지 않다.
진행자는 KB와 마지막 인덱싱의 `status=Succeeded`, 실패 문서 0, 전체 문서 수 양수,
`indexingPercentageComplete=100`을 함께 확인한다. 문서 전처리와 전체 인덱싱을 구분한다.

## 질문과 실행

먼저 과금 없는 미리보기다.

```bash
uv run --no-sync python -m discovery_lab knowledge query --config .local/workshop.toml --question "동일 초기 상태에서 NVE timestep을 비교할 때 통제 변수와 에너지 오차의 한계는?" --journal .local/searches/evidence-01.json
```

팀 프로젝트·질문·journal 경로와 **Azure Bookshelf Search 과금**을 확인한다.
진행자가 검색을 허용한 경우에만 다음 명령을 실행한다.

```bash
uv run --no-sync python -m discovery_lab knowledge query --config .local/workshop.toml --question "동일 초기 상태에서 NVE timestep을 비교할 때 통제 변수와 에너지 오차의 한계는?" --journal .local/searches/evidence-01.json --execute --json
```

Copilot 요청 예:

> 위 Bookshelf 응답에서 통제 변수, 검증할 가설, 한계를 표로 정리해줘.
> 주장마다 실제 source_id, passage_index, index, start_offset, end_offset을 남겨줘.
> API가 제공하지 않은 offset은 null로 두고, 문장별 인용 위치를 확인한 것처럼 쓰지 마.
> 응답에 없는 URL·페이지·인용문을 만들지 말고, 검색 근거가 없는 부분은 구분해줘.

`source_id`는 API가 돌려준 **실제 fileName**이며, 인증이 필요한 Blob URL일 수도 있다.
실제 응답은 `type=FileCitation`과 문서 URL을 제공했지만 offset은 생략했다.
이 경우 문서 단위 인용만 확인된 것이며 `start_offset`/`end_offset`은 `null`이다.
답변에 `[Data: Sources (...)]` 같은 미해결 표식이 남아도 이를 API의 citation 목록과 임의로 연결하지 않는다.
인용 offset만으로 논문 페이지나 원문 직접 인용을 추정하지 않는다.
[원본 교육 자료와 출처 목록](../../scenarios/materials-md/knowledge/README.md)을
열어 내용도 확인한다. 이 corpus는 실습용 원본 설명문이며 학술문헌의 포괄적 검토가 아니다.
한국어와 English companion은 같은 자료의 설명이며 독립된 출처 두 개로 세지 않는다.

## 제출과 복구

제출물은 `주장 / 출처 / 통제할 변수 / 아직 모르는 점` 네 열의 근거 표다.
“작은 timestep이 항상 좋은 결과” 같은 결론을 검색 답변만으로 확정하지 않는다.

검색 대기 시간 초과는 서버 검색 취소가 아니다. **같은 질문과 같은 journal**로 다시 호출하면
이미 접수된 operation을 조회한다. 제출 결과가 불확실하다는 오류는 새 journal로 우회하지 말고
진행자에게 기존 요청 대조를 요청한다. 검색할 자료가 없거나 인용이 없으면 그대로 보고한다.
인덱싱 실패를 새 검색 journal이나 재인덱싱으로 우회하지 않는다. 원본 TXT를 직접 읽었다면
**로컬 원문 검토**로 기록하고 Bookshelf 검색·citation 성공으로 제출하지 않는다.

다음: [02. 실험 설계](../02-plan/README.md).
