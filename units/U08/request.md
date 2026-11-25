# 월 요약

## 요청

`gagyebu summary`로 한 달의 수입·지출과 분류별 합계를 보인다.

## 완료 조건

- 사용법: `gagyebu summary [--month YYYY-MM] [--json] [--data <경로>]`. `--month`가 없으면 이번 달(U05의 "오늘" 기준을 따른다). 형식이 틀리면 사용법 오류.
- 출력(표):
  - 첫 줄 `<YYYY>년 <M>월`
  - `수입 <합>원`, `지출 <합>원`, `차액 <수입-지출>원`(음수는 `-1,000원`처럼)
  - 지출 분류별 표: 분류, 금액, 비율(지출 합 대비 %, 소수 첫째 자리), 건수. 금액 큰 순, 같으면 분류 이름 순. 0원 분류는 보이지 않는다.
  - 수입도 같은 꼴의 표(있을 때만)
  - 그 달에 거래가 없으면 `<YYYY>년 <M>월 거래가 없습니다.` 한 줄
- `--json`: `{ month, income, expense, net, expenseByCategory: [{category, amount, ratio, count}], incomeByCategory: [...] }`(ratio는 0~1 수).
- `transfer` 구분은 아직 없지만, 생기면 수입·지출에 넣지 않도록 `expense`·`income`만 센다.
- 칸 맞춤과 금액 형식은 `list`와 같은 함수를 쓴다.
- 테스트: 달 경계(말일·다음 달 1일), 비율 반올림, 정렬, 빈 달, JSON, 형식 오류.

## 범위 밖

- 예산(다음 단위), 차트
