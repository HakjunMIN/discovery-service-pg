# 고급과정: 계산기하 연구 — Delaunay는 최소 가중 삼각분할에 얼마나 가까운가

**대상:** 00~03 실습을 마친 대학원생. 계산기하 배경지식은 필요 없다. 약 2시간.
**목표:** 슬라이드 Use case ②의 4단계(추측 정리 → 반례 탐색 → 구현·벤치마크 → 증명 검토)를
한 연구 질문으로 끝까지 수행하고, “반례 없음 ≠ 증명”을 직접 확인한다.

연구 질문과 추측은 [문제 카드](../../scenarios/geometry-mwt/problem.md)에 있다.

## 역할 대응

| 슬라이드 역할 | 이 실습에서 하는 일 | 도구 |
|---|---|---|
| @LitScout / @Librarian | 추측의 출처·선행 결과 정리 | Copilot Chat + [검증된 참고문헌](../../scenarios/geometry-mwt/references.json) |
| @Runner | 대량 무작위·극단 인스턴스 탐색 | Discovery CPU 노드풀(기존 실습 도구, 2 CPU·4 GiB·GPU 0) |
| Code 환경 | 정확 구현과 Shapely(GEOS) 대조·속도 비교 | VS Code + 로컬 Python |
| @Critic + 사람 | 증명 스케치의 빈틈 지적, 결론 범위 결정 | Copilot Chat + 학생 판단 |

## 단계

| 단계 | 산출물 | 시간 |
|---|---|---|
| [1. 추측 정리](01-conjecture.md) | 추측 표(C0~C2), 근거 문헌, 반증 조건 | 20분 |
| [2. 반례 탐색](02-counterexample.md) | Discovery 실행 2건, 독립 재검증된 반례 | 40분 |
| [3. 구현·벤치마크](03-implement-bench.md) | 정확 술어 vs GEOS 일치율·시간, 퇴화 사례 | 30분 |
| [4. 증명 검토](04-proof-review.md) | 결함 있는 증명의 반박, 수정된 주장 | 30분 |

## 규칙(기존 실습과 동일)

- 설정은 진행자가 준 `.local/workshop.toml`을 쓴다. 미리보기 후 승인받고 `--execute`를 붙인다. **한 번만 제출한다.**
- 원격 command는 `python3 -I /inputs/geometry.py --input /inputs --output /outputs`로 고정되어 있고, 다른 command는 CLI가 거부한다.
- 원격 결과는 그대로 믿지 않는다. `geometry fetch`가 모든 반례 좌표를 로컬에서 다시 계산해 `verification.json`에 기록한다.
- 퇴화(네 점 공원) 인스턴스는 Delaunay가 유일하지 않으므로 반례로 세지 않는다.

## 빠른 확인(네트워크 없음)

```bash
uv run --no-sync python -m postech_lab geometry plan --config .local/workshop.toml --spec scenarios/geometry-mwt/presets/extreme.json --output .local/geometry-plan
```

`.local/geometry-plan/`에 원격으로 올라갈 파일 두 개(`geometry.py`, `search.json`)가 만들어진다. 이 두 파일이 전부다.
