# 3. 독립 재검증 (40분)

**목표:** Discovery가 낸 숫자를 Workbench 터미널에서 **다른 코드**와 **같은 명세의 재생**으로 다시 계산해, 원격 보고와 일치하는 숫자만 결론에 남긴다.
이 단계의 계산은 모두 Workbench 터미널에서 하며 Azure 계산 비용이 없다(3-2 선택 과제 제외).

| 절 | 어디서 | 비용 |
|---|---|---|
| 3-1 witness 재계산 코드 | Copilot Chat이 작성, 터미널에서 실행 | Copilot 사용량 |
| 3-2 (선택) 임계 n custom 실험 | Session의 `GeometryRunnerAgent` | Azure 계산 + 에이전트 모델 호출 |
| 3-3 controlled 재생과 대조 | 터미널, Copilot Chat | 없음(Copilot 사용량 제외) |
| 3-4 (선택) 정확 술어 vs Shapely | 터미널 | 없음 |

## 3-1. witness 재계산 코드 (Copilot Chat)

2-1 Runner를 기다리는 동안 작성한다. 2-1에서 저장한 `geo-lab/notes/worst_case_extreme.json`에는 정수 좌표(`points`)와
Runner가 보고한 `mwt_weight`, `dt_weight`, `dt_ratio`, `dt_is_fan`이 있다. Copilot Chat에 아래처럼 요청한다.

> `geo-lab/notes/check_witness.py`를 만들어 줘. 인자로 받은 worst_case JSON(기본값 `notes/worst_case_extreme.json`)을 읽고 두 가지로 다시 계산해.
> (A) `discovery_lab.geometry.evaluate`에 정수 좌표를 넣은 결과.
> (B) 이 저장소 코드를 쓰지 않는 독립 계산: 경계 길이 합 + Klincsek O(n³) 동적계획법으로 MWT 가중치를 구해. 부채꼴이면 각 후보 꼭짓점의 삼각형을 반시계 방향으로 맞추고, 각 외접원에 대해 다른 모든 점이 정수 incircle 판정으로 엄격히 밖에 있는지 검사해. 통과한 부채꼴의 가중치로 DT/MWT 비율을 계산해. 같은 길이라는 이유만으로 Delaunay라고 판정하지 마.
> A와 B의 `mwt_weight`, `dt_ratio`가 JSON 값과 상대오차 1e-12 이내일 때만 `PASS`로 해. 부채꼴이 아닌 입력에서 B가 독립 DT를 구하지 않았거나 공원점이 있으면 `미검증`, 불일치하면 `FAIL`과 차이를 출력해. 둘 다 종료 코드 1로 끝내. `cd /workspace/geo-lab && uv run --no-sync python notes/check_witness.py`로 실행해서 결과를 보여 줘.

파일 쓰기와 터미널 실행은 각각 Allow once. Copilot이 실행 결과 대신 "통과할 것"이라고만 말하면 직접 터미널에서 실행한다.

**통과:** `PASS`이고 n·`dt_ratio`·부채꼴 꼭짓점이 Runner 답변과 같다. B는 1초 이내에 끝난다.
Copilot이 만든 코드가 이상하면 아래 한 줄로 A만 먼저 확인한다.

```bash
cd /workspace/geo-lab && uv run --no-sync python -c "import json; from discovery_lab import geometry as g; w=json.load(open('notes/worst_case_extreme.json')); r=g.evaluate([tuple(p) for p in w['points']]); print(r['dt_ratio']==w['dt_ratio'], r['dt_ratio'], r['dt_is_fan'])"
```

**왜 두 번 계산하나:** A는 같은 코드로 원격 수치를 재현한다. B는 원래 좌표에서 MWT와 비퇴화 Delaunay 조건을 별도로 확인한다. 이번 좌표에서의 일치이지 모든 구현 오류가 없다는 증명은 아니다.
Copilot에게 B의 incircle 판정이 정수 행렬식인지, 부동소수 비교가 섞였는지 코드 줄을 인용해 설명하게 하고 직접 읽는다.

## 3-2. (선택) 임계 n을 찾는 custom 실험 (Discovery · Runner, Azure 계산 비용 발생)

extreme의 `ratio_vs_n.png`에서 C1(비율 ≤ 2)이 깨지기 시작하는 구간을 찾아 그 사이만 촘촘히 본다. **연구 질문: C1이 처음 깨지는 n은 얼마인가?**
2-2에서처럼 명세를 터미널에서 먼저 끝까지 돌려 본 뒤에만 보낸다.

```bash
cd /workspace/geo-lab && mkdir -p .local/thr && cat > .local/thr/search.json <<'EOF'
{"format_version": 1, "seed": 7, "time_budget_seconds": 120, "claims": {"dt_ratio_max": 2.0, "greedy_ratio_max": 2.0}, "families": [{"name": "pushed", "sizes": [38, 39, 40, 41], "trials": 2, "radius": 1000000000, "push": 0.0001}]}
EOF
uv run --no-sync python -m discovery_lab.geometry --input .local/thr --output .local/thr/out && cat .local/thr/out/summary.md
```

로컬에서 끝까지 돌았으면, 진행자가 허용한 경우에만 같은 세션에서 `GeometryRunnerAgent`에 2-4와 같은 형식으로 보낸다(파일 이름 `run_threshold.py`, SPEC은 위 JSON 한 줄).
판정의 C1 witness는 비율이 **가장 큰** n이다. "처음 깨지는 n"은 n별 표에서 읽는다. 이것도 이 family·매개변수에서의 값일 뿐 모든 볼록다각형에 대한 최소 n은 아니다.
다른 질문을 해도 된다(예: `push`를 0.001·0.00001로 바꾸면 임계 n이 바뀌는가). 한 번에 하나만 바꾸고 `time_budget_seconds` ≤ 200, n ≤ 80을 지킨다.

## 3-3. 같은 명세를 터미널에서 재생해 Runner 보고와 대조

탐색은 `seed`·family·n·trial로 정해지는 결정적 계산이다. 같은 명세는 어디서 돌려도 같은 숫자가 나와야 한다.
**2-3 사전등록 카드를 저장한 뒤에** 실행한다.

```bash
cd /workspace/geo-lab && mkdir -p .local/ctl && cp scenarios/geometry-mwt/research/controlled.json .local/ctl/search.json \
  && time uv run --no-sync python -m discovery_lab.geometry --input .local/ctl --output .local/ctl/out \
  && uv run --no-sync python -m discovery_lab geometry verify --spec scenarios/geometry-mwt/research/controlled.json --results .local/ctl/out \
  && cat .local/ctl/out/summary.md
```

Workbench 터미널에서 약 8초 걸린다. `verify`는 `results.json`의 모든 witness를 정수 좌표에서 다시 계산하고 spec 지문을 대조한다(`독립 재계산 검증 통과`).
그다음 Copilot Chat에 Runner 답변의 family·n별 표(또는 Project data에서 연 Runner의 `summary.md`)를 붙여 대조를 맡긴다.

> 아래는 GeometryRunnerAgent가 보고한 controlled 실행 표(응답 ID resp_…)다. `geo-lab/.local/ctl/out/summary.md`와 `results.json`을 읽어 family·n마다 max W(DT)/W(MWT), max W(GT)/W(MWT), 판정을 나란히 놓은 대조표를 만들고, 소수 6자리까지 다른 칸과 spec_sha256 앞 8자리 일치 여부를 표시해 줘. 각 family·n의 최대 비율 witness의 `trial`과 `dt_is_fan` 값도 `results.json`의 `best_dt`·`best_greedy`에서 읽어 열로 추가하고, 표 위에 명세의 seed와 trials를 적어 줘. 값을 추정하지 말고 파일에 없는 값은 `없음`으로 써.

**통과:** spec 앞 8자리(`7b65f545`)와 모든 칸이 같다. 하나라도 다르면 그 셀은 4단계에서 `판정 보류`다. 재제출하지 않는다.
`dt_is_fan` 열은 2-3 카드의 기제 가설을 판정하는 데 쓴다. 필요하면 해당 witness의 좌표로 3-1 코드를 다시 돌린다.
max DT 비율과 max GT 비율은 서로 다른 trial에서 나올 수 있다(리허설 pushed n=80: `best_dt` trial 0, `best_greedy` trial 2). 두 최대값을 한 인스턴스의 성질로 묶어 설명하지 않는다.

## 3-4. 정확 술어 vs Shapely/GEOS (선택)

`src/postech_lab/geometry.py`의 `orient`, `incircle`, `delaunay`, `mwt`를 Copilot Chat에게 설명시킨다.

> `geo-lab/src/postech_lab/geometry.py`의 `orient`, `incircle`, `delaunay`, `mwt`를 설명하고, 왜 float 대신 정수 행렬식을 쓰는지, 네 점이 한 원 위에 있으면 `delaunay`가 무엇을 하는지 코드 줄을 인용해서 설명해 줘.

Shapely는 선택 의존성이다. 실습 환경을 바꾸지 않도록 일회성으로 추가해 실행한다.

```bash
cd /workspace/geo-lab && uv run --no-sync --with "shapely>=2.1,<3" python -m discovery_lab geometry bench --spec scenarios/geometry-mwt/presets/extreme.json --per-cell 3
```

출력의 `agree`/`differ`/`degenerate_skipped`와 `exact_ms`/`geos_ms`를 표로 옮긴다.
정사각형처럼 네 점이 한 원 위에 있으면 두 대각선 모두 Delaunay다.

```bash
uv run --no-sync --with "shapely>=2.1,<3" python -c "import shapely; from shapely.geometry import MultiPoint; print(shapely.delaunay_triangles(MultiPoint([(0,0),(10,0),(10,10),(0,10)])))"
uv run --no-sync python -c "from discovery_lab import geometry as g; g.delaunay([(0,0),(10,0),(10,10),(0,10)])"
```

GEOS는 하나를 골라 답하고, 정확 구현은 `DegenerateInput`으로 거부한다. 어느 쪽이 연구용으로 안전한지 한 문단으로 쓴다.

## 산출물

`geo-lab/notes/geometry.md`에 추가한다.

- 3-1 결과: PASS/FAIL, n, 비율, 부채꼴 꼭짓점.
- 3-3 대조표: spec 지문, family·n별 값 일치 여부, witness별 `dt_is_fan`, Runner 응답 ID.
- (선택) 3-2 질문·명세·응답 ID·n별 표, 3-4 표와 퇴화 처리에 대한 한 문단.

다음: [4. 증명 검토와 판정](04-proof-review.md)
