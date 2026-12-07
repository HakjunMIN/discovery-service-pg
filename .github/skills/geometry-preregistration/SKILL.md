---
name: geometry-preregistration
description: >-
  Use this skill whenever a POSTECH advanced-geometry team freezes hypotheses before running the controlled
  Delaunay/MWT experiment (research/controlled.json), turns a GeometryPlannerAgent answer into a preregistration card,
  or later checks results against that frozen card. 요청 예시: 가설 사전등록, 대조 실험 동결, 사전등록 판정.
  Do not search literature, call Discovery agents, or submit compute.
---

# 계산기하 대조 실험 사전등록

Discovery Workbench 오른쪽 **GitHub Copilot Chat**에서 사용한다([2단계 2-3](../../../labs/advanced-geometry/02-counterexample.md#2-3-가설-동결-copilot-chat--geometry-preregistration)).
입력은 같은 Session의 `GeometryPlannerAgent` 원응답과 응답 ID, 1단계 추측 표와 카드 대조표, 2-1 extreme 결과(이미 본 탐색 결과),
고정 명세 `geo-lab/scenarios/geometry-mwt/research/controlled.json`이다. Planner 원응답이 없으면 `작성 보류: Planner 원응답 없음`을 반환한다.
controlled 실행 결과가 이미 대화나 파일에 있으면 `동결 불가: 결과를 이미 봄`으로 표시하고, 이후 해석은 탐색적 관찰로만 다룬다.

1. **근거 분리.** Planner가 인용한 자료 ID(`geo-*`, `lit-*`)마다 확인 수준과 점집합 범위를 적는다. 메타데이터 수준 문헌에서 상수·정리를 끌어온 문장은 `근거 부족`이다.
   문헌 주장, extreme에서 본 관측, 학생의 기제 추측을 서로 다른 행으로 나눈다.
2. **명세 고정.** 터미널에서 사람이 승인한 아래 명령 하나만 실행해 `spec ok`와 digest 앞 8자리를 받는다. 명세를 고치지 않는다.
   ```bash
   cd geo-lab && uv run --no-sync python -c "import json; from postech_lab.geometry import validate_spec, spec_digest; s=json.load(open('scenarios/geometry-mwt/research/controlled.json')); validate_spec(s); print('spec ok', spec_digest(s)[:8])"
   ```
   family 사이에 `seed`·`sizes`·`trials`·`claims`가 같은지, 무엇이 처리군이고 무엇이 대조군인지 적는다.
3. **판정 규칙을 결과보다 먼저 쓴다.** 가설마다 관측량(family·n별 최대 `dt_ratio`·`greedy_ratio`, witness의 `dt_is_fan`), 비교 규칙(임계값 `2 + 1e-9`, 증가 여부의 정의), 기각 조건,
   기각하지 못하는 조건을 적는다. 결과를 예측해 빈칸을 채우지 않는다.
4. **결측 규칙.** `completed=false`, 셀 누락, `evaluated != trials`, 퇴화, Runner 보고와 로컬 재생(3-3) 불일치는 `판정 보류`다. 재제출하지 않는다.

```text
작성 시각(UTC) / 작성자 / Planner 응답 ID / spec_sha256 앞 8자리:
문헌 근거(자료 ID | 확인 수준 | 범위 | 이 가설에 쓰는 내용):
H1 (문헌·관측에서 온 가설) / 관측량 / 기각 조건 / 기각 못 하는 조건:
H2 (기제 가설) / 대립 설명 / 이를 가르는 대조 family / 기각 조건:
H3 / …:
결측·중단 규칙:
```

카드는 `notes/prereg.md`에 저장하자고 제안하고, 파일 쓰기는 사람이 승인한 뒤에만 한다. 저장 뒤에는 고치지 않는다.
4단계에서 결과와 대조할 때는 카드를 그대로 두고 가설마다 `지지 / 기각 / 판정 보류`와 근거 수치(로컬 재생과 일치한 값)를 별도 표로 쓴다.
카드에 없던 설명은 `탐색적 관찰`로 따로 적는다.
