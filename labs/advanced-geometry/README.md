# 고급과정: 계산기하 연구를 Discovery에서 — Delaunay는 최소 가중 삼각분할에 얼마나 가까운가

**대상:** 00~03 또는 waterdemo 실습을 마친 대학원생. 계산기하 배경지식은 필요 없다. 약 3시간 30분.
**목표:** 한 연구 질문을 **외부 문헌 검색 → 추측·가설 수립 → 반례·대조 실험 → 독립 재검증 → 증명 검토와 판정**까지 끝까지 수행한다.
모든 작업은 **Discovery Studio에서 연 Workbench 안에서** 한다. Discovery 에이전트(가운데 Session), Bookshelf, Supercomputer 도구,
Workbench의 GitHub Copilot Chat과 스킬, Workbench 터미널을 단계마다 함께 쓴다.

연구 질문과 추측은 [문제 카드](../../scenarios/geometry-mwt/problem.md)에 있다.

## 구성

```text
Microsoft Edge → Discovery Studio → Projects → waterdemo → More actions → Open in workbench
  │   (이 경로로 열어야 Workbench의 GitHub Copilot Chat이 연동된다)
  ▼
Workbench
  ├─ 왼쪽 Discovery 패널: AI capabilities(Agents·Skills·Bookshelves·Tools), Project data, Shared sessions
  ├─ 가운데 Session ── 에이전트를 골라 요청 ─────────────────────────────┐
  │    GeometryScoutAgent ──── Foundry 웹 검색(외부 논문)                │
  │    GeometryLibrarianAgent ─ Bookshelf geometry-notes(교재 3개)       │ Discovery 프로젝트 waterdemo
  │    GeometryPlannerAgent ── geometry-notes + geometry-literature(논문 카드 7개)
  │    GeometryRunnerAgent ─── 도구 geometry-search-cpu → Supercomputer 노드풀 cpuv5
  │    GeometryCriticAgent ─── geometry-notes + 세션에 공유된 실행 결과   │
  │    Agent Logs (Foundry): 응답 ID·도구 호출·Raw Log ──────────────────┘
  ├─ 오른쪽 GitHub Copilot Chat + 스킬: 카드 정리, 사전등록, 재검증 코드, 결론 감사
  └─ 아래 Terminal: 저장소 geo-lab, uv, 로컬 재계산·재생(비용 없음)
```

| 연구 단계 | Discovery 구성 요소 | Copilot Chat 스킬·터미널 | 사람이 하는 일 |
|---|---|---|---|
| 외부 문헌 검색 | `GeometryScoutAgent` + 웹 검색 | `geometry-paper-card` | 서지·범위를 Bookshelf 카드와 DOI로 대조 |
| 추측 정리 | `GeometryLibrarianAgent` + `geometry-notes` | `sympy`(선택)로 손 반례 | 자료 ID 확인, 추측 표 |
| 가설·대조 설계 | `GeometryPlannerAgent` + 두 Bookshelf | `geometry-preregistration`, 터미널 dry-run | 결과를 보기 전에 판정 규칙 동결 |
| 반례·대조 실험 | `GeometryRunnerAgent` + `geometry-search-cpu` | — | 조건·비용 확인 후 한 번만 승인 |
| 독립 재검증 | — | Copilot Chat이 코드 작성, 터미널에서 재생 | 원격 숫자와 로컬 숫자 대조 |
| 증명 검토·판정 | `GeometryCriticAgent` | `scientific-critical-thinking` | 사전등록대로 최종 판정 |

Discovery 에이전트의 모델과 Bookshelf·도구는 진행자가 미리 구성한다(학생이 만들거나 바꾸지 않는다).
Copilot Chat은 Discovery 요청을 보내는 경로가 아니다. Discovery 요청은 가운데 Session에서 보내고, Copilot Chat은 코드·파일·스킬 작업에 쓴다.

## 단계

| 단계 | 산출물 | 시간 |
|---|---|---|
| [0. 준비](00-setup.md) | Open in workbench, Copilot 로그인, 터미널에 저장소·스킬 준비, AI capabilities 확인, 내 세션 1개 | 30분 |
| [1. 문헌과 추측](01-conjecture.md) | Scout 검색 원응답, 논문 카드와 Bookshelf 대조표, Librarian 추측 표, 손 반례 | 40분 |
| [2. 반례 탐색과 가설](02-counterexample.md) | Runner extreme 실행, Planner 가설, 사전등록 카드, Runner controlled 실행 | 60분 |
| [3. 독립 재검증](03-implement-bench.md) | witness 재계산 코드(PASS), controlled 터미널 재생과 Runner 보고 대조 | 40분 |
| [4. 증명 검토와 판정](04-proof-review.md) | Critic 검토, 사전등록 판정표, 결론 감사, 결론 세 문장 | 40분 |

Runner 실행은 2단계에서 두 번(extreme, controlled)이다. random preset과 custom 임계 n 탐색은 시간이 남을 때의 선택 과제다.

## 규칙

- **Workbench 세션은 학생(또는 팀)당 하나.** 다섯 에이전트 모두 같은 가운데 Session에서 부른다. Critic이 Runner 결과를 찾을 수 있게 하기 위해서다.
- **대상·내용·비용을 확인한 뒤 한 번만 보낸다.** 응답이 늦어도 다시 보내지 말고 Agent Logs에서 기존 응답 상태를 확인한다. 같은 세션에는 앞 응답이 끝난 뒤에만 다음 요청을 보낸다.
- **응답 시간:** Scout·Librarian·Planner·Critic은 약 2~5분, Runner는 약 10분이다. Runner의 탐색 계산은 수 초이고 나머지는 노드 확인·컨테이너 기동과 계산 뒤 결과 공유·보고서 저장이다. 기다리는 동안 Copilot Chat과 터미널 과제를 한다.
- **Runner 동시 실행은 3건이다.** 노드풀 `cpuv5`는 노드 1대(할당 가능 3 CPU)이고 실행당 1 CPU를 쓴다. 인원이 많으면 팀(3~4명)당 세션 하나로 진행하고, 대기열이 길어도 재제출하지 않는다.
- **Copilot Chat 승인:** 터미널 명령과 파일 쓰기는 내용을 읽고 **Allow once**로 하나씩 승인한다. 전체 자동 승인을 쓰지 않는다. Configure Tools에서 Discovery MCP 도구(`discovery-agents` 등)가 켜져 있으면 끈다. Copilot 크레딧과 Azure 사용료는 따로 센다.
- **에이전트의 말을 그대로 믿지 않는다.** Scout의 서지는 Bookshelf 카드와 DOI로, Planner의 명세는 터미널 dry-run으로, Runner의 숫자는 정수 좌표 재계산과 같은 명세의 재생으로 확인한다.
- **가설은 결과를 보기 전에 동결한다.** 사전등록 카드를 쓴 뒤 controlled 실행을 보낸다. 결과를 본 뒤의 설명은 "탐색적 관찰"로 따로 적는다.
- **반례 없음은 증명이 아니다.** `completed=false` 실행은 근거로 쓰지 않는다. 퇴화(네 점 공원) 인스턴스는 Delaunay가 유일하지 않으므로 반례로 세지 않는다.
- **에이전트 답변 문장은 실행마다 다르다.** 리허설과 표현이 달라도 되고, 통과 기준(도구 호출·자료 ID·수치)만 확인한다.

진행자 준비 절차와 리허설 기대값은 [진행자 기록](../../docs/instructor/runbook.md#고급과정-계산기하discovery)에 있다.
