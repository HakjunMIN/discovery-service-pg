# water216 도구 이미지

`lammps-water-cpu` 도구가 쓰는 검증된 SPC/E 물 216분자 번들이다. 에이전트가 입력 파일을 즉석에서 만들면
SHAKE 평형값 누락 등으로 실패하므로, 이미지 안의 `/opt/water216/run_water216.py`만 호출하게 한다.

- 조직별 `ACR_NAME`과 libgomp를 확인한 `APPROVED_BASE_IMAGE` 전체 URI(`registry/repository@sha256:...`)를 사용함.
- 실행: `python3 /opt/water216/run_water216.py /app/outputs 2000` → `log.lammps`, `thermo.csv`,
  `temp_energy.png`, `summary.json`. 2 CPU에서 2000 스텝 약 5초. 짧은 시연이며 평형 물성 검증이 아니다.
- 재생성: 저장소 루트에서 `uv run --no-sync python tools/water216/gen_data.py` 후
  `docker build --platform linux/amd64 --build-arg APPROVED_BASE_IMAGE="$APPROVED_BASE_IMAGE" -t "$ACR_NAME.azurecr.io/discovery-lab:water216-v1" tools/water216`
- 로컬 확인: `docker run --rm --network none -v $PWD/out:/app/outputs <이미지> python3 /opt/water216/run_water216.py /app/outputs 2000`
