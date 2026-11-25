# 외부 감사 2 (main bcbb28d, U01–U26 병합본, Opus 서브에이전트, 읽기 전용)

npm test 315개 통과. 리포 수정 없음.

## 감사 1 대비
- 업무 로직이 run() 안에 갇힘 → 해결(transaction.js:181 필터, :63/:151 생성·수정, report.js:42 월 집계).
- 구분 이분법·이체가 지출로 셈 → 해결(types.js:1-6, 목록 합계가 이체를 따로 센다).
- 데이터 읽기 6벌·레코드 검증 부재 → 해결(store.js:75 loadData, :85-119 레코드 검증). 단 id 중복·nextId 검사는 없다(B3).
- 스키마 단계 사슬 → 해결(store.js:69 MIGRATIONS).
- 복사를 막는 규칙 → 일부. 새 복사는 리뷰가 실제로 짚었다(U13, U15, U21, U22). 그러나 기존 복사를 "범위 밖/owner 판단"으로 넘기면 남는다(U24 r1이 output() 5벌을 짚었으나 4벌 남음).
- 남음: category.test.js:61 공백 줄이기, 과잉 구현(store.js:345 권한 보존, errors.js:14 CR/LF, store.js:22 `~`).

## U25 뒤 새 복사·구조 어긋남
- 단일 명령 옵션 해석 상용구가 14개 파일에(9개는 U25 뒤). parseSubcommand(options.js:56)는 있으나 단일 명령용 없음. parseSubcommand가 공용 모듈 안에서 console.log(options.js:68,88).
- 여러 건 추가: import.js:67-70, recurring.js:84-88이 각자 이어 붙이고 nextId를 올린다.
- 기본 날짜 3벌(transfer.js:35, balance.js:30, transaction.js:58), 기본 달 3가지 꼴.
- restore.js:33-34가 loadData를 다시 구현. loadData 바로 앞 validateDataOption 중복 호출 8곳.
- 조사 하드코딩(input.js:74,75,88). 계좌 이름 해석이 category.js의 parseName을 빌림.

## 동작 확인
- 계좌·거래·이체·반복(31일→2월 28일)·예산·summary·report·stats·balance·export/import·undo·backup/restore·웹 보고서·POST 폼(303, 이스케이프, 400, 403/415/405)의 숫자를 손으로 대조해 모두 맞음. 오류 경로 36개가 종료 코드·한 줄 오류·사용법 관례를 지키고 스택 없음.
- B1: 데이터 파일이 깨졌으면 restore --yes가 현재 파일을 읽다가 종료 1(restore.js:34, store.js:312). 복원이 가장 필요할 때 실패.
- B2: 반복 규칙이 쓰는 계좌·분류를 account rm·category rm이 지운다(account.js:42-52, category.js:58-68). 그 뒤 recurring apply 전체가 실패.
- B3: nextId를 검사하지 않아 nextId:1 파일에 add하면 #1이 둘, rm 1은 먼저 것을 지운다.
- 작은 것: 이체만 있는 달 summary가 "거래가 없습니다"(list와 어긋남), API 오류에 CLI 옵션 이름(`--type은`), "-세요" 문구 4곳.

## 테스트
- recurring.test.js:252는 B2 증상을 굳히고 막는 테스트가 없다. restore.test.js:124는 파일 없음만 본다. id·nextId 검사 테스트 없음.
- readme.test.js는 명령 이름·순서만 봐 README 옵션 누락(edit의 --type 등)을 못 잡는다.

## 판정
PoC 수준으로 일관된 코드베이스. 감사 1의 상위 4건은 실제로 해결. 남은 결함은 단위 사이의 참조 무결성과 복구 경로에 몰려 있다. 다음 단위 후보: 참조 무결성(→U28), 손상 파일 복원(→U29), 명령 상용구 정리(→U30). 리뷰 규칙에 "짚은 기존 복사는 그 단위에서 함께 지운다"를 제안.
