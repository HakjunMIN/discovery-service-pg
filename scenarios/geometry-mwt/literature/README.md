# 고급과정 논문 카드 corpus

`inputs/`의 UTF-8 TXT 일곱 개만 Blob `geometry-literature/` 경로에 올리고 지식베이스 `geometry-literature`로 색인한다.
`GeometryPlannerAgent`가 교재 `geometry-notes`와 함께 이 지식베이스를 검색한다.

| 원본 파일 | 자료 ID | 확인 수준 | 활용 |
|---|---|---|---|
| [klincsek1980.txt](inputs/klincsek1980.txt) | lit-klincsek1980 | 메타데이터 | 볼록 MWT 정확 계산의 문헌 맥락 |
| [manacher-zobrist1979.txt](inputs/manacher-zobrist1979.txt) | lit-manacher-zobrist1979 | 메타데이터 | 일반 평면 점집합에서 greedy·DT의 근사 실패 |
| [kirkpatrick1980.txt](inputs/kirkpatrick1980.txt) | lit-kirkpatrick1980 | 메타데이터 | DT 비율 하한. **구성의 볼록 여부 미확인** |
| [lingas1986.txt](inputs/lingas1986.txt) | lit-lingas1986 | 초록 | 볼록 점집합 greedy, Kirkpatrick 하한의 범위에 대한 2차 서술 |
| [levcopoulos-lingas1987.txt](inputs/levcopoulos-lingas1987.txt) | lit-levcopoulos-lingas1987 | 메타데이터 | 볼록다각형 greedy의 근사 거동(C2 맥락) |
| [levcopoulos-krznaric1996.txt](inputs/levcopoulos-krznaric1996.txt) | lit-levcopoulos-krznaric1996 | 메타데이터 | 휴리스틱 하한, 후속 검색 대상 |
| [mulzer-rote2008.txt](inputs/mulzer-rote2008.txt) | lit-mulzer-rote2008 | 초록 | 일반 점집합 MWT NP-hard, 범위 구분 |

[sources.json](sources.json)에 파일명·SHA-256·DOI·OpenAlex ID·확인 수준을 기록한다.
서지와 초록 유무는 2026-12-07 OpenAlex·Crossref API의 DOI 조회 원응답으로 확인했다.
출판사 페이지는 자동 조회가 막혀(HTTP 403, 브라우저 확인 화면) 원문을 읽지 않았다.

## 작성 규칙

- **확인 수준을 올리지 않는다.** 제목만 확인한 논문에 정리·상수·구성을 쓰지 않는다. 다른 논문이 인용한 내용은 "2차 서술"로 표시한다.
- **초록·본문을 복사하지 않는다.** 초록을 확인한 카드도 자기 말로 요약한다. 공개 접근과 재배포 허가는 다르다.
- **측정값을 넣지 않는다.** 실습 결과·기대값·판정은 학생이 직접 구한다([교재 corpus 규칙](../knowledge/README.md#작성-규칙)과 같다).
- 한국어 본문 뒤에 **English companion**을 둔다. 이 환경의 인덱서는 영어 명사구를 추출한다.

## 의도된 출처 간 차이

교재 `geo-delaunay-v1`은 Kirkpatrick(1980)의 구성 범위를 원문으로 확인하지 않았다고 쓴다.
`lit-lingas1986`의 초록은 그 하한이 볼록 점집합에서도 성립한다고 서술한다(2차 서술).
이 차이는 [1단계 1-2](../../../labs/advanced-geometry/01-conjecture.md#1-2-scout-응답을-카드로-정리하고-bookshelf와-대조-copilot-chat)에서 학생이 원문(DOI)으로 대조할 연구 과제다.
진행자가 결론을 corpus에 써 넣지 않는다.

## 진행자 절차

파일을 바꾸면 SHA-256과 `sources.json`을 갱신하고 Blob을 덮어쓴 뒤 다시 색인한다.
storage asset `geometry-literature`, 지식베이스 생성, 색인 명령은
[진행자 기록](../../../docs/instructor/runbook.md#고급과정-계산기하discovery)을 따른다. `GetIndexingOperationStatus`에서 7/7 문서 성공을 확인한다.
