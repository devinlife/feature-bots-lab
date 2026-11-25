# U17 플랜: 터미널 막대 차트

## 지금 상태

- `src/commands/summary.js`: `summarizeMonth` 결과로 제목·합계 줄, `categoryTable`(지출 분류 표, 예산 칸 포함), `예산 초과:` 줄, 수입 분류 표를 찍는다. 옵션은 `month`, `data`, `json`, `help`.
- `src/commands/report.js`: `summarizeYear` 결과(`months[12]`의 `{ month, income, expense, net, topCategory }`, `total`, `averageExpense`)로 `YYYY년` 제목, 달별 표, `월평균 지출` 줄을 찍는다. 옵션은 `year`, `data`, `json`, `help`.
- `src/format.js`: `formatWon`, `formatMonthName`, `formatPercent(amount, total)`(소수 한 자리, 반올림), `displayWidth`(한글 두 칸), `formatTable(rows, { right })`(칸 맞춤, 줄 끝 공백 제거).
- `src/options.js` `parseOptions`, `src/input.js` 값 파서들(`parseMonth`, `parseYear`, `parseId` …, 잘못되면 `UsageError(문구, usage)`).
- 옵션 충돌 문구 선례: `edit.js` `'--tag와 --clear-tags는 함께 쓸 수 없습니다'`.

## 재사용과 자리

- 막대 그리기: 순수 함수 `renderBars(values, width) → string[]`를 `src/format.js`에 둔다(출력 형식 함수 자리).
- 차트 옵션 해석: 두 명령이 같은 검증(충돌, 폭 범위)을 쓰므로 처음부터 공용 `parseChartOptions(options, usage) → width | null`을 `src/input.js`에 둔다. 명령은 이것만 부른다.
- 줄 맞춤: 새 정렬 코드를 쓰지 말고 `formatTable(rows, { right: [...] })`로 이름·막대·금액·비율 칸을 맞춘다. 이름 칸 폭은 `formatTable` 안의 `displayWidth`가 센다. 막대 문자(`█▏…▉`)는 `displayWidth`에서 한 칸이다.
- 금액 `formatWon`, 비율 `formatPercent(amount, expense)`, 달 이름 `formatMonthName`, 집계 `summarizeMonth`/`summarizeYear`를 그대로 쓴다. 새 집계 함수는 만들지 않는다.
- 테스트: `test/helpers.js`의 `runCli`, `tempDir`, `testEnv`, `writeJson`, `transaction`과 각 테스트 파일의 기존 `fixture`를 쓴다.

## 요구사항 (request.md 완료 조건)

1. `summary --chart`: 지출 분류마다 `<분류> <막대> <금액>원 <비율>%` 줄. 막대는 `█`와 `▏▎▍▌▋▊▉`, 가장 큰 값이 폭 전체.
2. `report --chart`: 달마다 지출 막대.
3. 폭 기본 40, `--width <10~120>`. 범위 밖은 사용법 오류. 이름 칸은 한글 폭 계산으로 맞춤.
4. 0원은 빈 막대, 0보다 크면 최소 `▏`.
5. 색 없음(`NO_COLOR`·TTY 여부와 무관하게 같은 출력).
6. `--chart`와 `--json` 같이 쓰면 사용법 오류.
7. 막대 그리기는 순수 함수(값 배열, 폭 → 문자열 배열)로 단위 테스트.
8. 테스트: 비율과 반올림, 최소 조각, 폭 옵션, 한글 이름 맞춤, 옵션 충돌.

## 커밋

### 1. 막대 그리기와 차트 옵션 해석 공용 함수를 더한다

- `src/format.js`: `renderBars(values, width)`.
  - `max = Math.max(...values)`. 각 값의 8분의 1 조각 수 `eighths = max === 0 ? 0 : Math.round(value * width * 8 / max)`; `value > 0 && eighths === 0`이면 1.
  - 문자열 = `'█'.repeat(Math.floor(eighths / 8))` + `['', '▏', '▎', '▍', '▌', '▋', '▊', '▉'][eighths % 8]`. 0이면 `''`.
  - 덧칠 공백은 넣지 않는다(칸 맞춤은 `formatTable` 몫). 빈 배열 → 빈 배열.
- `src/input.js`: `parseChartOptions(options, usage)`.
  - `options.chart`가 없고 `options.width`도 없으면 `null`.
  - `options.width`만 있으면 `UsageError('--width는 --chart와 함께 써야 합니다', usage)`.
  - `chart && json` → `UsageError('--chart와 --json은 함께 쓸 수 없습니다', usage)`.
  - `width`가 `/^[0-9]+$/`이고 10~120이 아니면 `UsageError('--width는 10에서 120 사이의 정수여야 합니다: <값>', usage)`. 없으면 40.
- 테스트:
  - `test/format.test.js`: 최댓값이 정확히 `width`칸 `█`; 절반 값 반올림(예: `[8, 3]`, 폭 10 → 3×10×8/8 = 30 조각 = `███▊`); 반올림 경계(올림·내림 각 한 경우); 0 → `''`; 아주 작은 양수 → `'▏'`; 모두 0 → 모두 `''`; 결과 길이 = 입력 길이.
  - `test/input.test.js`: 기본 40, `--width 10`·`120` 통과, `9`·`121`·`abc`·`10.5`·`''` 거부, `--chart`+`--json` 거부, `--width`만 거부, 둘 다 없으면 `null`.
- 확인: `npm test`.

### 2. 월 요약 summary에 --chart를 더한다

- `src/commands/summary.js`:
  - `parseOptions`에 `values: [..., 'width']`, `flags: [..., 'chart']`. 인자 검사 뒤, `loadData` 전에 `parseChartOptions`(사용법 오류는 데이터를 읽기 전에).
  - `USAGE = '사용법: gagyebu summary [--month YYYY-MM] [--json | --chart [--width <10~120>]] [--data <경로>]'`.
  - chart일 때 지출 분류 표 **대신** 차트: `formatTable(rows, { right: [2, 3] })`, 행은 `[category, bar, formatWon(amount), formatPercent(amount, expense)]`, 제목 행 없음. 제목·수입·지출·차액 줄, `예산 초과:` 줄, 수입 분류 표는 그대로 둔다.
- `test/summary.test.js`: `usage` 상수 갱신; 차트 줄 전체 문자열 비교(분류·막대·금액·비율), 가장 큰 분류가 `█`×40; `--width 20`이면 `█`×20; 한글/영문 섞인 분류 이름에서 막대 시작 위치(`displayWidth`)가 같음; `NO_COLOR=1`과 없을 때 같은 출력이고 `\x1b` 없음; `--chart --json`, `--width 9`, `--width 121`, `--width`만 → 종료 2, `오류: …` + 새 사용법 한 줄, stdout 빈 문자열.
- 확인: `npm test`, `node bin/gagyebu.js summary --chart --data <임시>`로 눈으로 한 번.

### 3. 연간 보고 report에 --chart를 더한다

- `src/commands/report.js`: summary와 같은 옵션 처리. `USAGE = '사용법: gagyebu report [--year YYYY] [--json | --chart [--width <10~120>]] [--data <경로>]'`.
  - chart일 때 달별 표 **대신** 12달 모두 `[formatMonthName(month), bar, formatWon(expense)]` 줄(`right: [2]`). 제목 `YYYY년`과 `월평균 지출` 줄은 그대로.
- `test/report-command.test.js`: `usage` 상수 갱신; 지출 0인 달은 빈 막대(줄이 `1월  ` 다음 바로 금액 칸 `0원`), 아주 작은 지출 달은 `▏`, 가장 큰 달은 `█`×40; `1월`과 `10월` 막대 시작 위치 같음; `--chart --json`·`--width` 범위 밖 → 종료 2와 새 사용법.
- 확인: `npm test`.

## 점검 항목

- `renderBars`: 파일·환경·`process`를 읽지 않는 순수 함수, 입력 길이와 같은 배열을 돌려준다. 최댓값은 `█`×width, 0은 `''`, 0보다 큰 값은 최소 `▏`, 어떤 막대도 width칸을 넘지 않는다.
- `parseChartOptions`: `src/input.js` 한 곳에만 있고 두 명령이 그것을 부른다. 명령 안에 폭 범위·충돌 검사 복사가 없다.
- `summary`·`report`: `--chart --json`, `--width` 범위 밖·정수 아님, `--width`만 → 종료 2, stderr `오류: …`와 그 명령 사용법 한 줄, stdout 비어 있음. 이 검사는 데이터 파일을 읽기 전에 한다.
- `summary --chart`: 지출 분류 줄이 `<분류> <막대> <금액>원 <비율>%` 순서, 비율은 `formatPercent(amount, expense)`. 지출 분류 표는 나오지 않고 나머지 출력은 `--chart` 없을 때와 같다.
- `report --chart`: 12달 모두 한 줄씩, 제목과 `월평균 지출` 줄 유지.
- 칸 맞춤은 `formatTable`로 하고, 한글 이름이 섞여도 막대 시작 위치가 같다. 줄 끝 공백 없음.
- 출력에 ANSI 이스케이프(`\x1b`)가 없고 `NO_COLOR`·TTY 여부로 갈리는 코드가 없다.
- `--chart` 없을 때 `summary`·`report` 출력과 `--json` 출력은 바뀌지 않는다(기존 테스트가 사용법 상수 말고는 그대로 통과).
- 새 의존성 없음, `npm test` 통과, 커밋 제목 한국어 "무엇을 한다" 꼴.

## 정한 것

- **표 대신 차트**(아래에 덧붙이지 않음): 같은 금액·비율을 두 번 찍지 않는다. 예산 초과 줄과 수입 표는 남긴다.
- **반올림**: 8분의 1 조각 단위로 `Math.round`. 최댓값이 정확히 폭 전체가 되고 단위 테스트로 고정하기 쉽다.
- **`--width`만 쓰면 사용법 오류**: 효과 없는 옵션을 조용히 받지 않는다.
- **report 차트는 지출만, 비율 없음**: 요청이 "달마다 지출 막대"만 말한다. 지출 0인 달도 빈 막대로 12달을 모두 보인다(달 사이 비교가 목적).
- **차트 줄에 제목 행 없음**: 요청한 줄 꼴 `<분류> <막대> <금액>원 <비율>%`를 그대로 따른다.
- **공용 자리**: `renderBars`는 `format.js`, `parseChartOptions`는 `input.js`. 새 모듈을 만들지 않는다.
