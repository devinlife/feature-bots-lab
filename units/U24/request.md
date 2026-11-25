# 사용 설명서와 끝-끝 시험

## 요청

처음 쓰는 사람이 README만 보고 쓸 수 있게 사용 설명서를 쓰고, 실제 쓰임새 하나를 처음부터 끝까지 도는 시험을 더한다.

## 완료 조건

- `README.md`: 설치(Node 24, `npm link` 또는 `node bin/gagyebu.js`), 데이터 파일 위치, 빠른 시작(분류·계좌·거래 몇 개·요약까지 명령 6~10줄), 명령별 사용법 요약 표(명령, 하는 일, 주요 옵션), 웹 화면 띄우기, 백업·되돌리기, 종료 코드 표.
- README의 명령 표와 `gagyebu help`의 명령 목록이 같다. 테스트가 README의 표에서 명령 이름을 읽어 `help`의 목록과 대조한다.
- 모든 명령이 `gagyebu <명령> --help`로 자기 사용법을 보인다(종료 0). 지금 빠진 명령이 있으면 채운다.
- `test/e2e.test.js`: 빈 임시 데이터로 계좌 추가 → 반복 거래 규칙 → `recurring apply` → 거래 몇 건 add(입력 편의 포함) → 이체 → 예산 → `summary`·`report`·`stats`·`balance`의 `--json` 값 확인 → `export` → 새 데이터 파일로 `import` → 같은 요약 값 → `undo`로 import 되돌림 → `backup`·`restore`. 날짜는 `GAGYEBU_TODAY`로 고정.
- 테스트: README 대조, 모든 명령 `--help`, e2e.

## 범위 밖

- 새 기능, npm 배포
