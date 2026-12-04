# 2. 반례 탐색 (@Runner = `GeometryRunnerAgent` + Discovery Supercomputer)

**목표:** 같은 추측을 "무작위 대량 탐색"과 "극단 구성"으로 시험하고, 실행 ID·로그·정수 좌표로 결과를 직접 확인한다.

| 프리셋 | 인스턴스 | 의도 |
|---|---|---|
| [extreme.json](../../scenarios/geometry-mwt/presets/extreme.json) | 정다각형 한 꼭짓점을 1e-4·R만큼 민 구성(n=8~80), 언덕오르기 | 최악의 경우를 일부러 만든다 |
| [random.json](../../scenarios/geometry-mwt/presets/random.json) | 무작위 볼록다각형 15,500개(n=4~20) | 흔한 경우에서 추측이 버티는가 |

Runner는 도구 이미지에 미리 넣어 둔 검증된 탐색 코드(`/opt/geometry/run_geometry.py`)를 **한 줄로만** 실행한다.
에이전트가 기하 코드를 새로 쓰지 않게 해서 입력 조건을 고정하고, 결과를 다른 사람의 실행과 비교할 수 있게 한다.
([도구 설명](../../tools/geometry/README.md))

## 2-1. extreme 실행 요청 (Azure 계산 비용 발생)

> `postechDiscovery`의 CreateResponse로 대화 `<대화>`에 에이전트 `GeometryRunnerAgent`를 지정해 아래 [요청]을 글자 그대로 보내 줘. 보내기 전에 Azure 계산 비용이 생긴다는 점과 대상·내용을 보여 주고 내 승인을 받아. 보낸 뒤 3분 기다렸다가 GetResponse를 2분 간격으로 최대 15분 확인하고, 진행 중에는 지금까지 호출된 도구 이름만 짧게 알려 줘. completed가 되면 (1) 에이전트 답변 원문과 (2) 도구 출력에 있는 "Tool execution started at … completed at …" 문장을 그대로 보여 줘. 응답이 늦어도 다시 보내지 마.
>
> [요청] PRESET=extreme 으로 geometry-search-cpu 도구를 한 번만 실행해 줘. 스크립트는 지시된 한 줄(EXTRA = [])만 쓰고, 끝나면 판정, 최대 W(DT)/W(MWT)와 n, self_check_issues, 출력 파일 URI를 보고하고 보고서를 WriteResource로 저장해 줘. 추가로 worst_case.json을 PreviewResource로 읽어 그 내용을 JSON 코드 블록으로 그대로 붙여 줘.

진행 순서(리허설): `GetNodePoolContext` → `geometry-search-cpu-Executepython3Code` → `UpdateResourceDetails` → `ShareResource` →
`PreviewResource` ×3 → `WriteResource` → 답변. 요청부터 답변까지 약 10분, 그중 실제 계산은 약 10초였다.
나머지는 노드 배정과 컨테이너 기동이다. **기다리는 동안 [3단계](03-implement-bench.md)의 3-1 코드를 먼저 작성한다.**

## 2-2. 실행 ID와 로그 확인 (에이전트 말과 독립)

에이전트는 Supercomputer의 실행 ID를 알지 못한다. 실행 기록에서 직접 찾는다.

> `postechDiscovery`의 ListToolRuns를 reverse=true, top=5로 호출해서, createdAt이 방금 본 "Tool execution started at" 시각과 같은 실행을 찾아 줘. 그 ID로 GetToolRunStatus를 호출해 status와 toolReport.logs의 JSON 한 줄을 그대로 보여 줘.

프로젝트를 여러 학생이 함께 쓰므로 목록에는 다른 사람의 실행도 있다. **시각으로 내 실행을 고른다.**
**통과:** 같은 ID에서 `Succeeded`, 로그 JSON의 `verdicts`·`max_dt_ratio`·`worst_n`·`completed`가 에이전트 답변과 같다.
`NotStarted`가 길어도 재제출하지 않는다(노드가 0대에서 시작하면 수 분 걸린다).

## 2-3. 반례 좌표를 내 PC로 가져와 재검증

> 방금 GetResponse 답변의 worst_case.json 코드 블록을 `.local/geo/worst_case_extreme.json`으로 그대로 저장해 줘. 내용을 고치지 마.

그다음 [3-1](03-implement-bench.md#3-1-독립-재검증-코드-copilot으로-작성)에서 만든 재검증 코드로 확인한다.
**원격 숫자는 정수 좌표에서 로컬로 다시 계산해 같을 때만 쓴다.**

## 2-4. random 실행 요청

2-1의 [요청]에서 `PRESET=extreme`을 `PRESET=random`으로 바꿔 같은 방식으로 보낸다. 같은 대화에서 **앞 응답이 completed된 뒤** 보낸다.
2-2처럼 실행 ID와 로그를 확인한다. random은 실제 계산 약 20초다.

## 2-5. Workbench에서 결과 보기

Workbench에서 내 대화 `geo-<내ID>`를 열고, Runner가 공유한 출력(`geometry_search_extreme_outputs` 등)에서
`summary.md`와 `ratio_vs_n.png`를 연다. 보고서 파일 `geometry_run_extreme_<8자리>.md`도 있다.
8자리는 명세의 SHA-256 앞부분이다. 같은 프리셋이면 모든 학생이 같은 값을 얻는다.

## 해석 질문

1. random에서 C1 판정은? 최대 비율은 n에 따라 커지는가?
2. extreme에서 n이 커질 때 `max W(DT)/W(MWT)`는 어떻게 변하는가? `ratio_vs_n.png`를 보고 증가 추세를 식으로 추측한다.
3. 두 프리셋의 C1 결과가 다른 이유는? 무작위 탐색만 했다면 어떤 결론을 냈을까?
4. C2(greedy)는 두 프리셋 모두에서 반례가 없었다. 이것으로 C2를 "증명됨"이라 쓸 수 있는가?
