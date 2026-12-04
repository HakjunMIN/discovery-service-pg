---
name: postech-md-experiment
description: Use when a POSTECH participant plans or submits the materials-md timestep comparison, needs the common restart, or encounters a pending or uncertain Discovery compute operation.
---

# POSTECH MD 실험 참조

공통 restart와 동일 물리 시간으로 조건을 비교한다.
[계획 실습](../../../labs/02-plan/README.md)과 [계산 실습](../../../labs/03-compute/README.md)을 읽는다.
명령은 저장소 루트 기준이다.

| 단계 | CLI |
|---|---|
| 과금 없는 입력 확인 | `plan` |
| 제출 미리보기 / 별도 승인 실행 | `run` / `run --execute` |
| 기존 operation 추적·중단 | `status` / `cancel --execute` |

```bash
uv run --no-sync python -m postech_lab plan --config .local/workshop.toml --spec scenarios/materials-md/presets/comparison.json --initial-state .local/initial-state.json --json
```

실행 전에 프로젝트·도구·두 timestep·duration·초기 상태 hash와 Azure 계산 과금을 보여준다.
기본은 dt 0.0025/0.005, duration 2, 2 CPU·4 GiB·GPU 없음·worker 300초다.
같은 step 수를 쓰거나 seed만으로 초기 상태가 같다고 간주하는 것이 흔한 오류다.
응답 유실 시 새 실행으로 우회하지 말고 계산 실습의 receipt/journal 복구 절차를 따른다.
