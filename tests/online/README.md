# 실환경 확인 절차

이 디렉터리는 운영자용 절차이며 자동 유료 테스트를 포함하지 않는다.
오프라인 pytest 통과와 실제 Azure 검증을 구분한다. `.local/readiness.json`은 현재 false다.
파생 LAMMPS 이미지의 로컬 Docker 계산은 실행했지만 Azure VM·Engine 검증을 대신하지 않는다.
실습 전용 이미지의 별도 ACR 게시는 승인받아 완료했다.
Storage 정책의 공식 승인·허용 구성과 실제 NAT 경유 전송은 아직 확인되지 않았다.

실제 환경·예산·정확한 plan hash가 승인된 후 다음 증거를 `.local/`에 보관한다.

| 확인 | 필수 근거 |
|---|---|
| 배포 | 소유 리소스 ID·실제 provisioning 완료·배포 manifest |
| 파일 전송 | 허용된 진행자/강의장 네트워크의 개인 Entra 업로드·다운로드, Discovery 실행 환경의 입력·출력 접근 |
| Bookshelf | 문서 3개 처리/실패 지표, 실제 검색 2건의 citation과 원본 대조 |
| 초기 상태 | 실제 LAMMPS 버전·image digest·restart SHA-256·평형화 로그 |
| 직접 계산 | receipt·operation terminal 상태·원시 로그·독립 분석 |
| Engine | 서버 Task 4개 의존 관계·실제 Runner asset·독립 수치 재검증 |
| 도구 확인 | 학생이 Studio 없이 확인/거부할 수 있는 실제 경로 |
| 게스트 접근 | 자신의 팀 접근 성공, 타 팀 프로젝트·Blob 접근 거부 |
| 수업 부하 | 15개 작업의 25분 이내 처리 여부, 콜드/웜·대기/계산 구분 |
| 종료 | Engine Inactive, 활성 계산 종료/취소 확인 |

관리자 계정으로 성공한 결과를 게스트 검증으로 대체하지 않는다.
입력 조건을 바꾸었다면 변경 내용을 기록하고 실제 결과로 preset을 다시 검증한다.
실제 검증 전 candidate 상태를 해제하거나 수치를 기준 결과로 고정하지 않는다.
Windows/macOS 및 실제 VS Code MCP/스킬 인식도 각각 확인한다.

연결은 [학생 CLI](../../labs/00-connect/README.md),
생성과 과금은 [진행자 setup](../../docs/instructor/setup.md),
실패·수동 정리는 [runbook](../../docs/instructor/runbook.md)을 따른다.
