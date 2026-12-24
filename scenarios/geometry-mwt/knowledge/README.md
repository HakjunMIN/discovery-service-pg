# 고급과정 계산기하 Bookshelf corpus

`inputs/`의 UTF-8 TXT 세 개만 Blob `geometry-corpus/` 경로에 올리고 지식베이스 `geometry-notes`로 인덱싱한다.
`GeometryLibrarianAgent`와 `GeometryCriticAgent`가 이 지식베이스를 검색한다.

| 원본 파일 | 자료 ID | 활용 |
|---|---|---|
| [mwt-basics.txt](inputs/mwt-basics.txt) | geo-mwt-basics-v1 | 정의, W(T)에 경계 포함, Klincsek O(n³), 일반 점집합 NP-hard |
| [delaunay-vs-mwt.txt](inputs/delaunay-vs-mwt.txt) | geo-delaunay-v1 | max-min angle 성질의 범위, Kirkpatrick 결과의 범위, 극단 구성의 **정성적** 설명 |
| [greedy-and-protocol.txt](inputs/greedy-and-protocol.txt) | geo-greedy-protocol-v1 | Levcopoulos–Lingas, 탐색 프로토콜, custom 명세 JSON 형식과 예시 |

[sources.json](sources.json)에 파일명·SHA-256·권리 근거·DOI를 기록한다. 세 문서는 이 저장소용 원본 교육 자료이며
외부 논문 전문을 포함하지 않는다. DOI는 추가 참고 링크이지 Bookshelf가 원문을 검색했다는 뜻이 아니다.

## 작성 규칙

- **측정값을 넣지 않는다.** v1 리허설에서 corpus에 진행자 측정값(최대 비율 등)이 있어 Librarian이 학생이 직접 구할
  답을 미리 알려 주었다. v2는 극단 구성을 정성적으로만 설명하고 "참가자가 직접 측정"이라고 쓴다.
- **명세 형식은 정확히 쓴다.** v1에서는 Librarian이 필드 이름을 지어냈다. v2의 예시 명세는
  `discovery_lab.geometry.validate_spec`로 검증한 것이다.
- 한국어 본문 뒤에 같은 주제의 **English companion**을 둔다. 이 환경의 인덱서는 영어 명사구 추출을 쓴다
  ([materials-md corpus](../../materials-md/knowledge/README.md) 참고).

## 진행자 절차

파일을 바꾸면 SHA-256과 `sources.json`을 갱신하고, Blob을 덮어쓴 뒤 다시 인덱싱한다.
명령은 [진행자 기록](../../../docs/instructor/runbook.md)의 "고급과정 계산기하(Discovery)" 절을 따른다.
업로드만으로 인덱싱 성공을 판단하지 않는다. `GetIndexingOperationStatus`에서 3/3 문서 성공을 확인한다.
