---
name: geometry-paper-card
description: >-
  Use this skill whenever a POSTECH advanced-geometry team pastes a GeometryScoutAgent answer into Workbench Copilot Chat
  and wants paper cards, or compares Scout results with the geometry-literature Bookshelf cards (lit-* IDs) for wrong
  authors, missing DOIs or convex-vs-general scope gaps. 요청 예시: Scout 응답으로 논문 카드 작성, Bookshelf 카드와 대조.
  Do not search the web, call Discovery agents, upload to a Bookshelf, or run experiments.
---

# 계산기하 논문 카드와 Bookshelf 대조

Discovery Workbench 오른쪽 **GitHub Copilot Chat**에서 사용한다([1단계 1-2](../../../labs/advanced-geometry/01-conjecture.md#1-2-scout-응답을-카드로-정리하고-bookshelf와-대조-copilot-chat)).
입력은 세 가지다.

- 같은 Workbench Session에서 받은 `GeometryScoutAgent` **원응답**(복사본)과 Agent Logs의 응답 ID(`resp_…`)
- 터미널에 받은 저장소의 Bookshelf 원본 `geo-lab/scenarios/geometry-mwt/literature/inputs/*.txt`와 `sources.json`
- (있으면) 사람이 원출처를 열어 쓴 확인 메모

원응답이 없거나 DOI 목록만 있으면 `작성 보류: 검색 원응답 없음`을 반환하고 멈춘다. 검색 결과가 0건이면 `검색 결과 0건, 카드 0장`이다.
웹 검색, Discovery MCP 도구, Bookshelf 업로드·색인은 쓰지 않는다. 파일을 읽을 때만 도구를 쓰고, 터미널 명령은 사람이 한 번씩 승인한다.

1. 원응답의 행마다 제목·저자·연도·학술지·DOI·URL을 **그대로** 옮긴다. 원응답에 없는 값을 채우지 않는다. DOI가 `찾지 못함`이면 `미보고`로 둔다.
2. 각 행을 `sources.json`과 `inputs/*.txt`의 `lit-*` 카드와 DOI·제목으로 맞춘다. 결과를 아래 대조표로 만든다.
   - `일치`: 서지가 같다.
   - `불일치`: 저자·연도·DOI·점집합 범위가 다르다. 어느 쪽이 맞는지 정하지 말고 두 값과 확인할 원출처(DOI 링크)를 적는다.
   - `Scout만`: Bookshelf에 없는 새 문헌. 카드 후보다.
   - `Bookshelf만`: Scout가 찾지 못한 문헌.
3. `Scout만` 문헌과 사람이 확인 메모를 쓴 문헌만 카드로 만든다. 확인 수준은 원응답과 메모에 실제로 있는 것(메타데이터·초록·원문)만 쓴다. 초록만 봤으면 정리 번호·상수·구성 좌표를 쓰지 않는다. 일반 점집합 결과를 볼록 위치로 옮겨 쓰지 않는다. 같은 DOI는 한 장으로 합치되 식별자가 충돌하면 `사람 대조 필요`로 분리한다.

```text
자료 ID: (팀 안에서 고유, 예: team-<ID>-<저자><연도>)
제목 / 저자 / 연도·학술지 / DOI / 원출처 URL:
원응답 식별자(resp_…) / 검색 질의 / 조회 시각:
확인 수준(원문·초록·메타데이터) / 절 또는 정리:
점집합 범위 / 비교 대상(DT·GT·MWT) / 경계 포함 여부:
확인된 주장(자기 말 요약) / 이 실습에 적용할 수 없는 부분:
Bookshelf 대조 결과(일치·불일치·Scout만) / 미확인 항목:
```

마지막에 `입력 행 수 / 일치 / 불일치 / Scout만 / Bookshelf만 / 작성한 카드 수`를 보고한다.
카드는 `notes/cards/` 아래 UTF-8 텍스트 한 장씩 저장하자고 제안하되, 파일 쓰기는 사람이 승인한 뒤에만 한다.
초록·본문을 길게 복사하지 않는다(직접 인용은 한 문장 이내). 카드는 팀 기록이며, Bookshelf 색인은 진행자 작업이다.
