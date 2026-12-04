# 2. 반례 탐색 (@Runner, Discovery CPU 노드풀)

**목표:** 같은 추측에 대해 “무작위 대량 탐색”과 “극단 구성”을 비교한다.

| 프리셋 | 인스턴스 | 의도 |
|---|---|---|
| [random.json](../../scenarios/geometry-mwt/presets/random.json) | 무작위 볼록다각형 15,500개(n=4~20) | 흔한 경우에서 추측이 버티는가 |
| [extreme.json](../../scenarios/geometry-mwt/presets/extreme.json) | 정다각형 한 꼭짓점을 1e-4·R 안쪽으로 민 구성(n=8~80), 언덕오르기 | 최악의 경우를 일부러 만든다 |

## 미리보기 → 제출

```bash
uv run --no-sync python -m postech_lab geometry run --config .local/workshop.toml --spec scenarios/geometry-mwt/presets/random.json --output .local/geo-random
uv run --no-sync python -m postech_lab geometry run --config .local/workshop.toml --spec scenarios/geometry-mwt/presets/extreme.json --output .local/geo-extreme
```

미리보기의 `max_instances`, `time_budget_seconds`(≤240초), `max_cpu: 2`를 확인하고 진행자 승인 후 `--execute`를 붙인다.

```bash
uv run --no-sync python -m postech_lab geometry run --config .local/workshop.toml --spec scenarios/geometry-mwt/presets/random.json --output .local/geo-random --execute --json
uv run --no-sync python -m postech_lab status --config .local/workshop.toml --run-dir .local/geo-random --json
```

노드가 0대에서 시작하면 `NotStarted`가 수 분(리허설 약 10분) 이어질 수 있다. 재제출하지 말고 `status`만 반복한다.

## 회수와 독립 재검증

```bash
uv run --no-sync python -m postech_lab geometry fetch --config .local/workshop.toml --run-dir .local/geo-random --json
```

- `raw/results.json`: 셀별 통계와 최악 사례의 **정수 좌표**.
- `raw/summary.md`: 사람이 읽는 표.
- `verification.json`: 로컬에서 모든 좌표를 다시 계산한 결과. `verified: true`가 아니면 원격 숫자를 쓰지 않는다.

## 해석 질문

1. random에서 C1의 판정은? 최대 비율은 n에 따라 커지는가?
2. extreme에서 n이 커질 때 `max W(DT)/W(MWT)`는 어떻게 변하는가? 증가 추세를 식으로 추측해 본다.
3. C2(greedy)는 두 프리셋 모두에서 반례가 없었다. 이것으로 C2를 “증명됨”이라 쓸 수 있는가?

진행자 리허설(2026-12-04) 결과는 [진행자 기록](../../docs/instructor/runbook.md)의 “고급과정 계산기하” 절에 있다.
