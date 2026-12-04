# 3. 독립 재검증과 내 실험 (Copilot 코드 + @Runner custom)

**목표:** Discovery가 낸 숫자를 내 PC에서 **다른 코드**로 다시 계산하고, 내 연구 질문으로 custom 실험을 설계해 Supercomputer에서 돌린다.

| 단계 | 어디서 | 비용 |
|---|---|---|
| 3-1 재검증 코드 작성 | 내 PC, Copilot | 없음 |
| 3-2 custom 실험 | Discovery `GeometryRunnerAgent` | 소액(계산 노드 수 분 + 에이전트 모델 호출) |
| 3-3 같은 명세 로컬 재생 | 내 PC | 없음 |
| 3-4 정확 술어 vs Shapely(선택) | 내 PC | 없음 |

## 3-1. 독립 재검증 코드 (Copilot으로 작성)

2-1을 기다리는 동안 작성한다. 2-3에서 저장한 `.local/geo/worst_case_extreme.json`에는 정수 좌표(`points`)와
에이전트가 보고한 `mwt_weight`, `dt_weight`, `dt_ratio`, `dt_is_fan`이 있다.

> `notes/check_witness.py`를 만들어 줘. 인자로 받은 worst_case JSON(기본값 `.local/geo/worst_case_extreme.json`)을 읽고 두 가지로 다시 계산해.
> (A) `postech_lab.geometry.evaluate`에 정수 좌표를 넣은 결과.
> (B) 이 저장소 코드를 쓰지 않는 독립 계산: 경계 길이 합 + Klincsek O(n³) 동적계획법으로 MWT 가중치. `dt_is_fan`이 true이면 각 꼭짓점 a에서 다른 모든 꼭짓점으로 대각선을 그은 부채꼴 가중치 중 `dt_weight`와 같은 것이 있는지 찾아 그 꼭짓점 번호도 출력.
> A와 B의 `mwt_weight`, `dt_ratio`가 JSON 값과 상대오차 1e-12 이내면 `PASS`, 아니면 `FAIL`과 차이를 출력하고 종료 코드 1로 끝내. `uv run --no-sync python notes/check_witness.py`로 실행해서 결과를 보여 줘.

**통과(리허설 값):** `n=80`, `mwt_weight` 34677671096.73743, `dt_ratio` 3.1134014853027026,
부채꼴 꼭짓점 76, `PASS`. B는 1초 이내에 끝난다.

Copilot이 만든 코드가 이상하면 아래 한 줄로 A만 먼저 확인한다.

```bash
uv run --no-sync python -c "import json; from postech_lab import geometry as g; w=json.load(open('.local/geo/worst_case_extreme.json')); r=g.evaluate([tuple(p) for p in w['points']]); print(r['dt_ratio']==w['dt_ratio'], r['dt_ratio'], r['dt_is_fan'])"
```

**왜 두 번 계산하나:** A는 Runner와 같은 코드라 "전송 중 바뀌지 않았다"만 보장한다. B는 다른 알고리즘이라
"코드 버그로 생긴 숫자가 아니다"까지 보장한다. 논문에 쓰는 숫자는 B까지 통과한 것만 쓴다.

## 3-2. 내 질문으로 custom 실험 (Azure 계산 비용 발생)

`ratio_vs_n.png`에서 extreme의 최대 비율은 n=32에서 약 1.77, n=48에서 약 2.24였다.
**연구 질문: C1(비율 ≤ 2)이 처음 깨지는 n은 얼마인가?** 그 사이만 촘촘히 본다.

명세 형식은 지식베이스 `geo-greedy-protocol-v1`에 있는 것만 허용된다(`format_version`, `seed`, `time_budget_seconds`,
`claims`, `families`의 `name`·`sizes`·`trials`와 family별 매개변수). Librarian이 다른 필드를 제안했다면 쓰지 않는다.

> `.local/geo/custom_threshold.json` 파일을 아래 [명세] 내용 그대로 만들고, `uv run --no-sync python -c "import json; from postech_lab.geometry import validate_spec; validate_spec(json.load(open('.local/geo/custom_threshold.json'))); print('spec ok')"`로 검증해 줘.
> `spec ok`가 나오면 `postechDiscovery`의 CreateResponse로 대화 `<대화>`에 에이전트 `GeometryRunnerAgent`를 지정해 아래 [요청]을 보내 줘. [요청]의 SPEC 자리에는 파일 내용을 한 줄 JSON으로 고치지 말고 넣어. 보내기 전에 Azure 계산 비용이 생긴다는 점과 대상·내용을 보여 주고 내 승인을 받아. 보낸 뒤 3분 기다렸다가 GetResponse를 2분 간격으로 최대 15분 확인하고, completed가 되면 (1) 에이전트 답변 원문과 (2) 도구 출력에 있는 "Tool execution started at … completed at …" 문장을 그대로 보여 줘. 응답이 늦어도 다시 보내지 마.
>
> [명세]
> `{"format_version": 1, "seed": 7, "time_budget_seconds": 120, "claims": {"dt_ratio_max": 2.0, "greedy_ratio_max": 2.0}, "families": [{"name": "pushed", "sizes": [38, 39, 40, 41], "trials": 2, "radius": 1000000000, "push": 0.0001}]}`
>
> [요청] PRESET=custom 으로 geometry-search-cpu 도구를 한 번만 실행해 줘. EXTRA는 아래 SPEC JSON 문자열 하나만 담은 목록이다. 명세를 고치지 마. 끝나면 판정, summary.md의 n별 표, self_check_issues, 출력 파일 URI를 보고하고 보고서를 WriteResource로 저장해 줘.
> SPEC: <파일 내용>

명세가 틀리면 `validate_spec`이 오류를 내고, 그래도 보냈다면 도구가 종료 코드 2로 거부한다. 2-2처럼 실행 ID와 로그도 확인한다.

**기대값(로컬 기준선, `spec_sha256` a93f6849…):**

| n | max W(DT)/W(MWT) | max W(GT)/W(MWT) |
|---|---|---|
| 38 | 1.938501 | 1.012646 |
| 39 | 1.969845 | 1.011031 |
| 40 | **2.002519** | 1.013433 |
| 41 | 2.029051 | 1.019055 |

판정은 C0·C1 refuted, C2 no_counterexample_found. **주의:** 판정의 C1 witness는 비율이 **가장 큰** n=41이다.
"처음 깨지는 n"은 판정이 아니라 n별 표에서 읽는다(이 명세에서는 n=40). 이것도 이 family·매개변수에서의 값일 뿐
모든 볼록다각형에 대한 최소 n은 아니다.

리허설(2026-12-04, Copilot CLI, 1 CPU 도구)에서 Copilot이 명세를 만들고 `spec ok`를 확인한 뒤 한 번 보냈다.
도구 실행은 Succeeded였다. 제출부터 완료까지 약 4분, 계산은 1.5초였다. n별 값과 판정은 위 표와 같았다.
보고서는 `geometry_run_custom_a93f6849.md`로 저장됐다.

다른 질문을 해도 된다(예: `push`를 0.001·0.00001로 바꾸면 임계 n이 바뀌는가). 한 번에 하나만 바꾸고,
`time_budget_seconds` ≤ 200, n ≤ 80을 지킨다. 같은 대화에서는 앞 응답이 끝난 뒤 보낸다.

## 3-3. 같은 명세를 로컬에서 재생

탐색은 `seed`·family·n·trial로 정해지는 결정적 계산이다. 같은 명세는 어디서 돌려도 같은 숫자가 나와야 한다.

> `notes/replay_spec.py`를 만들어 줘. 명세 파일 경로를 받아 `postech_lab.geometry.search`로 로컬에서 실행하고, `spec_sha256` 앞 8자리, n별 최대 W(DT)/W(MWT)·W(GT)/W(MWT) 표, 각 claim의 판정을 출력해. `.local/geo/custom_threshold.json`으로 실행해서 Runner 답변의 표와 나란히 비교해 줘.

**통과:** `spec_sha256` 앞 8자리(`a93f6849`)와 n별 값이 Runner 보고와 같다. 로컬 실행은 1초 이내다.
다르면 명세 문자열이 바뀐 것이다. Runner 보고서 파일 이름 `geometry_run_custom_<8자리>.md`의 8자리와도 대조한다.

## 3-4. 정확 술어 vs Shapely/GEOS (선택, 로컬)

`src/postech_lab/geometry.py`의 `orient`, `incircle`, `delaunay`, `mwt`를 Copilot에게 설명시킨다.

> `orient`, `incircle`, `delaunay`, `mwt`를 설명하고, 왜 float 대신 정수 행렬식을 쓰는지, 네 점이 한 원 위에 있으면 `delaunay`가 무엇을 하는지 코드 줄을 인용해서 설명해 줘.

Shapely는 선택 의존성이다. 실습 환경을 바꾸지 않도록 일회성으로 추가해 실행한다.

```bash
uv run --no-sync --with "shapely>=2.1,<3" python -m postech_lab geometry bench --spec scenarios/geometry-mwt/presets/extreme.json --per-cell 3
```

출력의 `agree`/`differ`/`degenerate_skipped`와 `exact_ms`/`geos_ms`를 표로 옮긴다.
진행자 리허설에서는 비퇴화 인스턴스 27개 모두 일치했고, n=80에서 GEOS가 약 600배 빨랐다.

정사각형처럼 네 점이 한 원 위에 있으면 두 대각선 모두 Delaunay다.

```bash
uv run --no-sync --with "shapely>=2.1,<3" python -c "import shapely; from shapely.geometry import MultiPoint; print(shapely.delaunay_triangles(MultiPoint([(0,0),(10,0),(10,10),(0,10)])))"
uv run --no-sync python -c "from postech_lab import geometry as g; g.delaunay([(0,0),(10,0),(10,10),(0,10)])"
```

GEOS는 하나를 골라 답하고, 정확 구현은 `DegenerateInput`으로 거부한다. 어느 쪽이 연구용으로 안전한지 한 문단으로 쓴다.

## 산출물

`notes/geometry.md`에 추가한다.

- 3-1 결과: PASS/FAIL, n, 비율, 부채꼴 꼭짓점.
- 3-2 질문 한 줄, 명세, 실행 ID, n별 표, 3-3 로컬 재생과 일치 여부.
- (선택) 3-4 표와 퇴화 처리에 대한 한 문단.
