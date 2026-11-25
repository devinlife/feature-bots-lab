# U09 예산 — 구현 플랜

## 지금 상태

- `src/store.js`: `readData`가 없는 파일이면 기본 데이터(`version` 2, `categories`)를, 버전 1이면 `migrateVersionOne`으로 올려 돌려준다. 버전 2는 `categories`를 검사한다(`readError(filePath, 'categories가 올바르지 않습니다')`). `budgets`는 아직 없다.
- `src/commands/category.js`: `list|add|rm`, `parseName`(앞뒤 공백 제거, 1~20자), `rm`은 없는 분류 → `DataError('없는 분류입니다: …')`, 거래가 쓰면 `DataError('<n>건의 거래가 쓰는 분류입니다: …')`.
- `src/commands/summary.js`: `categoryBreakdown`(금액 0 빼고 금액 내림차순, 이름 오름차순), `categoryTable`(열: 분류·금액·비율·건수, 비율은 소수 첫째 자리), `--json`은 `{ month, income, expense, net, expenseByCategory, incomeByCategory }`.
- 도우미: `parseAmount`·`today`(`src/input.js`, `GAGYEBU_TODAY`로 고정), `parseOptions`(`src/options.js`), `formatWon`·`formatTable`(`src/format.js`), `findCategoryIndex`(`src/category.js`), `DataError`·`UsageError`(`src/errors.js`).
- `src/cli.js`의 `commands`에 등록한 순서대로 `help`가 명령 목록을 보인다. `test/cli.test.js:21`이 그 목록 전체를 비교한다.

## 요구사항(완료 조건)

1. 데이터에 `budgets`(`{ "<지출 분류>": <월 금액> }`). 없으면 빈 객체로 본다. 스키마 버전은 그대로 2.
2. `budget set <분류> <금액>`: 등록된 지출 분류만, 금액은 `parseAmount`. 출력 `설정했습니다: <분류> 월 <금액>원`.
3. `budget list [--json]`: 분류, 예산, 이번 달 사용액, 사용률(%), 남은 금액. 사용률 높은 순.
4. `budget rm <분류>`: 예산이 없으면 종료 1.
5. `summary` 지출 분류 표: 예산 있는 분류에 `예산 <금액>원 (<사용률>%)`, 100% 넘으면 `초과 <금액>원`. 표 아래 초과 분류가 있으면 `예산 초과: <분류>, …` 한 줄. `--json`의 지출 분류마다 `budget`(없으면 null), `over`(없으면 0).
6. `category rm`은 예산이 걸린 분류를 거부한다: `오류: 예산이 있는 분류입니다: <이름>`.
7. 테스트: 설정·목록·삭제, 요약 표시와 JSON, 초과 경계(정확히 100%는 초과 아님), 분류 삭제 거부.

범위 밖: 수입 예산, 기간별 예산.

## 커밋

### 1. 데이터에 분류별 월 예산(budgets)을 둔다

- 파일: `src/store.js`, `test/store.test.js`
- 내용: `readData`가 돌려주는 데이터에 `budgets`가 없으면 `{}`를 넣는다(없는 파일의 기본 데이터, 버전 1 이전, 버전 2 모두). 있으면 평범한 객체이고 값이 모두 양의 안전 정수인지 검사하고, 아니면 `readError(filePath, 'budgets가 올바르지 않습니다')`. `CURRENT_VERSION`은 2 그대로.
- 테스트: 없는 파일·버전 1·`budgets` 없는 버전 2 파일 → `budgets`가 `{}`; `budgets`가 배열·null·값이 0/음수/소수/문자열 → DataError 메시지 확인; 정상 `budgets`는 그대로 읽힌다. 읽기만으로 파일이 바뀌지 않는다.
- 확인: `npm test`

### 2. budget 명령으로 지출 분류의 월 예산을 정하고 보고 지운다

- 파일: `src/commands/budget.js`(새로), `src/cli.js`(`summary` 다음에 `budget` 등록), `src/commands/category.js`(rm 거부), `test/budget.test.js`(새로), `test/category.test.js`, `test/cli.test.js`(help 목록에 `budget` 줄)
- 내용:
  - `summary` 문구: `분류별 월 예산을 정하고 사용률을 보여 줍니다.`
  - 사용법: `사용법: gagyebu budget set|list|rm [인자] [--옵션 값]`, 하위 명령별
    - `사용법: gagyebu budget set <분류> <금액> [--data <경로>]`
    - `사용법: gagyebu budget list [--json] [--data <경로>]`
    - `사용법: gagyebu budget rm <분류> [--data <경로>]`
  - `budget --help`는 하위 명령 사용법 세 줄, `budget <하위> --help`는 그 한 줄(category와 같은 꼴).
  - 분류 이름은 category의 `parseName`과 같은 규칙(앞뒤 공백 제거). 중복을 피하려면 `parseName`을 `src/category.js`로 옮겨 함께 쓴다.
  - `set`: 인자 정확히 2개. 금액 해석 실패 → 사용법 오류 `금액은 양의 정수여야 합니다: <입력>`. 등록된 지출 분류가 아니면 DataError `없는 분류입니다: <분류>` (종료 1). 이미 있으면 덮어쓴다. 쓰고 `설정했습니다: <분류> 월 <formatWon(금액)>` 출력.
  - `list`: 인자 없음. 이번 달 = `today().slice(0, 7)`. 예산마다 그 달 `expense` 거래 중 같은 분류 합계(`spent`). 정렬: 사용률(`spent / budget`) 내림차순, 같으면 분류 이름 오름차순. 남은 금액 = `budget - spent`(초과면 음수).
    - 표: 헤더 `분류 예산 사용 사용률 남음`, 금액은 `formatWon`, 사용률은 `(spent*1000/budget 반올림)/10`을 `toFixed(1)` + `%`(summary 비율과 같은 계산), 숫자 열 오른쪽 맞춤.
    - 예산이 하나도 없으면 `설정한 예산이 없습니다.`
    - `--json`: `{ month, budgets: [{ category, budget, spent, ratio, remaining }] }`(`ratio`는 0~ 비율 소수, summary JSON의 `ratio`와 같은 뜻). 예산 없으면 `budgets: []`.
  - `rm`: 인자 정확히 1개. 예산이 없으면 DataError `예산이 없는 분류입니다: <분류>`(종료 1, 파일 보존). 있으면 지우고 `예산을 지웠습니다: <분류>`.
  - `category rm`: 지출 분류에 예산이 있으면 DataError `예산이 있는 분류입니다: <이름>`(파일 보존). 검사 순서는 없는 분류 → 거래 사용 → 예산. 수입 분류 rm은 영향 없음.
- 테스트(`test/budget.test.js`, 임시 폴더, `GAGYEBU_TODAY` 고정):
  - set: `1만2천`·`30,000원` 해석, 덮어쓰기, 출력 줄, 파일의 `budgets` 확인. 없는 분류·수입 분류(`급여`) → 종료 1 파일 보존. 잘못된 금액·인자 수·모르는 옵션 → 종료 2와 사용법 한 줄.
  - list: 이번 달 지출만 합산(지난달·수입·이체 제외), 사용률 순 정렬과 동률 이름순, 초과 시 음수 남은 금액, 빈 예산 안내, `--json` 전체 비교, 인자 있으면 종료 2.
  - rm: 지우기, 없는 예산 → 종료 1 파일 보존.
  - 하위 명령 없음·모르는 하위 명령 → 종료 2. `--help` 출력.
  - `test/category.test.js`: 예산 걸린 지출 분류 rm → 종료 1, `오류: 예산이 있는 분류입니다: 식비`, 파일 보존. 예산 지운 뒤에는 rm 성공.
- 확인: `npm test`, `node bin/gagyebu.js help`에 `budget` 줄.

### 3. summary가 지출 분류의 예산 사용률과 초과를 보인다

- 파일: `src/commands/summary.js`, `test/summary.test.js`
- 내용:
  - `readData`에서 `budgets`도 받는다. 지출 분류 항목마다 `budget = budgets[category] ?? null`, `over = budget !== null && amount > budget ? amount - budget : 0`. 초과 판정은 정수 비교(`amount > budget`)로, 반올림한 퍼센트로 하지 않는다.
  - 표: 지출 분류 표에만 다섯째 열을 더한다. 예산 있으면 `예산 <formatWon(budget)> (<사용률>%)`, 초과면 그 뒤에 ` 초과 <formatWon(over)>`. 예산 없으면 빈 칸(`formatTable`의 `trimEnd`로 줄 끝 공백 없음). 헤더 칸은 빈 문자열. 사용률 계산은 list와 같다. 수입 분류 표는 그대로.
  - 지출 분류 표 바로 아래(수입 분류 표 전) 초과 분류가 있으면 `예산 초과: 식비, 교통`(표 순서). 없으면 줄 없음.
  - `--json`: `expenseByCategory` 항목에 `budget`, `over`를 더한다. `incomeByCategory`는 그대로.
  - 그 달에 쓴 돈이 없는 예산 분류는 표에 나오지 않는다(기존대로 금액 0 제외).
- 테스트: 기존 JSON 기대값에 `budget: null, over: 0` 반영. 예산 있는 파일로 표 출력 전체 비교(예산 미만·정확히 100%·초과 분류 섞기, 초과 줄 확인). 정확히 100%는 `(100.0%)`이고 `초과` 없음·`예산 초과` 줄에 없음. JSON의 `budget`·`over` 확인. 예산 없는 데이터는 표 모양이 이전과 같다.
- 확인: `npm test`

## 점검 항목

- `readData`: `budgets` 없음 → `{}`; 잘못된 `budgets` → 종료 1, `오류: 데이터 파일을 읽을 수 없습니다: <경로> (budgets가 올바르지 않습니다)`. `version`은 2 그대로.
- `budget set`: 인자 수가 2가 아님·모르는 옵션·잘못된 금액·빈 `--data` → 종료 2, stderr `오류: …`와 set 사용법 한 줄. 지출 분류가 아님 → 종료 1, 파일 그대로. 성공 → stdout `설정했습니다: 식비 월 12,000원`.
- `budget list`: 인자가 있으면 종료 2. 이번 달은 `GAGYEBU_TODAY`를 따른다. 사용률 내림차순(동률 이름순). 남은 금액은 초과 시 음수. `--json` 있음. 표는 칸 맞춤, 금액 `n,nnn원`.
- `budget rm`: 예산 없음 → 종료 1, `오류: 예산이 없는 분류입니다: <분류>`, 파일 그대로.
- `budget`: 하위 명령 없음·모름 → 종료 2와 `사용법: gagyebu budget set|list|rm …`. `--help`, `<하위> --help` → 종료 0.
- `summary`: 예산 있는 분류에 `예산 <금액>원 (<사용률>%)`; `amount > budget`일 때만 `초과 <금액>원`과 `예산 초과:` 줄. 정확히 100%는 초과 아님. `--json` 지출 항목에 `budget`(null)·`over`(0). 수입 표·JSON은 그대로.
- `category rm`: 예산 걸린 지출 분류 → 종료 1, `오류: 예산이 있는 분류입니다: <이름>`, 파일 그대로.
- `help` 목록에 `budget` 줄이 `summary` 다음에 있다.
- 모든 문구 합니다체, 오류는 stderr 한 줄. 쓰기는 `writeData`(임시 파일 후 rename)만 쓴다. 테스트는 임시 폴더만 쓴다.

## 정한 것

- `budgets` 기본값을 `readData`에서 채운다: 모든 명령이 같은 모양을 보고, 스키마 버전을 올리지 않는다는 요청에 맞는다.
- `budget set`의 없는 분류는 종료 1(`없는 분류입니다`): 값 자체가 아니라 데이터 상태에 달린 오류이고, `add`·`category rm`과 같다.
- `budget list`의 "이번 달"은 `today()`의 달로만 본다. `--month`는 요청에 없어 넣지 않는다.
- 사용률 표기는 summary 비율과 같은 소수 첫째 자리 퍼센트. 초과 여부는 반올림 전 정수 비교로 정한다(경계 오판 방지).
- 남은 금액은 초과면 음수로 둔다(목록에서 초과가 보이게).
- summary 표의 예산 정보는 별도 열 하나에 넣는다(칸 맞춤 유지, 예산 없는 행은 빈 칸).
- `category rm` 검사 순서: 없는 분류 → 거래 사용 → 예산.
