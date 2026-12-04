---
name: postech-review-results
description: Use when a POSTECH participant compares MD energy drift or runtime, prepares an evidence table, or sees missing raw logs or disagreement between numeric validation and an agent claim.
---

# POSTECH 결과 검토 참조

원시 자료에서 계산한 판정과 모델 해석을 구분한다.
[결과 수집·재분석](../../../labs/03-compute/README.md)을 읽는다.
명령은 저장소 루트 기준이다.

| 입력 | 경로 |
|---|---|
| 직접 계산 receipt | `fetch --run-dir`, 이후 로컬 `analyze --run-dir` |
| Engine Task의 실제 asset | [Engine 실습](../../../labs/04-engine/README.md)의 `engine fetch` |
| 표·그림 비교 | 공식 [evidence-comparison-dashboard](../evidence-comparison-dashboard/SKILL.md) |
| 검증 후 선택형 글 작성 | 공식 [build-research-paper](../build-research-paper/SKILL.md) |

```bash
uv run --no-sync python -m postech_lab analyze --config .local/workshop.toml --run-dir ".local/실행 01" --output ".local/재분석 01" --json
```

수치 판정, 원시 근거 경로, 정규화 에너지 최대 오차·기울기, 계산시간과 한계를 제시한다.
플랫폼 Succeeded나 모델의 supported를 과학적 성공으로 바꾸어 쓰는 것이 흔한 오류다.
원시 로그가 없으면 근거 부족으로 남긴다. 단일 초기 상태를 독립 반복 실험으로 취급하지 않는다.
