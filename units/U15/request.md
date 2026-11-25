# 반복 거래

## 요청

월세·통신비처럼 매달 같은 날 생기는 거래를 규칙으로 두고, 명령 한 번으로 그 달 거래를 만든다.

## 완료 조건

- 데이터에 `recurring`(규칙 배열: `id`, `day`(1~31), `type`, `amount`, `category`, `account`, `memo`, `tags`, `start`(YYYY-MM), `end`(YYYY-MM 또는 null))을 둔다. 없으면 빈 배열로 본다.
- `recurring add <금액> --day <일> [--type …] [--category …] [--account …] [--memo …] [--tag …] [--start YYYY-MM] [--end YYYY-MM]`: 값 검증은 `add`와 같다(분류·계좌 존재 포함). `start` 기본은 이번 달. 이체는 받지 않는다.
- `recurring list [--json]`, `recurring rm <id>`.
- `recurring apply [--month YYYY-MM] [--dry-run]`(기본 이번 달): 그 달에 걸친 규칙마다 거래 하나를 만든다. 날짜는 그 달의 `day`일이고, 그 달에 없는 날(31일 등)은 말일로 한다. 만든 거래에 `recurringId`와 `recurringMonth`를 두어, 같은 규칙·같은 달은 두 번 만들지 않는다(다시 돌리면 0건). 결과 `<N>건을 만들었습니다(이미 있음 <M>건).`
- 규칙을 지워도 이미 만든 거래는 남는다.
- 테스트: 말일 처리(2월, 30일 달), 시작·끝 달 경계, 두 번 적용, dry-run, 규칙 검증.

## 범위 밖

- 매주·매년 규칙, 자동 실행
