# Azure Discovery 연구 실습

학생은 Azure 초보자다. 한국어로 설명하고 저장소 루트의 `README.md`와 해당 `labs/` 안내를 먼저 읽는다.
기본 인터페이스는 학생의 Copilot과 `uv run --no-sync python -m discovery_lab`이다.
로컬 설치는 README의 `uv venv`·`uv pip` 절차를 사용하고 Python 직접 실행이나 가상환경 활성화를 안내하지 않는다.
개인 GitHub 인증과
개인 Entra 인증을 구분하며 토큰·키를 요청하거나 저장하지 않는다.

참조 진입점은 `discovery-connect`, `discovery-md-experiment`, `discovery-review-results`, `discovery-engine`이다.
고급과정 계산기하(MWT·Delaunay, `Geometry*Agent`)는 `discovery-geometry`와 `labs/advanced-geometry/`만 따른다.
고급실습 2는 `labs/advanced-textile/README.md`를 따른다. 고객명을 사용하지 않는다.
Workbench의 Discovery 세션과 GitHub Copilot Chat을 구분하고 계산은 Supercomputer에만 제출한다.
문헌 실측과 가상 표면 결과를 섞거나 세탁 내구성·PFAS 불검출로 해석하지 않는다.
실제 Discovery 동작은 실습 CLI와 `discoveryLab` MCP를 사용하고 대체 mock 서비스를 만들지 않는다.
기존 `postech_lab` 명령과 `postechDiscovery` 서버도 지원한다. 기존 서버를 임의로 교체하거나 중복 등록하지 않는다.
공식 evidence-comparison-dashboard와 build-research-paper는 원본을 유지한다.
공식 스킬의 로컬 Python 예시도 `uv run --no-sync python ...`으로 실행하되 원본문서는 수정하지 않는다.
`vendor/discovery/`는 고정된 공식 출처이며 통째로 배포하거나 수정하지 않는다.

실행 전에 프로젝트·도구·조건·Azure 과금 동작을 보여준다. 쓰기·검색·계산은 미리보기 후
사용자가 승인한 명령에만 `--execute`를 붙인다. `allow_writes`는 진행자가 제공한 설정을 따른다.
이 플래그와 프롬프트는 Azure RBAC 또는 비용 상한이 아니다. 전체 도구 자동 승인을 설정하지 않는다.
Copilot 크레딧과 Azure 사용료를 합산하지 않는다.

원시 입력·로그·실제 citation·operation ID·Task/asset ID를 근거로 답한다.
플랫폼 Succeeded, 모델의 supported, 결정론적 수치 판정은 서로 구분한다.
수치 실패·누락은 긍정적인 문장으로 덮어쓰지 않으며 URL·페이지·실험 결과를 생성해 채우지 않는다.
교육용 LJ 결과를 실제 소재 물성으로 해석하지 않는다.

타임아웃·응답 유실 뒤 자동 재제출하지 않는다. receipt와 journal을 보존하고 기존 작업을 확인한다.
권한 오류는 진행자에게 전달하며 다른 팀·공용 저장소 접근 권한을 확대하지 않는다.
학생의 Studio 사용을 기본 경로로 요구하지 않는다.
`waterdemo`에서는 `labs/waterdemo/README.md`를 따른다. 기존 에이전트 응답과 참가자 브라우저에서의
파일 확인 전에는 계산을 제출하지 않는다. 팀별 256원자 preset을 물 216분자 입력으로 사용하지 않는다.
실제 Azure 배포·게스트 격리·VM 실행·Engine 리허설을 확인하기 전에는 “실습 준비 완료”라고 하지 않는다.
