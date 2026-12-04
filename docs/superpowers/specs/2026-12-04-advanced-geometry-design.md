# 고급과정: 계산기하 연구 시나리오 설계

## 의도

POSTECH Envision Workshop의 Use case ②(계산기하 연구)를 기존 00~04 MD 실습과 별개인 **고급과정**으로 만든다.
슬라이드의 4단계(추측 정리 → 반례 탐색 → 구현·벤치마크 → 증명 검토)를 대학원생이 한 주제로 끝까지 경험하게 한다.
대상은 Azure·Copilot·Discovery 초심자이므로, 기존 실습과 같은 `.local/workshop.toml`, 미리보기 후 `--execute`,
journal·receipt·재제출 금지 규칙을 그대로 쓴다.

## 연구 질문

볼록 n각형 P의 삼각분할 T의 가중치 W(T)는 경계와 대각선을 포함한 모든 변 길이의 합이다.
MWT는 최소 가중 삼각분할, DT는 Delaunay 삼각분할, GT는 greedy(짧은 대각선 우선) 삼각분할이다.

> ρ_DT(n) = sup W(DT)/W(MWT)는 n과 무관한 상수로 묶이는가?

- 원 근처 무작위 볼록다각형은 최대 비율이 약 1.1~1.2, 정사각형 안 균일 무작위는 n≤20에서 최대 약 1.92였다. 그래서 “상수 2 이하”(C1)가 그럴듯해 보인다.
- 거의 공원(cocircular)인 정다각형에서 꼭짓점 하나를 반지름의 1e-4만큼 안쪽으로 밀면 DT가 그 꼭짓점의 부채꼴(fan)이 된다.
  로컬 스파이크에서 비율은 n=8 1.063, 16 1.287, 24 1.532, 32 1.772, 48 2.241, 64 2.688로 증가했다. n=80은 3.11. C1은 거짓이다.
- GT는 같은 인스턴스에서 약 1.01~1.03이었다. Levcopoulos–Lingas(1987)의 “볼록다각형에서 greedy는 상수배 근사” 정리와 모순되지 않지만,
  반례를 찾지 못한 것은 증명이 아니다(C2).
- n=4에서도 DT≠MWT인 사각형이 흔하다. “DT = MWT”(C0)는 즉시 반박되는 워밍업 가설이다.

## 목표 / 비목표 / 반목표

- 목표: 정확한 정수 술어(orientation, incircle)로 계산하는 탐색기, Discovery CPU 노드풀 실행, 로컬 독립 재검증, 증명 스케치의 빈틈 지적.
- 비목표: 새 정리 증명, 일반 점집합 MWT(NP-hard), 대규모 클러스터 확장, 새 컨테이너 이미지·새 Discovery 도구 등록.
- 반목표: 무작위 탐색에서 반례가 없다는 이유로 추측을 “증명됨”으로 쓰는 것, 퇴화(공원 4점) 인스턴스를 반례로 세는 것,
  부동소수 라이브러리 결과를 정확 판정으로 취급하는 것.

## 접근

| 접근 | 장점 | 단점 | 결정 |
|---|---|---|---|
| A. 기존 CPU 도구 + stdlib 전용 정확 술어 스크립트 | 새 이미지·도구 등록·권한 변경 없음, 비용 최소, 원격(Python 3.14)/로컬(3.11+) 동일 코드 | 원격에서 Shapely/CGAL 미사용 | **선택** |
| B. Shapely/CGAL 포함 새 이미지와 새 Discovery 도구 | 슬라이드 도구명을 원격에서 그대로 사용 | ACR 빌드·도구 등록·승인 필요, 실패 지점 증가 | 제외 |
| C. 로컬만 실행 | 가장 단순 | Discovery “@Runner” 경험 없음 | 제외 |

Shapely는 3단계(구현·벤치마크)에서 학생 PC의 선택 extra(`geometry`)로만 쓴다. CGAL은 선택 과제로 안내한다.

## 결정된 구현

- `src/postech_lab/geometry.py`: 표준 라이브러리만 사용. 정수 좌표, 정확 술어, O(n³) MWT DP, 볼록 위치 Delaunay(동률이면 퇴화로 거부),
  greedy, 생성기(`uniform`, `near_circle`, `pushed`, `climb`), 탐색, 독립 재검증, 단독 실행 `main`.
- 원격 실행: 입력 묶음은 `geometry.py`와 `search.json` 두 파일. command는
  `python3 -I /inputs/geometry.py --input /inputs --output /outputs`로 고정(`-I`: 원격 이미지의 사용자 site-packages·환경변수 영향 차단)하고 기존 MD command와 함께 허용 목록으로 검사한다.
  자원은 기존과 같은 2 CPU·4 GiB·GPU 0·이미지 digest 고정. worker 시간 예산 ≤ 240초.
- CLI: `geometry plan|run|fetch|verify|bench`. 상태 조회·취소는 기존 `status`·`cancel` 재사용.
- 문서: `labs/advanced-geometry/` (README + 4단계; 기존 문서 smoke가 링크·명령을 검사하도록 `labs/` 아래에 둠), `scenarios/geometry-mwt/` (문제 카드, 추측, 결함 있는 증명 스케치, 참고문헌, 프리셋).
- Bookshelf: 선택 사항. 이번 범위에서는 새 KB를 만들지 않는다(비용·인덱싱 위험). 1단계는 검증된 참고문헌 목록과 Copilot 웹 확인으로 진행한다.

## 구현 중 결정(자율 진행)

- 추측 임계값을 1.5 → **2.0**으로 올렸다. 1500회 무작위 탐색에서 uniform n=16~20이 1.92까지 나와 1.5는 무작위로도 반박된다.
  2.0이면 무작위 탐색은 반례를 못 찾고(최대 1.92) 극단 구성은 n=48부터 반박(2.24, n=80에서 3.11)해 “탐색 전략이 결론을 바꾼다”를 보여준다.
- Shapely는 `pyproject.toml`의 선택 extra `geometry`로만 선언하고 lock 파일은 바꾸지 않았다. 학생은 `uv run --no-sync --with` 일회성 실행을 쓴다.
- `check_convex`는 모든 꼭짓점의 좌회전만으로는 별 모양을 막지 못해 총 회전각 2π 검사를 추가했다.

## 빌더에게 남긴 것

생성기 세부 파라미터, 결과 JSON 필드명, 문서 문장. 단, 결과에는 재검증 가능한 정수 좌표와 생성 seed를 반드시 남긴다.
