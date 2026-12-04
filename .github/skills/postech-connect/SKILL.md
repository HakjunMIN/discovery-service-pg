---
name: postech-connect
description: Use when a POSTECH participant needs first-time GitHub Copilot and Azure Discovery connection, personal sign-in, or diagnosis of MCP authentication, 403, or 500 errors.
---

# POSTECH 연결 참조

실제 서비스 응답으로 연결을 확인한다. 먼저 [설치](../../../README.md#연결-준비)와
[연결 실습](../../../labs/00-connect/README.md)을 읽는다. 명령은 저장소 루트에서 실행한다.
`project = "waterdemo"`이면 아래 팀별 기본 점검 대신 [기존 에이전트 3단계](../../../labs/waterdemo/README.md)를 따른다.
`doctor --agent LammpsWaterAgent`의 성공을 실제 에이전트 답변으로 바꾸어 말하지 않는다.

| 작업 | 참조 |
|---|---|
| 개인 GitHub·Entra 로그인 | 연결 실습의 계정·실행 위치 표 |
| 로컬 MCP 설정 | `uv run --no-sync python -m postech_lab setup --config .local/workshop.toml` |
| 읽기 전용 증거 | 아래 doctor, MCP `GetProject`·`GetComputeUsage` |
| 인증·403·500 복구 | 연결 실습의 오류별 대응 표 |

```bash
uv run --no-sync python -m postech_lab doctor --config .local/workshop.toml --json
```

채팅 답변만으로 연결 성공을 판단하는 것이 흔한 오류다. 실제 도구 호출과 응답을 확인한다.
`doctor` 성공은 Bookshelf·계산·에이전트 배포 완료가 아니다.
