# 3. 구현·벤치마크 (Code 환경: 정확 술어 vs Shapely/GEOS)

**목표:** 빠른 부동소수 라이브러리와 느린 정확 구현이 언제 같고 언제 다른지 확인한다.

## 정확 구현 읽기

`src/postech_lab/geometry.py`에서 다음을 찾아 Copilot에게 설명을 요청한다.

> `orient`, `incircle`, `delaunay`, `mwt`를 설명하고, 왜 float 대신 정수 행렬식을 쓰는지,
> 네 점이 한 원 위에 있으면 `delaunay`가 무엇을 하는지 코드 줄을 인용해서 설명해줘.

## Shapely 대조

Shapely는 선택 의존성이다. 실습 환경을 바꾸지 않도록 일회성으로 추가해 실행한다.

```bash
uv run --no-sync --with "shapely>=2.1,<3" python -m postech_lab geometry bench --spec scenarios/geometry-mwt/presets/extreme.json --per-cell 3
```

출력의 `agree`/`differ`/`degenerate_skipped`와 `exact_ms`/`geos_ms`를 표로 옮긴다.
진행자 리허설에서는 비퇴화 인스턴스 27개 모두 일치했고, n=80에서 GEOS가 약 600배 빨랐다.

## 퇴화 실험

정사각형처럼 네 점이 한 원 위에 있으면 두 대각선 모두 Delaunay다.

```bash
uv run --no-sync --with "shapely>=2.1,<3" python -c "import shapely; from shapely.geometry import MultiPoint; print(shapely.delaunay_triangles(MultiPoint([(0,0),(10,0),(10,10),(0,10)])))"
uv run --no-sync python -c "from postech_lab import geometry as g; g.delaunay([(0,0),(10,0),(10,10),(0,10)])"
```

GEOS는 하나를 골라 답하고, 정확 구현은 `DegenerateInput`으로 거부한다. 어느 쪽이 연구용으로 안전한지 한 문단으로 쓴다.

**선택 과제:** CGAL(`pip install cgal` 또는 conda) `Delaunay_triangulation_2`로 같은 비교를 한다. 진행자 환경에서는 검증하지 않았다.
