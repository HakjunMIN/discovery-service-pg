# 공통 초기 상태

실제 Discovery VM에서 `tools/md/driver.py prepare`로 한 번 생성한
`initial.restart`와 `initial-state.json`을 사용합니다. 참가자별로 다시 생성하지 않습니다.

- 교육용 LJ 계: FCC 4×4×4 셀, 256개 입자, 주기 경계, 밀도 0.8442.
- 질량·epsilon·sigma = 1, `lj/smooth/linear` cutoff = 3.0.
- seed = 20261210, 목표 온도 1.0, 초기화 timestep 0.0025, NVT 2000 steps.
- NVT fix를 제거한 뒤 restart를 저장합니다.
- 생산 구간은 같은 restart에서 시작하고 시간을 0으로 맞춘 NVE입니다.
- 기본 비교는 dt 0.0025/0.005, 물리 시간 2.0으로 800/400 steps입니다.
- 전체 에너지를 출력하며 LAMMPS 기본 입자당 정규화에 의존하지 않습니다.

현재 값은 리허설 후보입니다. 초기화 로그의 온도·에너지 안정성과 실제 실행 결과를
검토하기 전에는 평형 도달이나 실습 준비 완료를 주장하지 않습니다.
로컬 테스트용 합성 restart는 LAMMPS 입력이나 참조 결과로 사용하지 않습니다.

실제 이미지 digest, LAMMPS 버전, seed, restart SHA-256을 보관합니다.
`EXTRA-PAIR` 기능이 없는 이미지에서는 다른 포텐셜로 자동 교체하지 않고 중단합니다.

근거:
- https://docs.lammps.org/pair_lj_smooth_linear.html
- https://docs.lammps.org/reset_timestep.html
- https://docs.lammps.org/thermo_modify.html
