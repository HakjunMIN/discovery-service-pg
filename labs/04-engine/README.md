# 04. 전문 에이전트와 Discovery Engine

**목표:** 채팅 역할극이 아니라 서버 Task·계산·공유 산출물로 협업을 확인한다. 약 40분.

## 시작 조건

진행자는 전용 KB 인덱싱, Literature·Planner·Runner·Critic 배포, 실제 code environment 실행,
학생의 도구 확인 경로와 팀 Blob 접근을 사전에 검증해야 한다.
에이전트 준비에는 해당 팀·도구·저장소와 일치하는 **완료된 배포 manifest**가 필요하다.
**이 저장소의 오프라인 테스트 통과만으로 이 단계의 준비 완료를 판단하지 않는다.**
기본 학생 경로는 Copilot과 CLI이며 Studio 사용을 요구하지 않는다.

> 2026-12-04 리허설은 팀 배포 미완료·에이전트 부재로 시작 조건에서 중단했다.
> 서버 Task·Engine은 실행하지 못했으며, Engine 자체 실행 오류를 관측한 것은 아니다.
> [진행자 기록](../../docs/instructor/runbook.md)의 복구 조건을 충족하기 전에는 아래 생성·시작 명령을 실행하지 않는다.

팀당 한 명이 조작한다. 다른 팀원은 같은 Investigation 상태·근거를 함께 검토한다.
진행자가 실제 업로드한 입력 묶음의 `.local/engine-inputs.json`을 제공해야 한다.
내용은 `input_bundle_uri`, `bundle_sha256`, `initial_state_sha256`, `timesteps`, `duration`이다.
URI는 실제 Discovery resource directory URI이며 끝 `/`가 필요하다. 문서에서 URI나 hash를 꾸며 넣지 않는다.

## 생성과 시작은 별도

팀별 고유 이름을 사용한다. 아래 `md-team1-01`은 팀 1 예시다.

```bash
uv run --no-sync python -m discovery_lab engine create --config .local/workshop.toml --name md-team1-01 --inputs .local/engine-inputs.json --journal .local/engine/md-team1-01
```

입력·팀·이름을 확인하고 서버 Task 생성 승인을 받은 후:

```bash
uv run --no-sync python -m discovery_lab engine create --config .local/workshop.toml --name md-team1-01 --inputs .local/engine-inputs.json --journal .local/engine/md-team1-01 --execute --json
```

Literature → Planner → Runner → Critic 의존 관계를 갖는 서버 Task 네 개가 생성된다.
이 단계는 Engine을 시작하지 않는다. **Engine reasoning·검색·계산의 별도 Azure 과금**을
확인한 다음 시작한다.

```bash
uv run --no-sync python -m discovery_lab engine start --config .local/workshop.toml --name md-team1-01
uv run --no-sync python -m discovery_lab engine start --config .local/workshop.toml --name md-team1-01 --execute --json
uv run --no-sync python -m discovery_lab engine status --config .local/workshop.toml --name md-team1-01 --json
```

`Active`는 Engine이 활성이라는 뜻이며 Task 완료가 아니다.
서버 Task의 `assignedTo`, `status`, `taskResult`를 확인한다.
도구 확인 대기·오류·작업 지연은 진행자에게 알린다. 확인을 자동 승인하거나
학생에게 Studio 전환을 시켜 미검증 경로를 우회하지 않는다.

## 실제 공유 산출물 검증

Runner Task의 `taskResult.storageAssetIds`에서 실제 asset ID를 찾는다.
“결과를 저장했다”는 문장만 있고 ID가 없다면 공유 완료가 아니다.
아래 `ACTUAL-RUNNER-ASSET-ID`는 **그 실제 값으로 교체**한다.

```bash
uv run --no-sync python -m discovery_lab engine fetch --config .local/workshop.toml --name md-team1-01 --asset-id "ACTUAL-RUNNER-ASSET-ID" --inputs .local/engine-inputs.json --output ".local/Engine 결과 01" --json
```

이 명령은 팀 저장소 범위와 Runner의 실제 공유를 확인하고 파일을 내려받는다.
전체 입력 bundle hash·초기 상태·조건을 승인 입력과 대조한 뒤 원시 로그를 다시 분석한다.
`source.json`은 실제 Task·asset 식별자, `verified-report/`는 독립 수치 보고서,
`verified-result.json`은 수치 판정과 별도 `agent_assessment`다.
서버가 만든 긍정적인 보고서나 Critic 문장은 원시 로그 누락을 덮어쓰지 못한다.

다른 Blob container, 다른 팀 asset, 공유되지 않은 asset, pagination 미확인으로 거부되면
진행자에게 전달한다. 공용 Blob 권한 확대나 자격 증명 공유로 우회하지 않는다.

Copilot 요청 예:

> 실제 Task 목록과 source.json, verified-result.json을 근거로 각 에이전트가 한 일을 비교해줘.
> 숫자로 확인한 결론과 Critic의 평가를 별도 열로 정리해줘.
> 모델 평가가 supported여도 numeric_valid=false이면 최종 성공이라고 쓰지 마.

## 중지

완료·실패·수업 종료 시 Engine 중지를 요청하고 관측 상태를 확인한다.

```bash
uv run --no-sync python -m discovery_lab engine stop --config .local/workshop.toml --name md-team1-01 --execute --json
uv run --no-sync python -m discovery_lab engine status --config .local/workshop.toml --name md-team1-01 --json
```

`Inactive`여야 Engine 중지 확인이다. 오류나 `Active`는 계속 실행·과금될 수 있음을 뜻한다.
Engine 중지가 이미 실행 중인 모든 계산의 취소를 보장하지는 않는다.
진행자가 활성 계산 operation도 별도로 확인·중지해야 한다.
터미널 종료와 “한 번만 실행” 프롬프트는 비용 차단 장치가 아니다.

**제출:** 서버 Task 연결, 실제 asset ID, 독립 보고서, 모델 평가와 수치 판정의 차이,
Engine 중지 확인. 마지막 10분은 팀별 한계와 개선할 연구 질문을 공유한다.
