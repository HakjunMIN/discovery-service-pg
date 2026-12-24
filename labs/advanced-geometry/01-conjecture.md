# 1. 문헌과 추측 (40분)

**목표:** 외부 논문을 찾아 근거를 확인하고, 무엇을 찾으면 추측이 틀린 것인지 숫자로 적는다.
이 단계의 Discovery 요청(Scout, Librarian)은 계산을 제출하지 않는다. 같은 세션에서 앞 응답이 끝난 뒤 다음 요청을 보낸다.

## 1-1. 문제 읽고 Scout에게 외부 문헌 검색 맡기기 (Discovery)

먼저 [문제 카드](../../scenarios/geometry-mwt/problem.md)를 읽고 W(T)가 **경계 + 대각선** 길이 합이라는 점, 추측 C0~C2를 확인한다.
Workbench 탐색기에서 `geo-lab/scenarios/geometry-mwt/problem.md`를 열어도 된다.

가운데 **Session**에서 에이전트를 `GeometryScoutAgent`로 고르고 아래 [요청]을 한 번 보낸다. Scout는 Foundry 웹 검색만 쓴다.

> 볼록다각형(convex polygon)에서 Delaunay 삼각분할과 greedy 삼각분할의 총 변 길이가 최소 가중 삼각분할(MWT)보다 얼마나 클 수 있는지 다룬 논문을 웹 검색으로 찾아 줘. 최대 6건만 표로 정리하고, 일반 점집합 결과와 볼록 위치 결과를 구분해 줘. 검색 결과에서 직접 확인한 DOI·URL만 쓰고, 찾지 못한 값은 찾지 못함으로 적어 줘.

리허설에서 약 1분 30초 걸렸다. 끝나면 **Agent Logs (Foundry)**에서 이 요청의 행을 확인한다.

- 웹 검색 호출(`ws_…`) 행이 있는가 → 없으면 검색 없이 쓴 답이다. 카드로 쓰지 않는다.
- 최종 메시지 행을 눌러 상세의 응답 ID(`resp_…`)를 기록한다. 답변 아래 **Sources** 개수도 적는다.

## 1-2. Scout 응답을 카드로 정리하고 Bookshelf와 대조 (Copilot Chat)

Scout 답변 본문을 복사한다(답변을 드래그해 복사하거나 Agent Logs 상세의 Results). 오른쪽 **Copilot Chat**에서 새 대화를 열고 아래처럼 보낸다.

> /geometry-paper-card 아래는 Workbench Session에서 받은 GeometryScoutAgent 원응답이고 응답 ID는 resp_(내 ID)이다. `geo-lab/scenarios/geometry-mwt/literature/inputs/*.txt`와 `sources.json`을 읽어 대조표를 만들고, Scout만 찾은 문헌의 카드 초안을 보여 줘. 파일은 아직 쓰지 마.
> (원응답 붙여넣기)

Copilot이 파일 읽기 승인을 물으면 경로를 확인하고 Allow once. 대조표를 받으면 사람이 다음을 확인한다.

| 확인 | 방법 |
|---|---|
| `불일치` 행의 저자·DOI는 어느 쪽이 맞는가 | 표의 DOI 링크(`https://doi.org/...`)를 새 탭에서 열어 직접 확인한다. Copilot·Scout 어느 쪽의 말도 정답으로 쓰지 않는다 |
| Scout가 `찾지 못함`으로 둔 DOI가 Bookshelf에는 있는가 | 있으면 "검색 누락"으로 적는다. 검색 결과에 없던 DOI를 Scout 행에 채워 넣지 않는다 |
| `Scout만` 문헌은 볼록 위치 결과인가, 일반 점집합 결과인가 | 확인 수준이 초록·메타데이터면 정리·상수를 카드에 쓰지 않는다 |
| 같은 논문의 점집합 범위를 자료마다 다르게 서술하는가 | 예: Kirkpatrick(1980)은 일반 점집합 결과다. 교재 `geo-delaunay-v1`과 카드 `lit-kirkpatrick1980`·`lit-lingas1986`의 서술을 나란히 놓고 비교한다 |

확인이 끝나면 카드 저장을 승인한다(`geo-lab/notes/cards/`, Allow once). 카드는 팀 기록이다. Bookshelf에 올리고 색인하는 것은 진행자 작업이다.

## 1-3. Librarian에게 추측 표 받기 (Discovery)

Scout 응답이 끝난 뒤, 같은 세션에서 에이전트를 `GeometryLibrarianAgent`로 바꾸고 아래 [질문]을 한 번 보낸다.

> 볼록다각형에 대한 세 추측 C0 "DT = MWT", C1 "W(DT) ≤ 2·W(MWT)", C2 "W(GT) ≤ 2·W(MWT)"를 추측 표로 정리해 줘. W(T)는 경계를 포함한다. 각 행에 근거 자료 ID 또는 DOI, 구분(문헌·측정·가설), 탐색으로 반증 가능한지, 반증하려면 GeometryRunnerAgent에 어떤 preset(random 또는 extreme)이나 custom 명세를 보내야 하는지 적어 줘.

리허설에서 약 2분 걸렸다. Agent Logs에서 `geometry-notes` 검색 행과 응답 ID를 기록한다.
**통과:** 답변에 `geo-mwt-basics-v1`, `geo-delaunay-v1`, `geo-greedy-protocol-v1` 같은 자료 ID가 있고, 각 문헌 주장을 원문 자료와 대조할 수 있다.

| 확인 | 이유 |
|---|---|
| 모든 문헌 주장에 자료 ID나 DOI가 있는가 | 없으면 "근거 없음"으로 표시한다 |
| 구체적인 최대 비율 수치를 말했는가 | Bookshelf에는 측정값이 없다. 수치가 있으면 출처를 되묻고, 없으면 지운다 |
| Kirkpatrick(1980)을 C1의 증명이나 반증으로 썼는가 | 그 결과는 **일반 점집합**에 관한 것이다. 볼록다각형에 그대로 쓰면 범위 오류다 |
| C2에 Levcopoulos–Lingas를 인용했는가 | 상수배 근사는 문헌 결과지만 상수 2는 실습용 가설이다. 1-2의 카드와 대조한다 |
| 제안한 custom 명세의 필드 이름 | `format_version`, `seed`, `time_budget_seconds`, `claims`, `families`(name·sizes·trials와 family별 매개변수)만 허용된다 |

DOI 대조표: [references.json](../../scenarios/geometry-mwt/references.json).

## 1-4. 손으로 C0 반증 (Copilot Chat · 터미널)

연 모양 사각형 `(0,0) (10,-1) (20,0) (10,30)`에서 대각선 (0,0)–(20,0)은 길이 20, (10,-1)–(10,30)은 길이 31이다.
incircle 판정상 Delaunay는 **긴** 대각선을 고른다. Copilot Chat에 아래처럼 요청한다.

> `geo-lab/notes/c0_kite.py`를 만들어 줘. 네 점 (0,0), (10,-1), (20,0), (10,30)에 대해 두 대각선 길이를 직접 계산하고, `discovery_lab.geometry.evaluate`의 결과와 비교해서 DT와 MWT가 고른 대각선이 다르다는 것을 출력해. 실행은 `cd /workspace/geo-lab && uv run --no-sync python notes/c0_kite.py`로 해서 결과를 보여 줘.

파일 쓰기와 터미널 실행을 각각 내용을 보고 Allow once로 승인한다. 기대값: `dt_is_mwt: False`, `dt_weight` 114.345…, `mwt_weight` 103.345…, `dt_ratio` 1.1064…(=1 + 11/103.345).

(선택) `/sympy`로 incircle 행렬식을 정확한 유리수로 계산해 네 번째 점이 원 안에 있는지 확인한다. 부동소수 계산과 부호가 같은지 본다.

## 1-5. 산출물

추측 표를 `geo-lab/notes/geometry.md`에 적는다. Librarian 답변을 복사하지 말고 1-2·1-3의 검토를 반영한다.

| ID | 추측 | 근거(자료 ID/DOI) | 구분 | 반증 조건 | 보낼 실험 |
|---|---|---|---|---|---|
| C0 | DT = MWT | geo-delaunay-v1 | 가설 | `dt_is_mwt=false`인 비퇴화 인스턴스 1개 | 손 반례로 이미 반증 |
| C1 | W(DT) ≤ 2·W(MWT) | ? | 가설 | `dt_ratio > 2`인 비퇴화 볼록다각형 1개 | extreme |
| C2 | W(GT) ≤ 2·W(MWT) | ? | ? | `greedy_ratio > 2` | extreme에서 함께 판정 |

함께 남길 것: Scout·Librarian 응답 ID, 1-2 대조표(일치·불일치·Scout만·Bookshelf만 개수), 사람이 DOI로 직접 확인한 항목.

다음: [2. 반례 탐색과 가설](02-counterexample.md)
