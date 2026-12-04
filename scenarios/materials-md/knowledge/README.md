# Bookshelf 교육 corpus

`inputs/`의 UTF-8 TXT 세 개만 전용 corpus Blob 경로에 업로드하고 인덱싱한다.
Markdown README, 코드, restart, 참가자 결과는 이 corpus에 포함하지 않는다.
파일 준비와 업로드만으로 인덱싱 성공을 판단하지 않는다.
실제 인덱싱·검색 결과와 검증 범위는 [진행자 기록](../../../docs/instructor/runbook.md)을 따른다.

| 원본 파일 | 활용 |
|---|---|
| [md-basics.txt](inputs/md-basics.txt) | 단위·공통 초기 상태·동일 물리 시간 |
| [nve-limits.txt](inputs/nve-limits.txt) | 수치 오차·온도 변화·해석 한계 |
| [workflow-evidence.txt](inputs/workflow-evidence.txt) | 실제 실행·인용·공유·판정 근거 |

[sources.json](sources.json)에 파일명·SHA-256·권리 근거·외부 참조를 기록한다.
여기의 `document_id`는 교육 자료 관리용 ID다. 검색 API의 `source_id`는 실제 fileName이므로
이 ID로 바꾸지 않고 원래 값을 보존한다.
세 문서는 이 저장소용으로 작성한 원본 교육 자료다. 외부 문서의 전문을 포함하지 않는다.
corpus 자체에 공개 URL은 없으므로 `public_url`은 null이다.
외부 LAMMPS manual URL은 추가 참고 링크이지 Bookshelf가 그 전문을 검색했다는 뜻이 아니다.
업로드 전에 manifest와 실제 bytes의 hash를 대조하고 변경 시 manifest도 갱신한다.

v2는 한국어 설명을 유지하고 각 TXT 안에 동일 주제의 **English companion**을 추가했다.
2026-12-04 실제 인덱서 로그는 `dataset_language=en`,
`extractor_type=regex_english`, `model_name=en_core_web_md`를 사용했다.
한국어 중심 v1은 문서 세 개를 읽은 뒤 그래프 가지치기에서 빈 edge 배열의 percentile을 계산하다 실패했다.
따라서 이 환경의 영어 명사구 추출에 맞는 설명을 함께 제공한다.
이를 모든 Discovery 환경에서 한국어가 지원되지 않는다는 뜻으로 일반화하지 않는다.
학생의 질문·근거 표는 한국어로 작성해도 되며, 한·영 두 절을 독립된 출처나 반복 실험으로 세지 않는다.
진행자는 같은 파일명의 교체라도 이전 bytes·해시·인덱싱 오류를 보관하고 업로드 후 새 해시를 대조한다.

이 작은 corpus는 인용과 실험 통제 변수를 학습하는 용도다. 대학원 연구의 실제 문헌 검토로
확대할 때에는 연구실이 이용·업로드 권한을 확인한 자료를 별도 corpus에 추가해야 한다.
PDF나 HTML 등 다른 형식은 진행자가 해당 Bookshelf의 지원 형식과 인덱싱 결과를 검증한 후 사용한다.

진행자 절차: [서비스 계약](../../../docs/instructor/service-contracts.md).
학생 절차: [근거 검색](../../../labs/01-evidence/README.md).
