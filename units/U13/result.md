상태: 완료

계좌 등록·조회·삭제, 음수 시작 잔액, 거래의 계좌 지정·변경·필터, 스키마 1→2→3 이행을 구현했습니다. `main`에 fast-forward로 합쳤고 작업 공간과 단위 브랜치를 정리했습니다.

## 커밋

- `68ea612a992177d007f85f17abed8998552a4a9f` 계좌 목록을 저장하는 스키마로 올린다
- `e6638fef257c38f59895a673b4765d7016d4f8fe` 계좌 이름과 시작 잔액을 해석하고 계좌를 관리한다
- `f0c2882fa6eaa4a7f98046f2a7d3dd08f76c28f3` 계좌를 등록하고 조회하고 삭제하는 명령을 추가한다
- `47ea95fdea6af16868f655afde4ae34398d38526` 거래에 계좌를 지정하고 목록에서 계좌로 거른다
- `d694759fae2ff7570fc1621b0c2385f09e012366` 하위 명령 해석과 거래 건수 집계를 공용화한다
- `719eed4a0f05aa844d2f8789fceafb4b430f50e1` CSV 가져오기에도 등록 계좌 검사를 적용한다

## 검증과 리뷰

- 병합 직전 `npm test` 229개 통과. 최종 리베이스 이후 커밋 6개도 각각 통과했습니다.
- r1 minor 2건을 반영해 계좌·분류·예산의 하위 명령 해석과 계좌·분류의 거래 건수 집계를 공용화했습니다.
- r2 major 1건을 반영해 거래 추가와 CSV 가져오기에서 등록 계좌 검사를 공유합니다. 미등록 계좌와 삭제된 기본 계좌의 행 오류 및 원본 파일 보존을 테스트했습니다.
- r3·r4는 지적 0건입니다. 남은 minor는 없습니다.

## 리베이스 충돌과 플랜 변경

- CSV 가져오기 변경과 겹친 `src/category.js`, `src/store.js`, `src/commands/add.js`, `src/transaction.js`, `test/transaction.test.js`의 충돌을 해결했습니다. CSV의 계좌명 복원을 유지하면서 등록된 계좌만 가져올 수 있게 했습니다.
- 로컬 JSON API 변경과 겹친 `src/commands/list.js`, `src/commands/search.js`, `src/commands/budget.js`, `src/input.js`, `src/listing.js`, `test/input.test.js`, `test/list.test.js`, `test/search.test.js`의 충돌을 해결했습니다. API와 CLI의 계좌 필터 및 입력 검증을 공유하고, 예산 명령의 현재 월 계산과 거래 표의 계좌 칸을 유지했습니다. 가져오기와 API의 테스트 픽스처를 현재 스키마로 맞췄습니다.
- 기존 거래의 빈 계좌명은 읽을 수 있으며, 스키마 이행에서 계좌 목록에 추가하지 않습니다.
