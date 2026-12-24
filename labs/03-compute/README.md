# 03. Discovery 계산과 독립 수치 검토

**목표:** 실제 VM 작업을 제출하고 원시 로그에서 결론을 검증한다. 약 65분.
진행자의 계산·권한·비용 승인을 받은 환경에서만 실행한다.

## 제출·조회·취소

먼저 미리보기로 프로젝트·도구·물리 조건을 확인한다.

```bash
uv run --no-sync python -m discovery_lab run --config .local/workshop.toml --spec scenarios/materials-md/presets/comparison.json --initial-state .local/initial-state.json --output ".local/실행 01"
```

승인 후 같은 명령에 `--execute`를 추가한다. **한 번만 제출한다.**

```bash
uv run --no-sync python -m discovery_lab run --config .local/workshop.toml --spec scenarios/materials-md/presets/comparison.json --initial-state .local/initial-state.json --output ".local/실행 01" --execute --json
uv run --no-sync python -m discovery_lab status --config .local/workshop.toml --run-dir ".local/실행 01" --json
```

접수 응답의 `operation_id`와 로컬 `receipt.json`을 보관한다.
작업 ID는 서비스가 반환한 형식을 그대로 사용한다. 하이픈 없는 ID에 하이픈을 추가하면
실제로 성공한 작업도 상태 조회에서 404가 발생할 수 있다. 새 계산으로 우회하지 않는다.
NotStarted/Running은 완료가 아니다. 상태 조회는 새 계산을 제출하지 않는다.
Failed/Canceled도 연구 결과로 보존하며 “성공”으로 바꾸지 않는다.

중단할 때는 기존 작업에 취소를 요청한다.

```bash
uv run --no-sync python -m discovery_lab cancel --config .local/workshop.toml --run-dir ".local/실행 01" --execute --json
```

`Canceled`만 취소 완료다. 이미 Succeeded이면 완료된 계산이지 취소된 계산이 아니다.
취소 미확인 오류는 진행자에게 알린다. 터미널을 닫는 것은 서버 작업 취소가 아니다.

## 원시 결과와 보고서

작업이 종료된 후 결과를 수집한다.

```bash
uv run --no-sync python -m discovery_lab fetch --config .local/workshop.toml --run-dir ".local/실행 01" --json
```

`raw/`에 실제 원시 결과, `report/`에 `metrics.csv`, `validation.json`, `report.md`가 생성된다.
유효한 시계열이 있으면 `energy.png`, `temperature.png`도 생성된다.
실패한 원시 자료는 보존되며 그래프가 없을 수 있다. 이미 내려받은 결과를 덮어쓰는 fetch는 거부된다.

저장된 요청·receipt·상태를 대조하고 로컬에서 다시 분석하려면:

```bash
uv run --no-sync python -m discovery_lab analyze --config .local/workshop.toml --run-dir ".local/실행 01" --output ".local/재분석 01" --json
```

| 근거 | 확인할 내용 |
|---|---|
| 실행 상태 | Discovery 플랫폼이 작업을 어떻게 종료했는지 |
| 원시 로그·입력 | 공통 restart hash, 총에너지 기준, 단위, 원자 수, 물리 시간, 조건별 step |
| 수치 판정 | `(E(t)-E(0))/(N*epsilon)`의 최대 절댓값과 물리시간 기준 기울기 |
| 실행시간 | `metrics.csv`의 `wall_seconds`는 조건별 LAMMPS 프로세스 시간(기동 포함). 순수 적분 루프 시간은 원시 로그의 `Loop time`이며 노드 대기·전송 시간과도 구분 |
| 연구 결론 | `supported`, `not_supported`, `insufficient_evidence` 중 실제 판정 |

작업 Succeeded와 과학적 가설의 지지는 별개다. 누락 로그·다른 restart·NaN·미완료 계산은
긍정적인 Copilot 설명으로 보완할 수 없다. 짧은 단일 실행의 시간 차이를 일반적인 성능 우열로
확대하지 않는다. NVE에서도 순간 운동/퍼텐셜 에너지와 온도는 변할 수 있다.

Copilot 요청 예:

> validation.json과 원시 로그를 먼저 읽어줘. 판정을 바꾸지 말고 조건별 오차·시간을 비교해줘.
> 공식 evidence-comparison-dashboard 스킬로 근거 표를 구성해줘.
> 원시 자료가 없는 주장은 insufficient evidence로 구분하고 한계를 한국어로 정리해줘.

## 복구

제출 응답 유실·타임아웃 뒤 새 폴더로 같은 작업을 반복하지 않는다.
`request.json`, `receipt.json` 존재 여부와 오류의 request/operation ID를 진행자에게 전달한다.
진행자가 실제 서버 작업과 대조하기 전에는 재제출하지 않는다.
부분 다운로드 오류는 해당 폴더를 보존하고 진행자와 복구한다. 기존 결과를 삭제해 성공처럼 만들지 않는다.

**제출:** 원시 결과, 두 그래프(생성된 경우), 지표 표, 수치 판정, 한계 3개.
선택형 paper-building 스킬은 이 근거가 준비된 후에만 사용한다.
다음: [04. 전문 에이전트 협업](../04-engine/README.md).
