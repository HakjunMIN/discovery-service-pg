---
name: postech-engine
description: Use when a POSTECH team creates or monitors a Discovery Engine investigation, needs Literature Planner Runner Critic collaboration, retrieves a shared result asset, or cannot confirm Engine shutdown.
---

# POSTECH Engine 참조

서버 Task와 실제 공유 산출물로 협업을 확인한다.
[Engine 실습](../../../labs/04-engine/README.md)과
[진행자 서비스 계약](../../../docs/instructor/service-contracts.md)을 읽는다.
명령은 저장소 루트 기준이다.

| 동작 | CLI와 의미 |
|---|---|
| 생성 | `engine create`: Task 생성, Engine 시작 아님 |
| 별도 승인 실행 | `engine start --execute`: Azure 과금 |
| Task·asset 확인 | `engine status`, 실제 Runner asset으로 `engine fetch` |
| 종료 확인 | `engine stop --execute`, 관측 `Inactive`와 활성 계산 별도 확인 |

```bash
uv run --no-sync python -m postech_lab engine create --config .local/workshop.toml --name md-team1-01 --inputs .local/engine-inputs.json --journal .local/engine/md-team1-01
```

위 예시는 미리보기다. 실제 입력 URI·hash와 프로젝트·도구·조건·과금을 확인한 뒤 생성과 시작을
각각 승인받는다. 프롬프트의 역할극이나 “저장했다”는 문장을 서버 실행·공유로 간주하는 것이 흔한 오류다.
Critic 평가와 `engine fetch`의 수치 재검증을 구분한다.
학생의 도구 확인 경로가 미검증이면 진행자에게 알리며 Studio·자동 승인·권한 확대로 우회하지 않는다.
