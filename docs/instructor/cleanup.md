# 실습 리소스 정리

기본 동작은 정리 계획 출력이다. 리소스 그룹 삭제, 접두어 검색 후 일괄 삭제, 기존 Workspace·모델·CPU pool·storage account·identity 삭제는 하지 않는다. 실제 생성과 소유를 확인한 manifest ID만 역순으로 대상으로 삼는다.

먼저 학생의 새 제출을 중단하고 실습 작업과 Engine이 끝났는지 확인한다. 공유 환경의 다른 사용자 작업은 임의 중지하지 않는다. 진행 중이거나 응답이 불명확한 생성 요청은 먼저 원격 상태를 대조한다.

모든 팀의 원시 결과·보고서·입력·재현 manifest, KB 원본과 출처, Investigation/Task/검증 결과를 로컬 보관 위치에 내보낸다. 현재 정리 기능은 **내보내기 수집기 자체가 아니라 진행자가 만든 export receipt의 파일 해시·대상 ID 검증기**다. 원격 결과의 완전성·실제 Engine 정지는 진행자가 확인해야 한다. 파일 존재만으로 원격 데이터 전체가 보존되었다고 판단하지 않는다.

보관 디렉터리에 다음 구조의 `export-receipt.json`을 만든다. `resource_ids`는 배포 manifest에서 `owned: true`인 전체 ID 목록이어야 하며, `files`는 실제 내보낸 파일의 상대 경로와 SHA-256이다. 결과 없이 예시 hash를 넣어 통과시키지 않는다.

```json
{
  "deployment_plan_hash": "<deployment hash>",
  "resource_ids": ["<all manifest-owned IDs>"],
  "quiescent": true,
  "files": [
    {"path": "results-and-engine-export.zip", "sha256": "<actual SHA-256>"}
  ]
}
```

```bash
uv run --no-sync python scripts/instructor/cleanup.py --manifest .local/discovery-md-manifest.json \
  --export-receipt .local/export/export-receipt.json --out .local/cleanup-plan.json
```

삭제 대상과 보관물을 확인한 뒤 **정리 계획의 새 hash**를 `--apply`로 전달한다. 배포 hash를 삭제 동의로 재사용하지 않는다. 계획 이후 export 파일이나 원본 배포 manifest가 달라지면 삭제를 중단한다.

비동기 삭제에서는 동일 입력·정리 hash로 재실행해 GET으로 삭제 완료를 확인한다. 삭제 응답이 불명확하면 자동 DELETE 재시도를 하지 않는다. 삭제가 완료될 때까지 비용이 계속될 수 있다. Bookshelf의 관리형 리소스 정리와 실제 추가 비용 종료도 Azure에서 별도로 확인하고, 관리형 리소스 그룹을 임의로 직접 삭제하지 않는다.
