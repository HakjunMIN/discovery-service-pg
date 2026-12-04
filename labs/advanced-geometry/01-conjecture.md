# 1. 추측 정리 (@LitScout / @Librarian)

**목표:** 무엇을 반증하면 추측이 틀린 것인지 숫자로 적는다.

1. [문제 카드](../../scenarios/geometry-mwt/problem.md)를 읽고 W(T)가 경계를 포함한다는 점을 확인한다.
2. Copilot Chat에 아래처럼 요청한다. 답의 모든 문헌을 [references.json](../../scenarios/geometry-mwt/references.json)의 DOI와 대조하고,
   목록에 없는 문헌은 “미검증”으로 표시한다.

   > `scenarios/geometry-mwt/references.json`의 네 문헌만 근거로, C0·C1·C2 각각에 대해 (a) 이미 알려진 결과인지,
   > (b) 반증하려면 어떤 인스턴스와 어떤 수치가 필요한지 표로 정리해줘. 문헌에 없는 내용은 추측이라고 표시해.

3. 손으로 C0를 반증한다. 연 모양 사각형 `(0,0) (10,-1) (20,0) (10,30)`에서
   - 대각선 (0,0)–(20,0) 길이 20, 대각선 (10,-1)–(10,30) 길이 31.
   - incircle 판정상 Delaunay는 긴 대각선을 고른다. 따라서 DT ≠ MWT.

   ```bash
   uv run --no-sync python -c "from postech_lab import geometry as g; print(g.evaluate([(0,0),(10,-1),(20,0),(10,30)]))"
   ```

4. 산출물: 아래 형식의 추측 표를 `notes/geometry.md`(자유 위치)에 적는다.

| ID | 추측 | 알려진 결과 | 반증 조건 |
|---|---|---|---|
| C0 | DT = MWT | n=4에서 반례 | `dt_is_mwt=false`인 비퇴화 인스턴스 1개 |
| C1 | W(DT) ≤ 2·W(MWT) | ? (Kirkpatrick은 일반 점집합) | `dt_ratio > 2`인 비퇴화 볼록다각형 1개 |
| C2 | W(GT) ≤ 2·W(MWT) | 상수배 근사(Levcopoulos–Lingas) | `greedy_ratio > 2` |

**주의:** Kirkpatrick(1980)은 *일반 점집합*에 관한 결과다. 볼록다각형 질문에 그대로 쓰면 범위 오류다.
