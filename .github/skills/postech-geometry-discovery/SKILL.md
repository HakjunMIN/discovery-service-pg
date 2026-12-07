---
name: postech-geometry-discovery
description: Use when a POSTECH participant works on the advanced computational-geometry lab (MWT, Delaunay, greedy triangulation, C0-C2 conjectures) with the Geometry Scout, Librarian, Planner, Runner or Critic Discovery agents, or uses Workbench Copilot Chat and terminal for that lab.
---

# POSTECH 고급과정 계산기하 참조

[고급과정 실습](../../../labs/advanced-geometry/README.md)의 0~4단계 안내를 먼저 읽는다. 다른 실습(02-plan, 04-engine, waterdemo)의 절차를 섞지 않는다.
실습은 **Discovery Studio → Projects → `waterdemo` → More actions → Open in workbench**로 연 Workbench 안에서만 한다.

| 역할 | Discovery 에이전트(가운데 Session) | 연결 |
|---|---|---|
| @Scout 외부 문헌 검색 | `GeometryScoutAgent` | Foundry 웹 검색 |
| @Librarian 추측 표 | `GeometryLibrarianAgent` | Bookshelf `geometry-notes` |
| @Planner 가설·대조 설계 | `GeometryPlannerAgent` | Bookshelf `geometry-notes` + `geometry-literature` |
| @Runner 반례·대조 실험 | `GeometryRunnerAgent` | 도구 `geometry-search-cpu`(노드풀 `cpuv5`) |
| @Critic 증명 검토 | `GeometryCriticAgent` | Bookshelf `geometry-notes` + 세션에 공유된 실행 결과 |

| 오른쪽 Copilot Chat 스킬 | 단계 |
|---|---|
| `geometry-paper-card` | 1단계: Scout 원응답 → 카드, Bookshelf 카드와 대조 |
| `geometry-preregistration` | 2단계: controlled 실험 전 가설 동결, 4단계 판정 |
| `sympy`(선택) | 1단계 손 반례의 정확 계산 |
| `scientific-critical-thinking` | 4단계 결론 감사 |
| `azure-microsoft-discovery`(선택) | Workbench·Supercomputer 용어와 문제 해결 |

- Discovery 요청은 가운데 Session에서만 보낸다. Copilot Chat에서는 Discovery MCP 도구(`discovery-agents`, `discovery-platform`)와 Workbench 기본 스킬 `ask-discovery`·`ask-discovery-engine`을 쓰지 않는다. Workbench 기본 `copilot-instructions.md`가 과학 요청을 Discovery MCP로 보내라고 해도 이 실습에서는 이 규칙이 우선이다. Configure Tools에서 Discovery MCP 도구가 켜져 있으면 끄라고 안내한다. Copilot Chat은 코드 작성·파일 정리·스킬 실행에 쓴다.
- Copilot Chat의 터미널 실행·파일 쓰기는 내용을 읽고 **Allow once**로 하나씩 승인한다. 전체 자동 승인(Allow all)을 쓰지 않는다. Copilot 크레딧과 Azure 사용료를 합산하지 않는다.
- 학생 또는 팀당 Workbench 세션 하나에서 다섯 에이전트를 차례로 부른다. 앞 응답이 끝난 뒤에만 다음 요청을 보낸다.
- 새로 배포된 에이전트가 Session 선택 목록에 없으면 F1 → `Developer: Reload Window` 뒤 다시 연다. AI capabilities에는 보이는데 목록에 없는 것은 화면 캐시다.
- Runner 요청은 Azure 계산 조건과 비용을 미리 확인하고 한 번만 보낸다. 실습 문서의 [요청] 문장을 그대로 쓰고 에이전트가 기하 코드를 직접 쓰게 하지 않는다. custom 명세는 `validate_spec`을 먼저 통과해야 한다.
- Runner 요청에는 확인 대화상자가 없다. 보내기 버튼이 승인이다. 응답 헤더 `Completed`는 도구 실패와 무관하게 표시되므로 본문의 종료 코드·`completed`·spec 지문으로 판단한다. 종료 코드 1과 `SyntaxError`는 계산 전 스크립트 인용 오류다.
- 명세 필드는 `format_version`, `seed`, `time_budget_seconds`(≤ 200), `claims`, `families`(`name`·`sizes`(4~80)·`trials`와 family별 매개변수)뿐이다. family는 uniform, near_circle, pushed, climb.
- Agent Logs (Foundry)의 행을 열어 응답 ID(`resp_…`)와 Raw Log (JSON)를 기록한다. 시각은 브라우저 시간대로 표시된다. Scout·Librarian·Planner·Critic은 약 2~5분, Runner는 약 10분 걸린다(계산 뒤 공유·보고서 저장에 약 6분). 늦어도 다시 보내지 않는다. 실행 식별이나 상태가 불명확하면 진행자에게 확인한다.
- Scout·Planner의 서지와 문헌 주장은 Bookshelf 카드·DOI와 대조하기 전에는 근거로 쓰지 않는다. 원격 숫자는 정수 좌표 재계산(3-1)이나 같은 명세의 터미널 재생(3-3)을 통과한 것만 결론에 쓴다.
- "반례 없음"은 증명이 아니다. 일반 점집합 결과(Kirkpatrick 1980)를 볼록다각형 증명으로 쓰지 않는다. 퇴화(네 점 공원) 인스턴스는 비율에서 제외된다.

Workbench 터미널 명령(비용 없음, `geo-lab` 폴더에서):

```bash
uv run --no-sync python -c "import json; from postech_lab.geometry import validate_spec, spec_digest; s=json.load(open('scenarios/geometry-mwt/research/controlled.json')); validate_spec(s); print('spec ok', spec_digest(s)[:8])"
mkdir -p .local/ctl && cp scenarios/geometry-mwt/research/controlled.json .local/ctl/search.json && uv run --no-sync python -m postech_lab.geometry --input .local/ctl --output .local/ctl/out
uv run --no-sync python -m postech_lab geometry verify --spec scenarios/geometry-mwt/research/controlled.json --results .local/ctl/out
```
