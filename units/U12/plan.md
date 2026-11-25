# U12 플랜: CSV 가져오기 (`gagyebu import`)

## 지금 상태

- `src/csv.js`: `toCsv(transactions)`만 있다. 머리 줄 `id,date,type,amount,category,account,memo,tags`, 줄 끝 `\r\n`, 태그는 `;`로 잇고, 글 칸(category·account·memo·각 태그)이 `=+-@`로 시작하면 `protectText`가 앞에 `'`를 붙인다. `export --out`은 파일 앞에 BOM을 쓴다.
- `src/input.js`: `parseDate(text, usage, subject)`(오늘·어제·그제, MM-DD, M/D), `parseAmount`(`1만2천`, `12,300원`), `parseTags(values)`(`,`로 나누고 `#` 떼고 1~20자), `parseType`(문구가 `--type은 …`). 모두 `UsageError(message, usage)`를 던진다.
- `src/transaction.js`: `buildTransaction(data, fields, filePath)`가 `data.nextId`로 id를 주고 `requireCategoryIndex`로 등록된 분류를 검사한다(`없는 분류입니다: X (gagyebu category add로 더하세요)`). 계좌는 `'현금'`으로 박혀 있다.
- `src/store.js`: `loadData(options, usage)`, `validateDataOption`, `writeData`(임시 파일 + rename, 한 번 쓰기).
- `src/cli.js` `reportError`: `UsageError` → `오류: …` + 사용법, 종료 2. `DataError` → `오류: …`, 종료 1.
- 명령 등록: `src/commands/<이름>.js`의 `name`·`summary`·`order`·`run`. `export`가 `order = 90`.

## 재사용과 자리

- 데이터 읽기·쓰기: `loadData`, `validateDataOption`, `writeData`(`src/store.js`). 새로 만들지 않는다.
- 옵션 해석: `parseOptions`(`src/options.js`), 인자 오류 `unexpectedArgument`, `UsageError`·`DataError`(`src/errors.js`).
- 값 해석: `parseDate(text, undefined, 'date는')`, `parseAmount`, `parseTags`(`src/input.js`). 줄 오류는 이들이 던진 오류의 `message`만 모은다(usage는 쓰지 않는다).
- 구분: `TYPES`, `TYPE_LABELS`(`src/types.js`)로 `expense`·`income`·`지출`·`수입`을 찾는다. `parseType`은 문구가 `--type은`이라 쓰지 않는다.
- 거래 만들기와 분류 검사: `buildTransaction`(`src/transaction.js`). 계좌를 받도록 넓힌다(없으면 `'현금'`). `add`는 그대로 동작해야 한다.
- 수식 막기의 짝: `protectText`의 역함수 `unprotectText`를 `src/csv.js`에 둔다.
- 새 업무 로직의 자리:
  - CSV 글 → 레코드(따옴표·줄 끝·BOM·빈 줄): `parseCsv(text)` in `src/csv.js`.
  - 레코드 → 칸 이름별 행(머리 줄 해석, 필수 칸 검사, `'` 떼기, 태그 나누기): `readCsvRows(records)` in `src/csv.js`.
  - 행 → 거래 검증·기본값·중복 판정: `importTransactions(data, rows, filePath)` in `src/transaction.js`. 값을 돌려주고 `data`를 바꾸지 않는다.
  - `src/commands/import.js`는 인자 해석, 파일 읽기, 저장, 출력만 한다.
- 테스트 도우미: `runCli`, `tempDir`, `testEnv`, `assertUsageError`, `readJson`, `writeJson`, `transaction`(`test/helpers.js`).

## 요구사항

- 사용법 `사용법: gagyebu import <파일> [--dry-run] [--data <경로>]`.
- 머리 줄로 칸을 찾는다. 필수 `date`, `amount`, `type`, 선택 `category`, `account`, `memo`, `tags`. `id` 칸과 모르는 칸은 무시하고 새 id를 준다. 필수 칸이 없으면 `오류: 필요한 칸이 없습니다: <칸>`, 종료 1.
- RFC 4180 따옴표(`""` 이스케이프, 칸 안의 쉼표·줄바꿈), `\r\n`·`\n` 줄 끝, 앞의 UTF-8 BOM, 빈 줄을 받는다. U11이 붙인 수식 막기용 `'`를 뗀다.
- 값은 CLI와 같은 해석·검증: 날짜·금액 입력 편의, 구분(`expense`·`income`·`지출`·`수입`), 등록된 분류, 태그 규칙. 분류가 비면 `기타`, 계좌가 비면 `현금`.
- 틀린 줄이 하나라도 있으면 아무것도 더하지 않는다. 틀린 줄마다 `<줄 번호>행: <이유>`를 stderr에 쓰고 종료 1. 최대 20줄, 넘으면 `… 외 N행`.
- 날짜·구분·금액·분류·메모가 같은 거래가 이미 있으면 그 줄은 건너뛰고 센다.
- 결과 `<N>건을 더했습니다(중복 <M>건 건너뜀).`, `--dry-run`은 저장하지 않고 `<N>건을 더할 수 있습니다(중복 <M>건).`
- 테스트: U11 내보내기 → 가져오기 왕복, 틀린 줄 모으기와 원자성, 중복, BOM, `지출`·`수입`, dry-run.

## 커밋

### 1. CSV 글을 레코드로 읽고 수식 막기 표시를 뗀다

- 파일: `src/csv.js`, `test/csv.test.js`
- `parseCsv(text)` → `[{ line, cells }]`. `line`은 레코드가 시작하는 물리 줄 번호(머리 줄이 1). 앞의 `﻿` 하나를 뗀다. `\r\n`과 `\n`을 줄 끝으로 받는다(따옴표 안의 줄바꿈은 그대로 값). 아무 글자도 없는 줄은 레코드로 내지 않는다(줄 번호는 센다). 닫히지 않은 따옴표, 닫는 따옴표 뒤에 `,`·줄 끝이 아닌 글자 → `DataError('CSV 형식이 잘못되었습니다: <줄>행: <이유>')`.
- `unprotectText(text)`: `'` 뒤가 `=+-@`로 시작하면 앞의 `'` 하나를 뗀다. 왕복이 정확하도록 `protectText`도 `/^'*[=+\-@]/`이면 `'`를 붙이게 바꾼다(원래 `'=x`인 글이 `''=x`로 나가고 `'=x`로 돌아온다).
- `readCsvRows(records)` → `[{ line, fields }]`. 첫 레코드가 머리 줄(칸 이름 앞뒤 공백 무시). `date`·`amount`·`type` 중 없는 칸이 있으면 `DataError('필요한 칸이 없습니다: <칸>[, <칸>…]')`(레코드가 없으면 셋 다 없음). `fields`는 아는 칸만(`id`·모르는 칸 버림), 칸 수가 머리 줄과 다르면 `fields` 대신 `error: '칸 수가 머리 줄과 다릅니다(<n>개, 머리 줄 <m>개)'`. category·account·memo는 `unprotectText`, tags는 비었으면 `[]`, 아니면 `;`로 나눠 각각 `unprotectText`.
- 테스트: `""` 이스케이프와 칸 안 쉼표·`\r\n`·`\n`, `\n`만 쓴 파일, BOM 떼기, 빈 줄 건너뛰고 다음 레코드 줄 번호가 맞음, 따옴표 안 줄바꿈 뒤 레코드의 줄 번호, 닫히지 않은 따옴표 오류, `unprotectText`/`protectText` 왕복(`=SUM`, `'=x`, `'abc`는 그대로), 필수 칸 없음 문구, `id`·모르는 칸 무시, 칸 수 다름. 기존 `toCsv` 테스트는 통과해야 한다.
- 확인: `npm test`

### 2. CSV 행을 검증해 더할 거래와 중복을 가린다

- 파일: `src/transaction.js`, `test/transaction.test.js`
- `buildTransaction`이 `account`를 받는다(`account = '현금'` 기본). `add`는 바꾸지 않는다.
- `importTransactions(data, rows, filePath)` → `{ added, duplicates, errors }`. 줄마다:
  - `fields.error`가 있으면 그 이유.
  - `date`: `parseDate(값, undefined, 'date는')`. `amount`: `parseAmount`. `type`: `TYPES`의 값이거나 `TYPE_LABELS`의 `지출`·`수입`; 아니면 `type은 expense·income·지출·수입 중 하나여야 합니다: <값>`(`transfer`도 이 오류). category 빈 값 → `기타`, account 빈 값 → `현금`, memo 없으면 `''`. `tags`: `parseTags(parts)`.
  - 분류 검사와 id는 `buildTransaction({ ...data, nextId: data.nextId + added.length }, …)`로. 던진 오류의 `message`를 이유로 쓴다.
  - 줄당 첫 오류 하나만 `{ line, reason }`으로 모은다.
  - 중복: 가져오기 전 `data.transactions`에 `date·type·amount·category·memo`가 같은 거래가 있으면 `duplicates += 1`, 더하지 않는다(같은 파일 안의 같은 줄끼리는 중복으로 보지 않는다).
  - `data`를 바꾸지 않는다.
- 테스트: 정상 줄 → id가 `nextId`부터 늘어남, account 반영과 기본값(기타·현금), `지출`·`수입`, 금액 입력 편의(`1만2천`, `12,300원`; 날짜는 절대 날짜로 충분하다), 없는 분류·틀린 금액·틀린 날짜·`transfer`·틀린 태그가 각각 `{ line, reason }`, 중복 셈, 파일 안 같은 두 줄은 둘 다 더함, `data`가 그대로임. 기존 `buildTransaction` 테스트 통과.
- 확인: `npm test`

### 3. CSV 파일의 거래를 더하는 import 명령을 더한다

- 파일: `src/commands/import.js`(새, `order = 95`, summary `CSV 파일의 거래를 더합니다.`), `test/import.test.js`(새)
- 흐름: `parseOptions(argv, { values: ['data'], flags: ['dry-run', 'help'] })` → `--help` → 파일 인자 없음 `파일이 없습니다`(종료 2), 남는 인자 `unexpectedArgument` → `validateDataOption` → `readFileSync(파일, 'utf8')` 실패 시 `DataError('파일을 읽을 수 없습니다: <파일> (<code>)')` → `readCsvRows(parseCsv(text))` → `loadData` → `importTransactions`.
- 오류가 있으면: stderr 첫 줄 `오류: <K>개 행이 잘못되어 아무것도 더하지 않았습니다`, 이어서 앞 20개 `<줄>행: <이유>`, 21개 이상이면 `… 외 <K-20>행`. 종료 1, stdout 비움, 데이터 파일 쓰지 않음.
- 성공: `--dry-run`이면 쓰지 않고 `<N>건을 더할 수 있습니다(중복 <M>건).` 아니면 `N > 0`일 때만 `transactions`에 붙이고 `nextId += N` 후 `writeData` 한 번, `<N>건을 더했습니다(중복 <M>건 건너뜀).`
- 테스트(`runCli`, 임시 폴더):
  - 왕복: 거래 여러 건(쉼표·따옴표·줄바꿈 메모, `=SUM(A1)` 메모, `'@회사` 같은 태그, 수입·지출, 다른 계좌)을 넣은 데이터에서 `export --out` → 빈 데이터로 `import` → id를 뺀 거래가 같고 id는 1부터 새로 줌. 같은 파일을 다시 가져오면 `0건을 더했습니다(중복 K건 건너뜀).`
  - 틀린 줄 모으기와 원자성: 정상 줄 사이 틀린 줄 2개 → 종료 1, stderr 정확 비교, 데이터 파일 바이트 그대로. 25개 틀린 줄 → 20줄 + `… 외 5행`.
  - 중복: 기존 거래와 같은 줄은 건너뛰고 셈.
  - BOM과 `\n` 줄 끝, `지출`·`수입` 구분, 빈 분류·계좌 → 기본값.
  - 필수 칸 없음 → `오류: 필요한 칸이 없습니다: type`, 종료 1.
  - `--dry-run`: 출력 문구, 데이터 파일 바이트 그대로(없던 파일은 계속 없음).
  - 사용법 오류: 파일 없음·남는 인자·모르는 옵션·`--data ''` → `assertUsageError`. 없는 파일 → 종료 1 `오류: 파일을 읽을 수 없습니다: … (ENOENT)`.
  - `gagyebu help`에 import가 나오는지는 기존 `cli.test.js`가 덮는지 확인하고, 안 덮으면 그대로 둔다.
- 확인: `npm test`, 수동으로 `node bin/gagyebu.js export --out x.csv --data a.json && node bin/gagyebu.js import x.csv --data b.json`

## 점검 항목

- `import`: 모르는 옵션·남는 인자·빠진 파일 인자·`--data ''` → 종료 2, stderr `오류: …`와 사용법 한 줄 `사용법: gagyebu import <파일> [--dry-run] [--data <경로>]`, stdout 비어 있음.
- `import --help` → 사용법 한 줄, 종료 0.
- `import`: 읽을 수 없는 파일, CSV 형식 오류, 필수 칸 없음 → 종료 1, stderr `오류: …` 한 줄, 데이터 파일 그대로.
- `import`: 틀린 줄이 하나라도 있으면 데이터 파일이 바이트까지 그대로이고 `writeData`가 불리지 않는다. 줄 번호는 파일의 물리 줄(머리 줄 1, BOM·빈 줄·따옴표 안 줄바꿈을 반영).
- `import`: 틀린 줄 출력은 최대 20줄 + `… 외 N행`.
- `import`: 성공 시 `writeData` 한 번, 새 id는 `nextId`부터 이어지고 `nextId`가 더한 수만큼 는다. 가져온 파일의 `id` 칸은 결과에 영향이 없다.
- `import --dry-run`: 어떤 경우에도 데이터 파일을 만들거나 바꾸지 않는다.
- 값 해석은 `src/input.js`의 `parseDate`·`parseAmount`·`parseTags`와 `buildTransaction`의 분류 검사를 쓴다. 명령 모듈 안에 날짜·금액·태그·분류 검증을 다시 쓰지 않는다.
- 업무 로직(`parseCsv`, `readCsvRows`, `importTransactions`)은 값을 돌려주고 출력하지 않는다. `import.js`는 인자·파일·출력·저장만 한다.
- `export`: `protectText` 변경 뒤에도 기존 `export`·`csv` 테스트가 통과하고, 내보내기 → 가져오기 왕복이 category·account·memo·tags를 그대로 되살린다.
- `add`: `buildTransaction` 변경 뒤 계좌는 여전히 `현금`.
- 사용자 문구는 합니다체, 테스트는 임시 폴더 데이터만 쓴다. `npm test` 통과.

## 정한 것

- 줄 번호: 레코드가 시작하는 파일의 물리 줄(머리 줄 1). 스프레드시트·편집기에서 찾기 쉬워서.
- 오류 출력 첫 줄에 `오류: <K>개 행이 잘못되어 아무것도 더하지 않았습니다`를 둔다. SPEC의 "오류는 `오류:` 한 줄" 관례를 지키고 요청의 줄별 출력은 그 아래에 둔다.
- 필수 칸 여러 개가 없으면 `, `로 모두 적는다.
- 중복은 가져오기 전 데이터와만 비교한다. 같은 날 같은 커피 두 잔 같은 정당한 반복 줄을 잃지 않고, 같은 파일을 다시 가져오면 모두 건너뛴다.
- 중복 줄도 먼저 검증한다. 틀린 줄은 중복이어도 오류다.
- `transfer` 구분은 받지 않는다(요청은 expense·income·지출·수입만, CLI도 이체를 아직 만들지 않는다).
- 칸 수가 머리 줄과 다른 줄은 그 줄의 오류로 본다(값이 밀린 줄을 조용히 받아들이지 않으려고).
- 수식 막기 `'`는 `'` 뒤가 `=+-@`일 때만 뗀다. 원래 `'`로 시작하던 글이 왕복에서 바뀌지 않도록 `protectText`가 `'…=` 꼴도 막게 한 줄 넓힌다(U11 내보내기 결과는 이 꼴의 글에서만 달라진다).
- 더할 거래가 0건이면 데이터 파일을 쓰지 않는다.
- `order = 95`(export 다음), 칸 이름은 앞뒤 공백만 무시하고 대소문자는 구분한다.
