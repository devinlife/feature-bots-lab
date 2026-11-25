# 연간 보고

## 요청

`gagyebu report --year`로 한 해의 달별 수입·지출을 표로 보인다.

## 완료 조건

- 사용법: `gagyebu report [--year YYYY] [--json] [--data <경로>]`, 기본 올해.
- 표: 1월~12월 줄마다 수입, 지출, 차액, 지출 1위 분류(금액). 거래가 없는 달도 0으로 보인다. 맨 아래 합계 줄과 `월평균 지출 <금액>원`(거래가 있는 달 수로 나눈 값, 원 미만 반올림).
- 이체는 넣지 않는다.
- `--json`: `{ year, months: [{ month: "YYYY-MM", income, expense, net, topCategory }], total: { income, expense, net }, averageExpense }`.
- 월 요약(U08)과 같은 집계 함수를 쓴다. 같은 달의 숫자가 `summary`와 다르면 안 된다(테스트로 대조).
- 테스트: 빈 해, 일부 달만 있는 해, 1위 분류 동률(이름순), 평균 반올림, summary와 대조.

## 범위 밖

- 여러 해 비교, 차트(다음 단위)
