# 고급과정: 계산기하 연구를 Discovery에서 — Delaunay는 최소 가중 삼각분할에 얼마나 가까운가

**대상:** 00~03 또는 waterdemo 실습을 마친 대학원생. 계산기하 배경지식은 필요 없다. 약 2시간 30분.
**목표:** 슬라이드 Use case ②의 4단계(추측 정리 → 반례 탐색 → 구현·검증 → 증명 검토)를 한 연구 질문으로
끝까지 수행한다. 문헌 검색·시뮬레이션·검토는 **Discovery 에이전트**가, 코드 작성·독립 검증은
**VS Code의 GitHub Copilot**이 맡는다. 학생은 Copilot 한 화면에서 둘 다 지시한다.

연구 질문과 추측은 [문제 카드](../../scenarios/geometry-mwt/problem.md)에 있다.

## 구성

```text
VS Code + GitHub Copilot (Agent 모드, 모델은 각자 선택)
  │  postechDiscovery MCP — 쓰기·비용 요청마다 학생 승인(confirmWorkshopExecution)
  ▼
Discovery 프로젝트 waterdemo (진행자가 미리 구성)
  ├─ GeometryLibrarianAgent ─ 지식베이스 geometry-notes (Bookshelf, 교육용 원본 자료 3개)
  ├─ GeometryRunnerAgent ──── 도구 geometry-search-cpu → Supercomputer 노드풀 cpuv5 (실행당 1 CPU)
  └─ GeometryCriticAgent ──── geometry-notes + Runner가 공유한 실행 결과
        │
        ▼
  공유 결과(manifest.json, summary.md, worst_case.json, ratio_vs_n.png) → Workbench에서 열람
```

| 슬라이드 역할 | Discovery 구성 요소 | 학생이 Copilot으로 하는 일 |
|---|---|---|
| @Librarian | `GeometryLibrarianAgent` + 지식베이스 `geometry-notes` | 질문 보내기, 인용 자료 ID 대조 |
| @Runner | `GeometryRunnerAgent` + 도구 `geometry-search-cpu` | 탐색 요청, 실행 ID·상태 확인, 결과 회수 |
| Code 환경 | (로컬) VS Code + uv | 반례 독립 재검증 코드, custom 명세, Shapely 비교 |
| @Critic + 사람 | `GeometryCriticAgent` | 증명 스케치 검토 요청, 최종 판정은 사람이 |

Discovery 에이전트의 모델은 진행자가 Foundry에서 지정한다(학생이 바꾸지 않는다).
Copilot 쪽 모델은 VS Code에서 각자 고른다. 어느 모델이든 **Discovery 도구 호출 내역**이 있어야 실습 증거가 된다.

## 단계

| 단계 | 산출물 | 시간 |
|---|---|---|
| [0. 준비](00-setup.md) | `postechDiscovery` 연결, 내 대화 1개 | 20분 |
| [1. 추측 정리](01-conjecture.md) | Librarian 답변(자료 ID 인용), 추측 표, 손 반례 | 25분 |
| [2. 반례 탐색](02-counterexample.md) | Runner의 Supercomputer 실행 2건(실행 ID·Succeeded), 공유 결과 | 45분 |
| [3. 구현·검증](03-implement-bench.md) | 내가 만든 재검증 코드, custom 탐색(C1이 깨지는 n), 로컬 재생, (선택) Shapely 비교 | 30분 |
| [4. 증명 검토](04-proof-review.md) | Critic 검토, 사람의 점검표, 결론 세 문장 | 30분 |

## 규칙

- **대화는 학생(또는 팀)당 하나.** 세 에이전트 모두 같은 대화에서 부른다. Critic이 Runner의 결과를 찾을 수 있게 하기 위해서다.
- **승인 후 한 번만 제출.** Copilot이 `CreateResponse`를 부르기 전에 대상 에이전트·대화·메시지를 보여 주고 승인을 받는지 확인한다.
  응답이 늦어도 다시 보내지 않는다. `GetResponse`로 상태만 다시 확인한다.
- **Runner 응답은 5~10분 걸린다.** 실제 계산은 10~25초지만 노드 배정·컨테이너 기동·결과 정리가 대부분이다. 기다리는 동안 3단계 코드를 먼저 쓴다.
- **Runner 동시 실행은 3건이다.** 노드풀 `cpuv5`는 노드 1대(할당 가능 3 CPU)이고 실행당 1 CPU를 쓴다. 인원이 많으면 팀(3~4명)당 대화 하나로 진행하고, 대기열이 길어도 재제출하지 않는다.
- **에이전트 답변 문장은 실행마다 다르다.** 리허설 답변과 표현이 달라도 되고, 통과 기준(도구 호출·자료 ID·수치)만 확인한다.
- **조회 간격을 줄이지 않는다.** `GetResponse`를 한 번 볼 때마다 Copilot 요청이 쌓인다. 리허설(Copilot CLI)에서 Runner 1분 간격 조회 한 단계에 약 37 AI Credits가 들었다. 문서 프롬프트의 간격(Runner 3분 뒤 2분 간격, 나머지 1분 간격)을 그대로 쓴다.
- **에이전트의 숫자를 그대로 믿지 않는다.** 실행 ID는 `ListToolRuns`/`GetToolRunStatus`로, 반례는 정수 좌표로 로컬에서 다시 계산한다.
- **반례 없음은 증명이 아니다.** `completed=false` 실행은 근거로 쓰지 않는다.
- 퇴화(네 점 공원) 인스턴스는 Delaunay가 유일하지 않으므로 반례로 세지 않는다.

진행자 리허설 결과와 준비 절차는 [진행자 기록](../../docs/instructor/runbook.md)의 "고급과정 계산기하(Discovery)" 절에 있다.
