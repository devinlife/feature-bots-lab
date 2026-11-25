상태: 멈춤

2차 리뷰에서 major 1건이 남아 U13 병합을 중단했습니다. CSV 가져오기가 등록 계좌 검사를 거치지 않아 미등록 계좌의 거래를 저장할 수 있습니다. 계좌 칸이 비어 있고 기본 계좌인 현금을 삭제한 경우에도 같은 문제가 발생합니다.

- 작업 공간: `/Users/watson/orca/workspaces/gagyebu/u13`
- 브랜치 및 검토 대상: `unit/U13`, `1ca7f8cc906dfb4f56751414b926ef71752884f8`
- 검증: 리베이스 후 커밋 5개에서 각각 `npm test` 통과. 최종 217개 통과.
- 리뷰: 1차 minor 2건 반영. 2차 critical 0건, major 1건, minor 0건.

## 리베이스 충돌

CSV 가져오기 변경과 겹친 `src/category.js`, `src/store.js`, `src/commands/add.js`, `src/transaction.js`, `test/transaction.test.js`의 충돌을 해결했습니다. 가져오기에서 CSV의 계좌명을 보존하는 동작을 유지했고, 가져오기 테스트 픽스처를 현재 데이터 스키마에 맞췄습니다. 2차 리뷰는 가져오기에도 등록 계좌 검사를 적용하고 오류 발생 시 원본 파일 보존을 확인하는 테스트를 추가하도록 요청했습니다.
