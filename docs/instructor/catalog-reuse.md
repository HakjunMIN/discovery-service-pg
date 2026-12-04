# 공식 Discovery 자산 재사용

공식 [`microsoft/discovery`](https://github.com/microsoft/discovery)의
`08cb6df3a04448a59b9527b48ce8244e21a42319`를 기준으로 필요한 자산을 가져왔다.
원본 65개 파일의 경로·SHA-256·출처는
[`config/discovery-catalog.lock.json`](../../config/discovery-catalog.lock.json)에 있다.
MIT 라이선스와 원래 저작권·논문 출처를 보존했다. 원본은 수정하지 않고 별도 교육용 계약을 적용한다.

## 실습에 사용하는 구성

| 공식 자산 | POSTECH 적용 |
|---|---|
| `starter-kits/chemistry-and-materials/kit.json` | 화학·재료 워크벤치 중 LAMMPS 중심 subset. 전체 20개 에이전트를 배포하지 않음 |
| `agents/lammps/agent.yaml` | 원본 timestep sweep 지침을 활용한 Planner·Runner. Planner는 실행 도구 없음 |
| `agents/bookshelf-researcher/agent.yaml` | 실제 Bookshelf에 연결하는 문헌 조사 역할. 출처 없는 주장·가공 인용 금지 |
| `agents/stat-agent/agent.yaml` | 핵심 검토 원칙만 Critic에 전용. 통계 도구·패키지가 배포됐다고 주장하지 않음 |
| `skills/evidence-comparison-dashboard` | 출처 링크·누락값을 보존하는 HTML 근거 비교표. 공식 코드를 수정 없이 사용 |
| `.github/skills/discovery-design-tasks` | 실제 서비스 Task·의존성 설계 참고. 카탈로그 파일을 배포된 에이전트로 간주하지 않음 |
| `skills/build-research-paper` | 실제 결과가 확보된 뒤 선택하는 PDF 논문 작성 확장. 기본 실습에 TeX 설치 불필요 |

선별 구성은 [`catalog-profile.json`](../../scenarios/materials-md/catalog-profile.json),
역할별 변경 사항은 [`overlays/`](../../scenarios/materials-md/overlays/)에서 관리한다.
이 구성은 공식 카탈로그에 게시된 신규 스타터킷이 아니라 **교육용 subset profile**이다.
원본 에이전트가 사용하는 도구·라이브러리의 설치 상태는 실제 VM에서 별도로 확인해야 한다.

## 가장 유사한 공식 실습

LAMMPS 원본에는 timestep `[0.001, 0.005, 0.01]` sweep과 LJ **HEX/eHEX 에너지 보존 비교**가 있다.
우리 기본 실습은 이를 참고하되 승인된 조건을 유지한다:

- 256 atoms, 같은 초기 restart, 같은 물리 시간, NVE 생산 구간.
- 2 CPU / 4 GiB / GPU 0 / 300초, 2조건 + 선택 1조건.
- 전체 에너지 `(E(t)-E(0))/(N*epsilon)`와 **물리 시간**에 대한 기울기를 비교.

공식 `quick-test`는 LJ 2,000 atoms, `tprod=500`, `dt=0.007`로 약 71,428 step이다.
또한 열원을 사용하는 NEMD이며 기본 NVE 과제와 다른 실험이다.
`pair_style lj/sf` 등 필요한 기능도 실제 이미지에서 확인해야 한다.
따라서 [`example-input-files/`](../../vendor/discovery/agents/lammps/tools/lammps-cpu/example-input-files/)는
**진행자·선택 심화 실습**으로 제공하고 기본 제출 경로에서 자동 실행하지 않는다.

공식 `analyze_energy_drift()`는 step당 에너지 변화율과 평균 에너지 대비 백분율을 계산한다.
그 값을 우리 정규화 지표로 바꿔 부르지 않는다.
기존 수치 검사기는 원시 로그·완료 시간·초기 상태 일치를 확인하는 교육용 검증 계층으로 유지한다.

## 준비 명령 — Azure 변경 없음

원본 무결성 확인:

```bash
uv run --no-sync python -m postech_lab.catalog verify
```

실제 배포 계획에서 정한 tool ID가 들어 있는 팀 설정과 GA KB ID를 사용해
로컬 에이전트 정의를 생성한다:

```bash
uv run --no-sync python -m postech_lab.catalog render \
  --config .local/workshop.toml \
  --model gpt-5-4 \
  --knowledge-base /bookshelves/BOOKSHELF/knowledgeBases/KB \
  --output .local/rendered-agents
```

`BOOKSHELF`, `KB`는 진행자가 승인한 실제 이름으로 바꾼다.
이 명령은 네 파일을 생성할 뿐, 리소스 존재·권한·배포 완료를 증명하지 않는다.
동일 출력 폴더를 덮어쓰지 않는다. 실제 등록과 readiness 확인은 별도 배포 단계에서 수행한다.

생성 정의는 `humanInTheLoop=Enabled`, 각 계산 도구는 `confirmation=Enabled`로 설정한다.
**공식 starter-kit/agent deployer는 이 값을 일괄 `Disabled`로 변경하므로 그대로 실행하지 않는다.**
기존 이미지와 서비스를 재사용하는 실습 전용 배포 경로가 최종 서버 설정을 다시 확인해야 한다.
프롬프트의 제한만으로 권한·예산이 강제되는 것은 아니다.

## 학생 연구 스킬

공식 두 스킬을 `.github/skills/`에 원본 그대로 포함했다.
Copilot에서 실제 Bookshelf 근거를 확보한 뒤 다음과 같이 요청한다:

> 방금 검색한 자료의 원문 식별자와 실제 출처 링크를 보존해서
> evidence-comparison-dashboard 스킬로 근거 비교표를 만들어줘.
> 보고되지 않은 값은 추정하지 말고 not reported로 표시하고 verify까지 수행해줘.

도구가 HTTP(S) 원문 링크를 반환하지 않고 내부 asset ID만 반환했다면 링크를 만들지 않는다.
이 경우 원래 식별자를 유지하는 Markdown 근거표를 사용하고 대시보드는 보류한다.
공식 대시보드는 문헌 비교용이며, 수치 판정이나 시뮬레이션을 대신하지 않는다.

PDF 작성은 선택이다. `build-research-paper`는 Bash와 Tectonic, 선택적으로 Pandoc을 사용하므로
학생 기본 경로에서는 Markdown 보고서·PNG로 마무리한다. 설치·출판·외부 업로드는 자동으로 하지 않는다.

## 재현과 업데이트

공식 저장소의 해당 commit을 별도 로컬 checkout에 받은 후:

```bash
uv run --no-sync python scripts/instructor/import_catalog.py --source .local/upstream/discovery
```

가져오기는 고정 commit·origin을 확인하고 Git 객체에서 읽는다. 변경된 로컬 파일을 덮어쓰지 않는다.
업데이트는 새 commit의 라이선스·동작·도구 요구 사항을 검토한 뒤 별도 변경으로 진행한다.
Windows checkout에서도 원본 hash가 유지되도록 해당 경로에만 `.gitattributes -text`를 적용했다.

## 검증 상태 구분

공식 자료의 재사용이나 로컬 정의 생성은 **POSTECH 환경의 실행 검증이 아니다**.
실제 VM 계산, Bookshelf 인덱싱·인용, 게스트 권한, Engine, 15명 리허설은 별도 완료 조건이다.
공식 CMS moisturizer 예제도 현재 원본 README에 `not yet runnable`로 명시되어 있어
이를 검증 완료된 대체 과제로 채택하지 않았다.
