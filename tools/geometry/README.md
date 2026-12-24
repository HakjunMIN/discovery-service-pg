# Discovery 도구 `geometry-search-cpu`

고급과정 계산기하 실습의 반례 탐색을 Discovery Supercomputer(`cpuv5`, 1 CPU·2 GiB·GPU 0, v1.0.1)에서 실행하는 도구다.
계산은 단일 프로세스라 1 CPU면 충분하고, 노드 1대에서 동시 3건이 돈다.
`GeometryRunnerAgent`만 이 도구를 쓴다. 참가자는 직접 호출하지 않고 Edge Workbench의 같은 팀 Session에서
[반례 탐색 요청](../../labs/advanced-geometry/02-counterexample.md)을 보낸다.

| 파일 | 역할 |
|---|---|
| [run_geometry.py](run_geometry.py) | 이미지 안 `/opt/geometry/` 진입점. 명세 검증 → 탐색 → 정수 좌표 재검증 → 결과 저장 |
| [Dockerfile](Dockerfile) | 검증된 기본 이미지 + `/opt/geometry`. 빌드 중 custom 명세로 자체 시험 |
| [build.sh](build.sh) | `run_geometry.py`, `src/postech_lab/geometry.py`, `scenarios/geometry-mwt/presets`를 모아 빌드 |
| [tool-definition.json](tool-definition.json) | `Microsoft.Discovery/tools` PUT 본문 |

## 에이전트가 실행하는 한 줄

```python
import subprocess, sys

sys.exit(
    subprocess.call(["python3", "/opt/geometry/run_geometry.py", PRESET, "/app/outputs"] + EXTRA)
)
```

- `PRESET`: `random`, `extreme`, `custom`. 프리셋이면 `EXTRA = []`, custom이면 `EXTRA = [명세 JSON 문자열]`.
- 명세 형식은 [greedy-and-protocol.txt](../../scenarios/geometry-mwt/knowledge/inputs/greedy-and-protocol.txt)와
  `discovery_lab.geometry.validate_spec`가 기준이다. 도구에서는 `time_budget_seconds` ≤ 200, n ≤ 80.
- 종료 코드: 0 성공, 2 명세 오류, 1 자체 재검증 실패.
- 출력(`/app/outputs`): `search.json`, `results.json`, `summary.md`, `worst_case.json`, `ratio_vs_n.png`, `manifest.json`.

에이전트가 기하 코드를 직접 쓰지 않게 한 이유는 waterdemo와 같다. 입력 조건을 고정하고, 결과를 로컬 기준선과
비트 단위로 비교할 수 있게 하기 위해서다.

## 진행자: 빌드·등록

대상 레지스트리 이름 `ACR_NAME`과 검증한 베이스 이미지 `APPROVED_BASE_IMAGE`를 환경 변수로 지정함.
후자는 `registry/repository@sha256:...` 형식이어야 함. 게시 승인 후 반환된 이미지 digest를
`tool-definition.json` 사본의 `REQUIRES_VERIFIED_IMAGE_DIGEST`에 전체 URI로 넣고 대상 리전을 확인함.

```bash
tools/geometry/build.sh geometry-20261204
az acr login -n "$ACR_NAME"
docker push "$ACR_NAME.azurecr.io/discovery-lab:geometry-20261204"
uv run --no-sync pytest -q tests/test_geometry_tool.py
```

도구 등록, 지식베이스, 에이전트 생성은 [진행자 기록](../../docs/instructor/runbook.md)의 "고급과정 계산기하(Discovery)" 절을 따른다.

## 로컬 기준선(2026-12-04, 같은 이미지 `docker run`)

| 프리셋 | 결과 |
|---|---|
| random (`spec_sha256` ebb78d77…) | C0 반증, C1·C2 반례 없음, 최대 W(DT)/W(MWT) 1.9240616877186634 (n=20), wall 19.5초 |
| extreme (`spec_sha256` 64b9a286…) | C0·C1 반증, C2 반례 없음, 최대 3.1134014853027026 (n=80), wall 8.5초 |
| custom 3-2 (`spec_sha256` a93f6849…) | C0·C1 반증, C2 반례 없음, n=40에서 2.002518966778199, 최대 2.0290508679015242 (n=41). Discovery 1 CPU wall 1.5초 |

Discovery 실행 결과는 이 값과 같아야 한다. 다르면 이미지 태그나 명세가 바뀐 것이다.
