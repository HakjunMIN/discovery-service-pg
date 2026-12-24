# 0. 준비 (30분)

이 단계에서는 Discovery 요청을 보내지 않는다. Azure 계산 비용이 생기지 않는다.
Copilot Chat을 쓰면 본인 GitHub Copilot 사용량이 차감된다(Azure 사용료와 따로 센다). 응답 아래에 모델 이름과 차감된 credits가 표시된다.

## 0-1. Workbench 열기와 Copilot 로그인

1. Microsoft Edge에서 실습 계정으로 [Discovery Studio](https://studio.discovery.microsoft.com/)에 로그인한다.
2. **Projects**에서 `waterdemo` 행의 **More actions(⋯) → Open in workbench**를 누른다.
   다른 경로(새 탭의 vscode.dev 등)로 열면 GitHub Copilot Chat이 연동되지 않는다.
3. 처음 열 때 1~2분 걸린다. 왼쪽 **Discovery** 패널(GitHub Copilot chat, New session, Project data, New task,
   AI capabilities, Shared sessions)과 아래 **Terminal**이 보이면 된다. 터미널이 없으면 메뉴 **Terminal → New Terminal**.
4. 오른쪽 **Chat**(또는 Discovery 패널의 GitHub Copilot chat)에서 **Sign in**을 누르고, 표시된 장치 코드를
   **본인 GitHub 계정**으로 승인한다. 이것은 Discovery(Entra) 로그인과 별개다. 토큰이나 코드를 다른 사람에게 보내지 않는다.
5. Chat 입력창의 **Configure Tools**(도구 아이콘)를 연다. `discovery-agents`·`discovery-platform` 같은 Discovery MCP 도구가
   체크되어 있으면 **해제한다**. Workbench에 따라 기본으로 켜져 있을 수 있다. Discovery 요청은 가운데 Session에서만 보낸다.
   Workbench 기본 지침(`/workspace/.github/copilot-instructions.md`)은 과학 관련 요청을 Discovery MCP로 보내라고 한다.
   Copilot이 Discovery 도구를 부르려 하거나 "MCP 설정이 필요하다"고 하면 승인하지 말고, 요청 끝에 `Discovery 도구는 쓰지 마.`를 붙여 다시 보낸다.

> Copilot이 터미널 명령이나 파일 쓰기 승인을 물으면 내용을 읽고 **Allow once**만 누른다. Allow all·전체 자동 승인은 쓰지 않는다.

## 0-2. 터미널에 실습 저장소와 스킬 준비

Workbench 터미널(`/workspace`)에서 실행한다. Workbench에는 `gh`·`az`가 없고, 필요하지도 않다.

```bash
cd /workspace
git clone --depth 1 https://github.com/HakjunMIN/discovery-service-pg geo-lab
python3 -m pip install --user --quiet uv
export PATH="$HOME/.local/bin:$PATH"
cd geo-lab && uv venv --python 3.12 && uv pip sync --python .venv requirements.lock \
  && uv pip install --python .venv --no-deps -e . && cd ..
```

준비 확인(대조 실험 명세를 읽어 지문을 출력한다):

```bash
cd /workspace/geo-lab && uv run --no-sync python -c "import json; from discovery_lab.geometry import validate_spec, spec_digest; s=json.load(open('scenarios/geometry-mwt/research/controlled.json')); validate_spec(s); print('spec ok', spec_digest(s)[:8])"
```

`spec ok 7b65f545`가 나오면 된다. 새 터미널을 열면 `export PATH=...` 줄을 다시 실행한다.

**실습 스킬 설치(Copilot Chat용).** Copilot Chat은 Workbench 폴더 루트의 `/workspace/.github/skills/`만 읽는다(`geo-lab` 안의 스킬은 읽지 않는다).
그래서 저장소의 세 스킬을 그 위치로 복사한다. 그곳에는 Workbench 기본 파일(`copilot-instructions.md`, `agents/`, 스킬 `ask-discovery`·`ask-discovery-engine`)이 이미 있다.
기본 파일은 지우거나 고치지 않는다. 이 실습에서는 기본 스킬을 쓰지 않는다.

```bash
mkdir -p /workspace/.github/skills
cp -r /workspace/geo-lab/.github/skills/{discovery-geometry,geometry-paper-card,geometry-preregistration} /workspace/.github/skills/
```

**전문 스킬 설치(공개 저장소의 고정 커밋).** 출처와 라이선스 파일을 함께 받는다. 저장소에 사본을 두지 않는 이유는 원저작자의 라이선스와 갱신 이력을 그대로 따르기 위해서다.

```bash
get_skill() {  # 사용: get_skill <owner/repo> <commit> <skill>
  rm -rf /tmp/skill-src
  git clone -q --filter=blob:none --no-checkout "https://github.com/$1" /tmp/skill-src \
    && git -C /tmp/skill-src sparse-checkout set --no-cone "skills/$3" 'LICENSE*' \
    && git -C /tmp/skill-src checkout -q "$2" \
    && cp -r "/tmp/skill-src/skills/$3" /workspace/.github/skills/ \
    && cp /tmp/skill-src/LICENSE* "/workspace/.github/skills/$3/" \
    && echo "installed $3 from $1@${2:0:12}"
}
get_skill K-Dense-AI/scientific-agent-skills 4c84072e38c381581b8217a314211d24cc20a4d3 scientific-critical-thinking
get_skill K-Dense-AI/scientific-agent-skills 4c84072e38c381581b8217a314211d24cc20a4d3 sympy
get_skill MicrosoftDocs/Agent-Skills 9b16b5c7c7716949c83fc4bbdc448e0ada7f93a3 azure-microsoft-discovery
ls /workspace/.github/skills
```

| 스킬 | 출처 | 쓰는 곳 |
|---|---|---|
| `discovery-geometry` | 이 저장소 | 전 단계 공통 규칙(에이전트·승인·재검증) |
| `geometry-paper-card` | 이 저장소 | 1-2 Scout 응답 → 논문 카드, Bookshelf 대조 |
| `geometry-preregistration` | 이 저장소 | 2-3 결과를 보기 전 가설·판정 규칙 동결 |
| `scientific-critical-thinking` | K-Dense-AI/scientific-agent-skills(MIT) | 4-3 결론 감사 |
| `sympy` | K-Dense-AI/scientific-agent-skills(MIT) | 1-4 손 반례의 정확 계산(선택) |
| `azure-microsoft-discovery` | MicrosoftDocs/Agent-Skills(CC-BY-4.0) | Discovery 용어·화면 질문(선택) |

마지막 `ls`에는 위 여섯 개와 기본 스킬 두 개(`ask-discovery`, `ask-discovery-engine`)가 함께 보인다. 리허설에서 세 `installed …` 줄이 모두 출력됐다.

Copilot Chat 입력창에 `/geo`처럼 앞 글자를 입력해 위 스킬 이름이 목록에 보이면 설치된 것이다. 보이지 않으면 Chat의 새 대화(+)를 연다.
스킬은 Copilot에게 주는 작업 지침이다. Discovery 에이전트·Azure 권한·비용 상한을 대신하지 않는다.
리허설에서 `/scientific-critical-thinking`을 부르자 Copilot이 당시 이름인 `postech-geometry-discovery`(현재 `discovery-geometry`)도 스스로 읽고, Discovery 도구를 부르지 않고 답했다.

## 0-3. AI capabilities 확인

왼쪽 Discovery 패널의 **AI capabilities**를 연다.

| 탭 | 확인할 항목 |
|---|---|
| Agents | `GeometryScoutAgent`, `GeometryLibrarianAgent`, `GeometryPlannerAgent`, `GeometryRunnerAgent`, `GeometryCriticAgent` |
| Bookshelves | `geometry-notes`(교재 3개), `geometry-literature`(논문 카드 7개). 둘 다 Used in project |
| Tools | `geometry-search-cpu` |

각 에이전트를 눌러 지시문의 첫 줄과 연결된 Bookshelf·도구를 읽고 아래 표를 채운다. 이 표가 이후 단계의 "누구에게 무엇을 물을지" 기준이다.

| 에이전트 | 연결된 Bookshelf·도구 | 하지 말라고 적힌 것 한 가지 |
|---|---|---|
| Scout | | |
| Librarian | | |
| Planner | | |
| Runner | | |
| Critic | | |

Skills 탭은 이 프로젝트에서 `non-DAS project` 오류가 날 수 있다. 이 실습의 스킬은 0-2에서 설치한 Copilot Chat 스킬이므로 무시한다.

## 0-4. 내 세션 만들기

1. Discovery 패널의 **New session**을 누른다. 가운데에 Session / Tasks / Agent Logs (Foundry) 탭이 열린다.
2. 입력창 아래 에이전트 선택 목록을 열어 Geometry 에이전트 다섯 개가 보이는지 확인한다.
   보이지 않으면 **F1 → Developer: Reload Window**를 실행하고 15~30초 기다린 뒤 다시 연다.
3. 이 세션 하나에서 1~4단계의 모든 Discovery 요청을 보낸다. 세션 이름(왼쪽 Shared sessions 또는 탭 제목)을 기록한다.

## 체크포인트

- [ ] Open in workbench로 열었고 Copilot Chat에 본인 GitHub 계정으로 로그인했다.
- [ ] 터미널에서 `spec ok 7b65f545`를 확인했다.
- [ ] Configure Tools에서 Discovery MCP 도구가 해제되어 있다.
- [ ] Copilot Chat `/` 목록에서 실습 스킬 여섯 개를 확인했다(기본 `ask-discovery`·`ask-discovery-engine`은 쓰지 않는다).
- [ ] AI capabilities에서 에이전트 다섯 개, Bookshelf 두 개, 도구 하나를 확인하고 표를 채웠다.
- [ ] 세션 하나를 만들고 에이전트 목록에서 Geometry 에이전트 다섯 개를 확인했다.

다음: [1. 문헌과 추측](01-conjecture.md)
