# 2. 반례 탐색과 가설 (60분)

**목표:** 극단 구성으로 추측을 먼저 깨 보고(탐색), 그 관측의 원인에 대한 가설을 **결과를 보기 전에** 동결한 뒤,
처리군과 대조군을 함께 돌리는 대조 실험으로 확인한다.

| 실험 | 명세 | 의도 | Runner 실행 |
|---|---|---|---|
| 탐색 | [extreme.json](../../scenarios/geometry-mwt/presets/extreme.json) — 정다각형 한 꼭짓점을 1e-4·R만큼 민 구성(n=8~80), 언덕오르기 | 최악의 경우를 일부러 만든다 | 2-1 |
| 대조 | [controlled.json](../../scenarios/geometry-mwt/research/controlled.json) — pushed(처리군), near_circle·uniform(대조군), 같은 seed·sizes·trials | 탐색에서 본 현상의 원인을 가른다 | 2-4 |
| (선택) | [random.json](../../scenarios/geometry-mwt/presets/random.json) — 무작위 볼록다각형 15,500개(n=4~20) | 흔한 경우에서 추측이 버티는가 | 2-6 |

Runner는 도구 이미지에 미리 넣어 둔 검증된 탐색 코드(`/opt/geometry/run_geometry.py`)를 **한 줄로만** 실행한다.
에이전트가 기하 코드를 새로 쓰지 않게 해서 입력 조건을 고정하고, 결과를 다른 사람의 실행과 비교할 수 있게 한다([도구 설명](../../tools/geometry/README.md)).

## 2-1. extreme 반례 탐색 (Discovery · Runner, Azure 계산 비용 발생)

가운데 **Session**에서 `GeometryRunnerAgent`를 선택한다. 보내기 전에 확인한다: 프로젝트 `waterdemo`, 도구 `geometry-search-cpu`, 프리셋 `extreme`,
노드풀 `cpuv5`, 1회 실행, 진행자가 안내한 비용. 조건이 제시되지 않거나 서로 다르면 보내지 말고 진행자에게 확인한다.
**Workbench가 별도 확인 없이 바로 계산을 시작할 수 있으므로 보내기 버튼이 곧 승인이다.**

> PRESET=extreme 으로 geometry-search-cpu 도구를 한 번만 실행해 줘. 스크립트는 지시된 한 줄(EXTRA = [])만 쓰고, 끝나면 판정, 최대 W(DT)/W(MWT)와 n, self_check_issues, 출력 파일 위치를 보고하고 보고서를 저장해 줘. 추가로 worst_case.json을 읽어 그 내용을 JSON 코드 블록으로 그대로 붙여 줘. 실행 시작·완료 시각도 알려 줘.

Runner는 약 10분 걸린다. 탐색 계산 자체는 수 초이고 나머지는 노드 확인·컨테이너 기동, 그리고 계산 뒤 결과 공유·보고서 저장(약 6분)이다.
Session에 `GetNodePoolContext` → `geometry-search-cpu-Executepython3Code` → `UpdateResourceDetails` → `ShareResource` → `PreviewResource` → `WriteResource` 순서로 진행 표시가 보인다.
계산이 끝난 뒤에도 공유·저장 단계가 몇 분 이어지므로 멈춘 것으로 보지 않는다.
3분 뒤 Agent Logs를 확인하고 이후 2분 간격으로 최대 15분 확인한다. 늦어도 다시 보내지 않는다.
**기다리는 동안 [3-1](03-implement-bench.md#3-1-witness-재계산-코드-copilot-chat)의 재계산 코드를 Copilot Chat으로 먼저 작성한다.**

응답이 오면 **Agent Logs (Foundry)**에서 이 요청의 도구 호출 행과 최종 메시지 행을 열어 응답 ID와 Raw Log(시작·완료 시각, 상태, 로그)를 기록한다.

- **통과:** Raw Log의 상태와 `verdicts`·`max_dt_ratio`·`worst_n`·`completed` 값이 에이전트 답변과 같다.
- Raw Log에 오류가 있거나 상태를 확인할 수 없으면 성공이나 최종 실패로 단정하지 않는다. 응답 ID·시각·correlation ID를 보존하고 진행자에게 기존 workload를 확인받는다.
- 진행자가 기존 workload가 없다고 확인해 **같은 세션에서 다시 보낼 때**만 [요청] 끝에 `스크립트 파일 이름은 run_extreme_r2.py로 해 줘.`를 붙인다.
  같은 대화에 `run_extreme.py`가 이미 있으면 도구가 계산 제출 전에 `Error: A file named 'run_extreme.py' already exists in this conversation.`로 거부한다(계산 실패가 아니며 비용 없음).

답변의 `worst_case.json` 코드 블록은 Copilot Chat에 붙여 `geo-lab/notes/worst_case_extreme.json`으로 **고치지 않고** 저장하게 한다(Allow once). 3-1에서 재계산한다.

**관찰 메모:** 최대 비율을 만든 Delaunay 삼각분할이 한 꼭짓점에서 뻗은 부채꼴(`dt_is_fan`)인가? n이 커질 때 비율은 어떻게 변하는가? 이것이 2-2의 출발점이다.

## 2-2. Planner에게 가설과 대조 실험 설계 받기 (Discovery)

extreme 응답이 끝난 뒤, 같은 세션에서 `GeometryPlannerAgent`를 선택한다. Planner는 Bookshelf 두 개(`geometry-notes`, `geometry-literature`)만 검색하고 계산은 하지 않는다.
[요청]의 관측 문장은 2-1에서 **내가 본 것**으로 고쳐 쓴다.

> 지식베이스 geometry-notes와 geometry-literature만 근거로, 볼록다각형에서 W(DT)/W(MWT)와 W(GT)/W(MWT)가 꼭짓점 수 n에 따라 어떻게 변하는지에 대한 반증 가능한 가설을 세우고 대조 실험을 설계해 줘. 관측: extreme 탐색에서 비율이 가장 큰 Delaunay 삼각분할은 한 꼭짓점에서 뻗은 부채꼴(dt_is_fan=true)이었다. 이 관측의 원인에 대한 기제 가설과 대립 설명을 함께 다뤄 줘. 명세는 지식베이스의 탐색 명세 형식만 쓰고 time_budget_seconds는 150 이하, sizes는 [20,40,60,80], trials는 3으로 해 줘. 측정값이나 판정 결과는 예측하지 마.

리허설에서 약 4분 걸렸다. Agent Logs에서 두 Bookshelf 검색 행(`…_geometry-notes`, `…_geometry-literature`)과 응답 ID를 기록한다.

| 확인 | 방법 |
|---|---|
| 자료 ID가 실제 ID인가 | 답변 아래 **Sources**와 대조한다. `geo-1`처럼 줄여 쓴 ID는 실제 ID(`geo-mwt-basics-v1` 등)로 바꿔 적는다 |
| 확인 수준이 메타데이터인 카드에서 정리·상수·"유계" 같은 결론을 끌어냈는가 | 1-2 카드와 `sources.json`의 `verification_level`로 확인한다. 끌어냈으면 "논리 비약"으로 표시한다 |
| 문헌 가설과 기제 가설(원인 추측)을 구분했는가 | 섞여 있으면 2-3에서 나눈다 |
| 대립 설명마다 그것을 가르는 대조군이 있는가 | 없는 대립 설명은 이번 실험으로 판정할 수 없다고 적는다 |
| 측정값이나 판정을 미리 썼는가 | 썼으면 지우고 근거로 쓰지 않는다 |

**Planner 명세를 터미널에서 먼저 돌려 본다(비용 없음).** 답변의 명세 JSON을 Copilot Chat에 붙여 `geo-lab/notes/planner_spec.json`으로 저장하게 한 뒤(Allow once), Workbench 터미널에서 실행한다.

```bash
cd /workspace/geo-lab && mkdir -p .local/plan && cp notes/planner_spec.json .local/plan/search.json \
  && uv run --no-sync python -c "import json; from discovery_lab.geometry import validate_spec, spec_digest; s=json.load(open('.local/plan/search.json')); validate_spec(s); print('spec ok', spec_digest(s)[:8])" \
  && uv run --no-sync python -m discovery_lab.geometry --input .local/plan --output .local/plan/out; echo "exit $?"
```

`validate_spec`은 필드 형식만 본다. 리허설에서 Planner 명세는 `spec ok`를 통과했지만 실행 0.15초 만에
`RuntimeError: could not sample a strictly convex polygon`으로 멈췄다(정수 좌표 상자가 작아 n=60·80에서 볼록다각형을 만들지 못함).
이렇게 실패하는 명세는 Runner에 보내지 않는다. **에이전트가 만든 명세는 터미널에서 끝까지 돌아간 뒤에만 계산에 쓴다.**

## 2-3. 가설 동결 (Copilot Chat · geometry-preregistration)

대조 실험은 반 전체가 같은 고정 명세 [controlled.json](../../scenarios/geometry-mwt/research/controlled.json)으로 한다. 결과를 서로 비교하고 3-3에서 재생하기 위해서다.
Planner의 설계는 이 명세와 비교하는 데 쓴다. **controlled 결과를 보기 전에** Copilot Chat에서 새 대화를 열고 아래처럼 보낸다.

> /geometry-preregistration 아래는 GeometryPlannerAgent 원응답(응답 ID resp_…)과 2-2 검토 메모, 1단계 추측 표, 2-1 extreme 관측이다. `geo-lab/scenarios/geometry-mwt/research/controlled.json`에 대해 H1~H3 사전등록 카드를 만들어 줘. digest 명령은 내가 승인한 뒤에만 실행하고, 파일은 아직 쓰지 마.
> (Planner 원응답, 검토 메모, 추측 표 붙여넣기)

카드에 반드시 들어가야 할 것:

- spec digest 앞 8자리(`7b65f545`). 다르면 명세가 바뀐 것이니 멈추고 진행자에게 알린다.
- 처리군(pushed)과 대조군(near_circle, uniform)이 각각 어떤 대립 설명을 가르는지.
- 가설마다 관측량, 기각 조건, 기각하지 못하는 조건. 예: "부채꼴 구조가 큰 비율의 원인이다"라는 기제 가설이라면, 부채꼴이 아닌(`dt_is_fan=false`) witness에서 어떤 값이 나오면 기각하는가?
- 결측 규칙: `completed=false`, 셀 누락, Runner 보고와 3-3 재생 불일치는 판정 보류.

내용을 확인한 뒤 `geo-lab/notes/prereg.md` 저장을 승인한다. **저장 뒤에는 고치지 않는다.** 저장 시각을 기록한다.

## 2-4. controlled 대조 실험 (Discovery · Runner, Azure 계산 비용 발생)

사전등록 카드를 저장한 뒤, 같은 세션에서 `GeometryRunnerAgent`를 선택하고 2-1과 같은 항목(프로젝트·도구·노드풀·1회 실행·비용)을 확인한다.
아래 [요청]을 **그대로** 한 번 보낸다. SPEC은 `controlled.json`을 한 줄로 쓴 것이다(내용 같음).

> PRESET=custom 으로 geometry-search-cpu 도구를 한 번만 실행해 줘. EXTRA는 아래 SPEC JSON 문자열 하나만 담은 목록이고, SPEC은 큰따옴표가 들어 있으니 작은따옴표 세 개로 감싼 파이썬 raw 문자열 r'''SPEC'''로 넣어 줘. 명세를 고치지 마. 스크립트 파일 이름은 run_controlled.py로 해 줘. 끝나면 판정, summary.md의 family·n별 표, spec_sha256 앞 8자리, self_check_issues, 출력 파일 위치를 보고하고 보고서를 저장해 줘. 실행 시작·완료 시각도 알려 줘. SPEC: {"format_version":1,"seed":20261207,"time_budget_seconds":150,"claims":{"dt_ratio_max":2.0,"greedy_ratio_max":2.0},"families":[{"name":"pushed","sizes":[20,40,60,80],"trials":3,"radius":1000000000,"push":0.0001},{"name":"near_circle","sizes":[20,40,60,80],"trials":3,"radius":1000000000,"jitter":0.001},{"name":"uniform","sizes":[20,40,60,80],"trials":3,"box":1000000}]}

2-1과 같은 방식으로 기다리고 Agent Logs에서 응답 ID와 Raw Log를 기록한다. 리허설에서 전송부터 최종 답변까지 9분 20초, 그중 탐색 계산은 4.6초(`summary.md`의 elapsed)였다.

- **통과:** 보고된 spec_sha256 앞 8자리가 `7b65f545`이고 `completed=true`, `self_check_issues`가 비어 있다.
- 기다리는 동안 [3-3](03-implement-bench.md#3-3-같은-명세를-터미널에서-재생해-runner-보고와-대조)의 터미널 재생을 먼저 돌려도 된다. 단, 재생 결과를 보기 전에 2-3 카드가 저장되어 있어야 한다.

## 2-5. 결과 파일 보기 (Workbench)

Runner 최종 답변 아래 **Generated files** 카드에 실행 파일이 모인다. controlled 리허설에서는 8개였다:
스크립트 `run_controlled*.py`, `search.json`, `manifest.json`, `results.json`, `summary.md`, `worst_case.json`, `ratio_vs_n.png`, 보고서 `geometry_run_<preset>_<8자리>.md`.

- 파일 이름을 누르면 Session 안에서 미리보기가 열린다. `summary.md`의 표는 여기서 복사해 3-3에서 Copilot Chat에 붙인다.
- **Show in project data**는 왼쪽 **Project data**의 저장 위치(`discoveryoutputs/waterdemo/<세션 slug>/<대화 ID>/toolOutputs/<ID>/`)를 연다. **Download all**은 전부 내려받는다.
- 8자리는 명세의 SHA-256 앞부분이다. 같은 명세면 모든 학생이 같은 값을 얻는다.

## 2-6. (선택) random 실행

시간이 남고 진행자가 허용하면 2-1의 요청에서 `PRESET=extreme`을 `PRESET=random`으로, 파일 이름을 `run_random.py`로 바꿔 같은 세션에서 한 번 보낸다. 실제 계산 약 20초다.

## 해석 질문

1. extreme에서 n이 커질 때 `max W(DT)/W(MWT)`는 어떻게 변하는가? `ratio_vs_n.png`를 보고 증가 추세를 식으로 추측한다.
2. controlled의 세 family 중 어느 것이 C1을 깼는가? witness의 `dt_is_fan`은 family마다 어떤가? 2-3 카드의 기각 조건에 비추어 기제 가설은 살아남는가?
3. Planner가 제안한 설계와 controlled.json의 차이는 무엇이고, 그 차이가 어떤 대립 설명을 가르지 못하게 만드는가?
4. C2(greedy)에서 반례가 없었다면 C2를 "증명됨"이라 쓸 수 있는가?
5. (random을 했다면) 무작위 탐색만 했다면 C1에 대해 어떤 결론을 냈을까?
