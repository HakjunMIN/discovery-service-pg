# water216 도구 이미지

`lammps-water-cpu` 도구가 쓰는 검증된 SPC/E 물 216분자 번들이다. 에이전트가 입력 파일을 즉석에서 만들면
SHAKE 평형값 누락 등으로 실패하므로, 이미지 안의 `/opt/water216/run_water216.py`만 호출하게 한다.

- 이미지: `acrdiscovery462649swc.azurecr.io/postech-materials-md:water216-20261204b`
  (`sha256:7489c09d…`, 베이스 `postech-materials-md@sha256:3ba2a53b…` = libgomp 수정본)
- 실행: `python3 /opt/water216/run_water216.py /app/outputs 2000` → `log.lammps`, `thermo.csv`,
  `temp_energy.png`, `summary.json`. 2 CPU에서 2000 스텝 약 5초. 짧은 시연이며 평형 물성 검증이 아니다.
- 재생성: `python3 gen_data.py` 후
  `docker build --platform linux/amd64 -t acrdiscovery462649swc.azurecr.io/postech-materials-md:water216-<날짜> .`
- 로컬 확인: `docker run --rm --network none -v $PWD/out:/app/outputs <이미지> python3 /opt/water216/run_water216.py /app/outputs 2000`
