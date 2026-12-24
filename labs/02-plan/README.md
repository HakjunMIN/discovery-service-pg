# 02. 동일한 조건으로 timestep 비교 계획하기

**목표:** 질문을 재현 가능한 입력으로 바꾼다. 약 25분. 이 단계에는 Azure 호출이 없다.

## 연구 질문

“동일한 초기 상태와 물리 시간에서 timestep을 바꾸면 에너지 보존 오차와 실행시간이 어떻게 달라지는가?”

| 항목 | 공통 조건 |
|---|---|
| 계 | 교육용 256원자 Lennard-Jones, 주기 경계 |
| 단위 | LJ 환산 단위, epsilon = sigma = mass = 1 |
| 상호작용 | `lj/smooth/linear`, cutoff 3.0 |
| 초기 상태 | 진행자가 실제 VM에서 NVT 평형화 후 만든 공통 restart |
| 생산 계산 | NVE, thermostat 없음, 물리 시간 2 |
| 기본 비교 | dt 0.0025 → 800 step, dt 0.005 → 400 step |

같은 step 수가 아니라 **같은 물리 시간**을 비교한다. 초기화 seed만 같다고 동일 restart가
되는 것은 아니다. 실제 restart SHA-256, LAMMPS 버전, image digest도 보존한다.
이 계는 교육용 모델이며 특정 실제 소재의 물성을 예측하는 실습이 아니다.

진행자로부터 `.local/initial-state.json`과 그 JSON이 가리키는 실제 restart 파일을 받는다.
restart는 JSON과 같은 디렉터리 또는 그 하위에 있어야 한다. 빈 파일이나 가짜 hash를 만들지 않는다.
아직 파일을 받지 못했다면 온라인 계산 준비가 끝나지 않은 것이다.

```bash
uv run --no-sync python -m discovery_lab plan --config .local/workshop.toml --spec scenarios/materials-md/presets/comparison.json --initial-state .local/initial-state.json --output ".local/계획 입력" --json
```

이 명령은 restart hash를 확인하고 worker 코드·조건별 입력·manifest를 만든다.
기존 입력 묶음은 덮어쓰지 않는다. 재작성하려면 별도 새 출력 경로를 선택한다.

Copilot 요청 예:

> 생성한 계획에서 project, tool, nodepool, 두 timestep, duration, step 수와 초기 상태 hash를 확인해줘.
> 2 CPU·4 GiB·GPU 없음·worker 300초 제한을 포함해 예상 실행을 설명해줘.
> 아직 실행하지 말고 내가 바꾼 변수와 통제한 변수를 구분해줘.

`baseline.json`은 단일 조건 점검용이고, `comparison.json`이 기본 비교다.
optional dt 0.01은 기본 실행에 포함되지 않는다. 진행자 승인 후 복사한 계획의
`timesteps` 배열에 추가해야 하며 duration은 유지한다.
이 preset은 2026-12-04 강사 계정으로 실제 Discovery VM의 공통 restart와 두 조건 계산을 검증했다.
다만 단일 초기 상태의 리허설이므로 **candidate** 상태를 유지하며,
학생 권한·다른 환경·일반적인 성능 우위까지 검증된 것은 아니다.

**제출:** 가설 한 문장, 통제 변수, 두 조건의 step 수, 초기 상태 hash, 계획 출력.
다음: [03. 실제 계산과 근거 검토](../03-compute/README.md).
