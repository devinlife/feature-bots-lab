# U08 월 요약: 구현 플랜

## 지금 상태

- `src/cli.js`: `commands` 맵(help·add·list·edit·rm·category)에 모듈을 걸고 `run(args, { commands })`로 넘긴다. `help`는 각 모듈의 `summary` 문자열로 목록을 낸다. `test/cli.test.js`의 help 테스트가 그 목록 전체를 기대값으로 가진다.
- `src/commands/list.js`: 읽기 전용 명령의 본보기다. `parseOptions` → `--help` → 남는 인자 → 값 검사(`--data ''`는 사용법 오류) → `resolveDataPath` + `readData` → `transactions`가 배열이 아니면 `DataError` → `--json`이면 JSON, 아니면 `formatTable` + 합계 줄.
- 도우미: `formatWon(amount)`(format.js, `toLocaleString('en-US')`라서 음수는 이미 `-1,000원`이 된다), `formatTable(rows, { right })`(한글 두 칸 폭), `displayWidth`, `today(env)`(input.js, `GAGYEBU_TODAY`를 덮어쓰기로 쓰고 틀린 값이면 `UsageError`), `parseOptions`, `UsageError(message, usage)`·`DataError`.
- 테스트는 `spawnSync`로 `bin/gagyebu.js`를 임시 폴더 데이터로 돌린다(`test/list.test.js`의 `fixture`가 본보기: `GAGYEBU_TODAY`를 지우거나 덮어쓴다).

## 요구사항

1. 사용법 `gagyebu summary [--month YYYY-MM] [--json] [--data <경로>]`. `--month`가 없으면 `today()`가 정한 날의 달. `--month` 형식이 틀리면 사용법 오류(종료 2).
2. 표 출력:
   - 첫 줄 `<YYYY>년 <M>월`(달은 앞 0 없이).
   - `수입 <합>원`, `지출 <합>원`, `차액 <수입-지출>원`(음수는 `-1,000원`).
   - 지출 분류별 표: 분류, 금액, 비율(지출 합 대비 %, 소수 첫째 자리), 건수. 금액 큰 순, 같으면 분류 이름 순. 0원 분류는 보이지 않는다(거래가 있는 분류만 나오므로 자연히 지켜진다).
   - 수입 분류별 표도 같은 꼴, 수입 거래가 있을 때만.
   - 그 달에 수입·지출 거래가 없으면 `<YYYY>년 <M>월 거래가 없습니다.` 한 줄만.
3. `--json`: `{ month, income, expense, net, expenseByCategory: [{ category, amount, ratio, count }], incomeByCategory: [...] }`, `ratio`는 0~1 수.
4. `type`이 `expense`·`income`인 거래만 센다(`transfer` 등 다른 구분은 수입·지출·표·건수 어디에도 넣지 않는다).
5. 칸 맞춤과 금액 형식은 `formatTable`·`formatWon`을 쓴다.
6. 테스트: 달 경계(말일·다음 달 1일), 비율 반올림, 정렬, 빈 달, JSON, 형식 오류.

## 커밋

### 1. summary 명령으로 한 달의 수입·지출과 분류별 합계를 보인다

- 바꿀 파일: `src/commands/summary.js`(새), `src/cli.js`(`commands`에 `summary`를 `category` 뒤에), `test/summary.test.js`(새), `test/cli.test.js`(help 목록 기대값에 `summary` 줄 추가).
- 사용법 줄: `사용법: gagyebu summary [--month YYYY-MM] [--json] [--data <경로>]`. `summary --help`는 이 한 줄, 종료 0.
- 모듈의 `summary` 문구: `한 달의 수입·지출과 분류별 합계를 보여 줍니다.`
- 동작:
  - 옵션 처리 순서는 `list`와 같다: `parseOptions({ values: ['month', 'data'], flags: ['json', 'help'] })` 오류 → `--help` → 남는 인자(`예상하지 않은 인자 <값>`) → `--month` 검사 → `--data ''`(`--data 값이 비었습니다`). 사용법 오류는 데이터를 읽기 전에 낸다.
  - `--month` 검사: `/^\d{4}-(0[1-9]|1[0-2])$/`가 아니면 `UsageError('--month는 YYYY-MM 형식의 달이어야 합니다: <값>', USAGE)`. 없으면 `today().slice(0, 7)`.
  - 읽기: `resolveDataPath` + `readData`, `transactions`가 배열이 아니면 list와 같은 `DataError`. 쓰지 않는다.
  - 집계: `transaction.date.slice(0, 7) === month`이고 `type`이 `expense` 또는 `income`인 거래만. 구분별로 분류마다 `{ category, amount, count }`를 모으고, 금액 내림차순, 같으면 분류 이름 오름차순(`a < b` 비교, 코드 포인트 순).
  - `ratio = amount / 구분 합`(반올림하지 않은 수). 표의 비율은 `(Math.round(amount * 1000 / 합) / 10).toFixed(1) + '%'`(사사오입, 정수 계산으로 `toFixed`의 이진 오차를 피한다).
  - 표 출력(빈 달이 아닐 때):
    ```
    2026년 2월
    수입 3,000,000원
    지출 52,500원
    차액 2,947,500원

    지출 분류  금액     비율   건수
    식비      40,000원  76.2%    3
    교통      12,500원  23.8%    1

    수입 분류  금액        비율    건수
    급여      3,000,000원  100.0%    1
    ```
    - 첫 줄, 세 합계 줄, 빈 줄, 지출 표(머리 `['지출 분류', '금액', '비율', '건수']`, `right: [1, 2, 3]`), 수입이 있으면 빈 줄 + 수입 표(머리 `수입 분류`). 지출이 없고 수입만 있으면 지출 표는 빼고 수입 표만(합계 줄 뒤 빈 줄 하나).
    - 건수는 숫자만(`3`).
  - 빈 달: `2026년 2월 거래가 없습니다.` 한 줄, 종료 0.
  - `--json`: `JSON.stringify(result, null, 2)`. `month`는 `"YYYY-MM"` 문자열, `net = income - expense`, 분류 배열은 표와 같은 순서. 빈 달도 `{ month, income: 0, expense: 0, net: 0, expenseByCategory: [], incomeByCategory: [] }`를 낸다(안내 줄 아님).
- 테스트(`test/summary.test.js`, list.test.js의 `fixture` 꼴):
  - 달 경계: `2026-01-31`, `2026-02-01`, `2026-02-28`, `2026-03-01` 거래 → `--month 2026-02`에 2월 1일·28일만 들어간다. 윤년 `2028-02-29`도 `2028-02`에 들어간다.
  - `--month` 없음: `GAGYEBU_TODAY=2026-02-10`이면 2월 요약(첫 줄 `2026년 2월`). 달 앞 0이 빠지는지 `--month 2026-11` → `2026년 11월`도.
  - 비율 반올림: 지출 1·1·1(세 분류)이면 `33.3%`, 1/16(=6.25%)이 `6.3%`가 되는 값(예: 1원과 15원 → `6.3%`, `93.8%`). JSON의 ratio는 반올림 전 값(1/3 등)과 같다.
  - 정렬: 금액 내림차순, 같은 금액이면 이름 순(예: `교통`·`식비`가 같은 금액이면 `교통` 먼저).
  - 출력 전체를 문자열로 비교하는 테스트 하나(위 예시 꼴, 한글 폭 맞춤 포함). 차액 음수(`-1,000원`)인 경우도 하나.
  - 수입이 없으면 수입 표가 없다. 지출이 없고 수입만 있는 달.
  - `transfer` 거래는 합계·표·건수에 들어가지 않는다. 그 달에 `transfer`만 있으면 빈 달 안내.
  - 빈 달(데이터 파일 없음, 다른 달만 있음) → 안내 한 줄. 빈 달 `--json` → 0과 빈 배열.
  - `--json` 구조와 값 deepEqual.
  - 형식 오류: `--month 2026-2`, `2026-13`, `2026-00`, `26-02`, `2026-02-01`, `--month` 값 없음, 모르는 옵션, 남는 인자, `--data ''` → 종료 2, stdout 빈, stderr 첫 줄 `오류: …`, 둘째 줄 사용법. 이때 데이터 파일을 읽지 않는다(깨진 JSON 파일을 두고도 종료 2인지로 확인).
  - 깨진 JSON·`transactions`가 배열이 아님 → 종료 1.
  - `summary --help` → 사용법 한 줄, 종료 0.
- 확인: `npm test`, 임시 `--data`로 `node bin/gagyebu.js add …` 몇 번 뒤 `summary`·`summary --json` 수동 실행.

## 점검 항목

- `summary` 사용법 오류(모르는 옵션, 값 없는 `--month`, 남는 인자, `YYYY-MM`이 아니거나 달이 01~12가 아닌 `--month`, 빈 `--data`) → 종료 2, stdout 빈, stderr `오류: …` 한 줄 + `사용법: gagyebu summary [--month YYYY-MM] [--json] [--data <경로>]` 한 줄. 데이터 파일을 읽기 전에 낸다.
- `--month` 없음 → `today()`의 달(`GAGYEBU_TODAY` 따름, 틀린 `GAGYEBU_TODAY`는 기존처럼 종료 2).
- 그 달(`date`의 앞 7자가 같은 거래)의 `expense`·`income`만 센다. 앞 달 말일·다음 달 1일은 빠진다. `transfer` 등은 어디에도 세지 않는다.
- 표: 첫 줄 `<YYYY>년 <M>월`(앞 0 없음), `수입`·`지출`·`차액` 줄은 `formatWon`(음수 `-1,000원`), 분류 표는 `formatTable`로 금액·비율·건수 오른쪽 맞춤. 금액 내림차순, 같으면 이름 순. 비율은 구분 합 대비 % 소수 첫째 자리 사사오입. 수입 표는 수입이 있을 때만, 지출 표는 지출이 있을 때만.
- 빈 달(수입·지출 거래 0건): 표 출력은 `<YYYY>년 <M>월 거래가 없습니다.` 한 줄, `--json`은 0과 빈 배열 객체. 종료 0.
- `--json`: 키 `month, income, expense, net, expenseByCategory, incomeByCategory`, 항목 키 `category, amount, ratio, count`, `ratio`는 0~1 반올림 전 수, 순서는 표와 같다.
- 데이터 오류(깨진 JSON, 배열 아닌 `transactions`) → 종료 1, `오류: 데이터 파일을 읽을 수 없습니다: …`. 파일을 쓰지 않는다.
- `help` 목록에 `summary` 줄이 들어가고 cli 테스트 기대값이 맞다.
- 문구는 합니다체, 사용자에게 보이는 문구와 커밋 메시지는 한국어.

## 정한 것

- 커밋은 하나: 명령 하나와 그 테스트라 나누면 반쪽짜리 커밋이 된다.
- JSON `ratio`는 반올림하지 않는다: 기계 판독용이라 정밀도를 버릴 이유가 없고, 표시 반올림은 표에서만 한다.
- 비율 반올림은 사사오입, `Math.round(amount * 1000 / total) / 10`: `toFixed`만 쓰면 이진 오차로 `x.x5`가 내려갈 수 있다.
- 표 머리는 `지출 분류`·`수입 분류`로 두어 따로 제목 줄을 두지 않는다. 건수는 숫자만 둔다(`category list`의 `3건`과 달리 머리가 `건수`라 겹치지 않게).
- 지출이 0건이고 수입만 있으면 지출 표는 뺀다: "0원 분류는 보이지 않는다"와 같은 뜻으로 읽었다.
- 빈 달의 `--json`은 안내 문구 대신 0과 빈 배열 객체: 기계 판독 출력은 늘 같은 꼴이어야 한다.
- `--month`는 `YYYY-MM`만 받는다(`list`의 날짜처럼 `이번달` 같은 편의 입력은 요청 밖).
- 이름 순 비교는 코드 포인트(`<`) 순: `localeCompare`는 환경마다 다를 수 있다.
