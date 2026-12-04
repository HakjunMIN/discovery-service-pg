---
name: postech-geometry-discovery
description: Use when a POSTECH participant works on the advanced computational-geometry lab (MWT, Delaunay, greedy triangulation, C0-C2 conjectures) with the Geometry Librarian, Runner or Critic Discovery agents.
---

# POSTECH 고급과정 계산기하 참조

[고급과정 실습](../../../labs/advanced-geometry/README.md)의 0~4단계 안내를 먼저 읽는다. 다른 실습(02-plan, 04-engine, waterdemo)의 절차를 섞지 않는다.

| 역할 | Discovery 에이전트 | 연결 |
|---|---|---|
| @Librarian 추측 표 | `GeometryLibrarianAgent` | 지식베이스 `geometry-notes` |
| @Runner 반례 탐색 | `GeometryRunnerAgent` | 도구 `geometry-search-cpu`(노드풀 `cpuv5`) |
| @Critic 증명 검토 | `GeometryCriticAgent` | 지식베이스 `geometry-notes` + 대화에 공유된 실행 결과 |

- 모든 요청은 `postechDiscovery`의 CreateResponse로 학생의 대화(GUID) 하나에 보낸다. 대화는 investigation `geo-workshop`에 학생 또는 팀당 하나다.
- 보내기 전에 대상 에이전트, 내용, Runner면 Azure 계산 비용을 보여 주고 승인을 받는다. `confirmWorkshopExecution=true`는 승인 후에만 쓴다.
- 보낸 뒤 GetResponse로 기다린다. Librarian·Critic은 약 2~5분(1분 간격 조회), Runner는 약 4~10분(3분 뒤 2분 간격 조회)이다. 조회마다 Copilot 요청이 쌓이므로 간격을 줄이지 않는다. 늦어도 다시 보내지 않는다. 같은 대화에는 앞 응답이 completed된 뒤에만 보낸다.
- Runner 요청은 실습 문서의 [요청] 문장을 그대로 쓴다. 에이전트가 기하 코드를 직접 쓰게 하지 않는다. custom 명세는 `validate_spec`을 먼저 통과해야 한다.
- 명세 필드는 `format_version`, `seed`, `time_budget_seconds`(≤ 200), `claims`, `families`(`name`·`sizes`(4~80)·`trials`와 family별 매개변수)뿐이다. family는 uniform, near_circle, pushed, climb.
- 실행 ID는 에이전트가 모른다. ListToolRuns(reverse=true, top=5)에서 "Tool execution started at" 시각으로 고르고 GetToolRunStatus의 `toolReport.logs`를 본다.
- 원격 숫자는 정수 좌표로 로컬 재계산(3-1)이나 같은 명세의 로컬 재생(3-3)을 통과한 것만 결론에 쓴다.
- "반례 없음"은 증명이 아니다. 일반 점집합 결과(Kirkpatrick 1980)를 볼록다각형 증명으로 쓰지 않는다. 퇴화(네 점 공원) 인스턴스는 비율에서 제외된다.

로컬 명령(비용 없음):

```bash
uv run --no-sync python -m postech_lab geometry verify --spec scenarios/geometry-mwt/presets/extreme.json --results <results-dir>
uv run --no-sync --with "shapely>=2.1,<3" python -m postech_lab geometry bench --spec scenarios/geometry-mwt/presets/extreme.json --per-cell 3
```
