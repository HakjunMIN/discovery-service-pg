# 1. 추측 정리 (@Librarian = `GeometryLibrarianAgent` + 지식베이스)

**목표:** 무엇을 찾으면 추측이 틀린 것인지 숫자로 적는다. 근거는 Discovery 지식베이스 `geometry-notes`에서 가져온다.

## 1-1. 문제 읽기

[문제 카드](../../scenarios/geometry-mwt/problem.md)를 읽고 W(T)가 **경계 + 대각선** 길이 합이라는 점을 확인한다.

## 1-2. Librarian에게 묻기 (Copilot → Discovery)

`<대화>`는 0단계에서 받은 대화 이름(GUID)이다. Copilot Agent 모드에 다음을 입력한다.

> `postechDiscovery`의 CreateResponse로 대화 `<대화>`에 에이전트 `GeometryLibrarianAgent`를 지정해 아래 [질문]을 글자 그대로 보내 줘. 보내기 전에 대상 에이전트와 내용을 보여 주고 내 승인을 받아. 보낸 뒤 GetResponse를 1분 간격으로 최대 10분 확인해서 status가 completed가 되면 에이전트 답변 원문과, 답변이 인용한 자료 ID 목록을 보여 줘. 응답이 늦어도 다시 보내지 마.
>
> [질문] 볼록다각형에 대한 세 추측 C0 "DT = MWT", C1 "W(DT) ≤ 2·W(MWT)", C2 "W(GT) ≤ 2·W(MWT)"를 추측 표로 정리해 줘. W(T)는 경계를 포함한다. 각 행에 근거 자료 ID 또는 DOI, 구분(문헌·측정·가설), 탐색으로 반증 가능한지, 반증하려면 GeometryRunnerAgent에 어떤 preset(random 또는 extreme)이나 custom 명세를 보내야 하는지 적어 줘.

리허설에서 응답은 약 2분 걸렸다. **통과:** Copilot의 도구 호출 내역에 `CreateResponse`와 `GetResponse`가 있고,
답변에 `geo-mwt-basics-v1`, `geo-delaunay-v1`, `geo-greedy-protocol-v1` 같은 자료 ID가 있다.

## 1-3. 답변 검토 (사람)

| 확인 | 이유 |
|---|---|
| 모든 문헌 주장에 자료 ID나 DOI가 있는가 | 없으면 "근거 없음"으로 표시한다 |
| 구체적인 최대 비율 수치를 말했는가 | 지식베이스에는 측정값이 없다. 수치가 있으면 출처를 되묻고, 없으면 지운다 |
| Kirkpatrick(1980)을 C1의 증명이나 반증으로 썼는가 | 그 결과는 **일반 점집합**에 관한 것이다. 볼록다각형에 그대로 쓰면 범위 오류다 |
| C2에 Levcopoulos–Lingas를 인용했는가 | 상수배 근사는 문헌 결과지만 상수 2는 실습용 가설이다. 상수는 원문에서 확인해야 한다 |
| 제안한 custom 명세의 필드 이름 | `format_version`, `seed`, `time_budget_seconds`, `claims`, `families`(name·sizes·trials)만 허용된다 |

DOI 대조표: [references.json](../../scenarios/geometry-mwt/references.json).

## 1-4. 손으로 C0 반증 (Copilot으로 코드 작성)

연 모양 사각형 `(0,0) (10,-1) (20,0) (10,30)`에서 대각선 (0,0)–(20,0)은 길이 20, (10,-1)–(10,30)은 길이 31이다.
incircle 판정상 Delaunay는 **긴** 대각선을 고른다.

> `notes/c0_kite.py`를 만들어 줘. 네 점 (0,0), (10,-1), (20,0), (10,30)에 대해 두 대각선 길이를 직접 계산하고, `postech_lab.geometry.evaluate`의 결과와 비교해서 DT와 MWT가 고른 대각선이 다르다는 것을 출력해. `uv run --no-sync python notes/c0_kite.py`로 실행해서 결과를 보여 줘.

기대값: `dt_is_mwt: False`, `dt_weight` 114.345…, `mwt_weight` 103.345…, `dt_ratio` 1.1064…(=1 + 11/103.345).

## 1-5. 산출물

추측 표를 `notes/geometry.md`에 적는다. Librarian 답변을 복사하지 말고 1-3의 검토를 반영한다.

| ID | 추측 | 근거(자료 ID/DOI) | 구분 | 반증 조건 | 보낼 실험 |
|---|---|---|---|---|---|
| C0 | DT = MWT | geo-delaunay-v1 | 가설 | `dt_is_mwt=false`인 비퇴화 인스턴스 1개 | 손 반례로 이미 반증 |
| C1 | W(DT) ≤ 2·W(MWT) | ? | 가설 | `dt_ratio > 2`인 비퇴화 볼록다각형 1개 | random과 extreme |
| C2 | W(GT) ≤ 2·W(MWT) | ? | ? | `greedy_ratio > 2` | 두 프리셋에서 함께 판정 |
