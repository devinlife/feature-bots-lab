# U11 CSV 내보내기 — 구현 플랜

## 지금 상태

- `src/commands/list.js` `showTransactions(argv, usage, prepareMatch)`: 옵션 파싱 → `--from`·`--to`를 `parseDate`로 해석·검증(문구 `--from은 YYYY-MM-DD·MM-DD·M/D·오늘·어제·그제 중 하나의 있는 날이어야 합니다: …`, `--from이 --to보다 늦습니다: …`) → `readData` → `transactions` 배열 검사 → 필터 → 날짜·id 정렬 → 출력. 기간 검증과 정렬이 이 함수 안에 묶여 있어 다른 명령이 다시 쓸 수 없다.
- `src/options.js` `parseOptions(argv, { values, flags, repeatable })`, `src/errors.js` `UsageError(message, usage)`(종료 2)·`DataError`(종료 1), `src/cli.js` `reportError`가 `오류: …`를 찍는다.
- `src/store.js` `resolveDataPath`, `readData`(파일이 없으면 빈 데이터, v1은 올려 읽음). v1 거래는 `tags`가 없을 수 있다. `account`는 지금 늘 `현금`.
- `src/cli.js` `commands` 객체 순서가 `help` 목록 순서다(`test/cli.test.js`가 목록 전체를 비교한다).
- 테스트는 `spawnSync(process.execPath, [binPath, …])`로 실행 파일을 임시 폴더 데이터로 돌린다(`test/list.test.js`의 `fixture` 꼴).

## 요구사항

- 사용법: `gagyebu export [--out <파일>] [--from <날짜>] [--to <날짜>] [--data <경로>]`. `--out`이 없으면 stdout. `--from`·`--to`는 `list`와 같은 해석과 검증.
- 머리 줄 `id,date,type,amount,category,account,memo,tags`. `type`은 저장값 그대로, `tags`는 `;`로 잇는다. 날짜순·id순.
- RFC 4180: 쉼표·큰따옴표·줄바꿈이 든 값은 큰따옴표로 감싸고 안의 큰따옴표는 두 번 쓴다. 줄 끝은 `\r\n`.
- `--out` 파일은 UTF-8 BOM으로 시작한다(stdout에는 BOM을 쓰지 않는다). 이미 있는 파일이면 `--force` 없이는 `오류: 이미 있는 파일입니다: <경로>`(종료 1).
- `--out`에 쓰면 stdout에 `<N>건을 내보냈습니다: <경로>` 한 줄.
- 수식 주입 막기: `=`, `+`, `-`, `@`로 시작하는 메모·분류·태그 값은 앞에 `'`를 붙인다(금액 칸은 해당 없음).
- 테스트: 따옴표·쉼표·줄바꿈 값, BOM 유무, 덮어쓰기 거부와 `--force`, 기간 필터, 수식 주입 막기.
- 범위 밖: 가져오기, 다른 형식.

## 커밋

### 1. 거래를 CSV 글로 바꾸는 함수를 더한다

- 파일: `src/csv.js`(새), `test/csv.test.js`(새)
- 변경: `export function toCsv(transactions)` — 머리 줄과 거래마다 한 줄, 각 줄 끝 `\r\n`(마지막 줄 포함). 칸 순서 `id,date,type,amount,category,account,memo,tags`. `id`·`amount`는 `String(…)`, `type`은 저장값 그대로, 빠진 글 칸(`account`·`memo` 등)은 `''`, `tags`는 배열이 아니면 `[]`로 보고 `;`로 잇는다. 글 칸(`category`·`account`·`memo`, 태그 하나하나)은 먼저 수식 막기(`/^[=+\-@]/`이면 앞에 `'`) → 그다음 칸 전체에 RFC 4180 따옴표(`/[",\r\n]/`가 있으면 `"`로 감싸고 안의 `"`는 `""`). 정렬·필터는 하지 않는다(받은 순서 그대로).
- 테스트(단위):
  - 머리 줄만: `toCsv([])` → `'id,date,type,amount,category,account,memo,tags\r\n'`.
  - 보통 거래 한 줄의 정확한 바이트, `type: 'transfer'`가 그대로, `tags: ['회식','법인']` → `회식;법인`, `tags` 없는 v1 거래 → 빈 칸.
  - 쉼표(`a,b` → `"a,b"`), 큰따옴표(`그는 "좋다"` → `"그는 ""좋다"""`), 줄바꿈(`\n`, `\r\n` 든 메모 → 감쌈, 안의 줄바꿈은 그대로).
  - 수식 막기: 메모 `=SUM(A1)` → `'=SUM(A1)`, 분류 `+1`, 메모 `-3`, 태그 `@x` → `'@x`(다른 태그는 그대로), `'=a,b`처럼 막기와 따옴표가 겹치면 `"'=a,b"`. 중간에 든 `=`(`a=b`)는 그대로. 금액 칸은 숫자 그대로.
- 확인: `npm test`

### 2. export 명령으로 거래를 CSV로 내보낸다

- 파일: `src/commands/list.js`, `src/commands/export.js`(새), `src/cli.js`, `test/export.test.js`(새), `test/cli.test.js`
- 변경:
  - `list.js`: 기간 해석·검증을 `export function parsePeriod(options, usage)` → `{ from, to }`로, 거래 읽기·검사·정렬을 `export function loadTransactions(filePath)`(배열 검사 후 날짜·id 순으로 정렬한 사본)로 뺀다. `showTransactions`는 이 둘을 부른다. `list`·`search` 동작과 문구는 그대로.
  - `export.js`: `summary = '거래를 CSV로 내보냅니다.'`. USAGE `사용법: gagyebu export [--out <파일>] [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--force] [--data <경로>]`. 옵션 `values: ['out','from','to','data']`, `flags: ['force','help']`. 남는 인자 → `예상하지 않은 인자 …`, `--out ''` → `--out 값이 비었습니다`, `--data ''` → `--data 값이 비었습니다`, `--force`만 있고 `--out` 없음 → `--force는 --out과 함께 써야 합니다`(모두 사용법 오류). 기간으로 거른 뒤 `toCsv`.
    - `--out` 없음: `process.stdout.write(csv)`(BOM 없음, 끝에 줄을 더 붙이지 않는다).
    - `--out` 있음: `writeFileSync(out, '﻿' + csv, { flag: force ? 'w' : 'wx' })`. `EEXIST` → `DataError('이미 있는 파일입니다: <out>')`, 다른 쓰기 실패 → `DataError('파일을 쓸 수 없습니다: <out> (<code>)')`. 성공하면 `console.log('<N>건을 내보냈습니다: <out>')`.
  - `cli.js`: `commands`에서 `summary` 다음에 `export`.
- 테스트(실행 파일로, 임시 폴더):
  - stdout: 머리 줄과 거래가 날짜·id 순, 줄 끝 `\r\n`, 첫 바이트가 BOM이 아니다, stderr 비어 있음, 종료 0. 거래 없음(데이터 파일 없음) → 머리 줄만.
  - 따옴표·쉼표·줄바꿈 든 메모가 RFC 4180대로 나온다(통합 1건이면 충분, 세부는 커밋 1 단위 테스트).
  - 수식 막기: `=`로 시작하는 메모 거래가 `'=`로 나온다.
  - 기간: `--from`·`--to`로 거른다, `--from 2/3`처럼 `list`와 같은 해석(`GAGYEBU_TODAY` 고정), 잘못된 날짜·`--from`>`--to` → 종료 2, stderr `오류: …`와 export 사용법 한 줄.
  - `--out`: 파일이 `EF BB BF`로 시작하고 나머지는 stdout 판과 같은 바이트, stdout은 `<N>건을 내보냈습니다: <경로>\n` 한 줄.
  - 덮어쓰기: 있는 파일에 `--force` 없이 → 종료 1, stderr `오류: 이미 있는 파일입니다: <경로>\n`, 파일 내용 그대로. `--force` → 덮어쓴다, 종료 0.
  - 사용법 오류: 모르는 옵션, 남는 인자, `--out ''`, `--out` 값 없음, `--force`만 → 종료 2와 export 사용법. `--help` → 사용법 한 줄, 종료 0.
  - 데이터 파일은 바뀌지 않는다(바이트 비교).
  - `cli.test.js` help 목록 기대값에 `  export    거래를 CSV로 내보냅니다.` 줄을 `summary` 다음에 추가.
- 확인: `npm test`, `gagyebu export --data <임시>`, `gagyebu export --out /tmp/x.csv --data <임시>` 후 `xxd /tmp/x.csv | head -1`

## 점검 항목

- `toCsv`: 머리 줄이 정확히 `id,date,type,amount,category,account,memo,tags`, 모든 줄(마지막 포함) 끝이 `\r\n`, `tags`는 `;`로 이음, `type`은 저장값 그대로(`transfer`도).
- RFC 4180: `"`·`,`·`\r`·`\n`이 든 칸만 `"`로 감싸고 안의 `"`는 `""`. 그 밖의 칸은 감싸지 않는다.
- 수식 막기: `=`·`+`·`-`·`@`로 시작하는 `category`·`account`·`memo`·각 태그에 `'`를 앞에 붙이고, 그 뒤에 따옴표 처리를 한다. `id`·`date`·`type`·`amount`는 손대지 않는다.
- `export`(stdout): BOM 없음, 확인 줄 없음, CSV 외 글 없음.
- `export --out`: 파일은 BOM(`﻿`)+CSV, stdout은 `<N>건을 내보냈습니다: <경로>` 한 줄(N은 기간으로 거른 건수). 있는 파일 + `--force` 없음 → 종료 1, stderr `오류: 이미 있는 파일입니다: <경로>` 한 줄, 파일 안 바뀜. 쓰기 실패 → 종료 1, `오류: 파일을 쓸 수 없습니다: …`.
- `export` 사용법 오류(모르는 옵션·남는 인자·빈 `--out`/`--data`·값 없는 옵션·잘못된 날짜·`--from`>`--to`·`--out` 없는 `--force`) → 종료 2, stderr `오류: …`와 export 사용법 한 줄, 파일을 만들지 않는다.
- `--from`·`--to` 해석·검증·문구는 `list`와 같은 함수(`parsePeriod`)에서 나온다. 정렬은 날짜순·같은 날 id순으로 `list`와 같은 함수.
- `list`·`search`의 출력·문구·종료 코드는 리팩터링 뒤에도 바이트 단위로 같다(기존 테스트 그대로 통과).
- 데이터 파일은 읽기만 한다. `help` 목록에 `export`가 `summary` 다음에 나온다.
- 사용자 문구는 합니다체. 새 의존성 없음. `npm test` 통과.

## 정한 것

- 수식 막기를 `account`에도 건다. 지금은 늘 `현금`이지만 계좌 단위에서 사용자 글이 되고, 같은 글 칸 처리라 코드가 늘지 않는다. 탭·`\r`로 시작하는 값까지 막는 확장은 요청 밖이라 넣지 않는다.
- 태그는 하나하나 막은 뒤 `;`로 잇는다(가져오기 단위에서 태그마다 같은 규칙으로 되돌리기 쉽다).
- `--out` 쓰기는 원자적 쓰기(임시 파일+rename) 대신 `writeFileSync`의 `wx`/`w` 플래그를 쓴다. 내보낸 파일은 데이터 원본이 아니고, `wx`가 "이미 있는 파일" 검사와 쓰기를 한 번에 해 경쟁이 없다.
- 메시지의 `<경로>`는 사용자가 준 `--out` 값 그대로 보인다.
- `--out` 없이 `--force`를 주면 사용법 오류로 본다(뜻 없는 옵션을 조용히 넘기지 않는다).
- `--from`·`--to` 외의 `list` 필터(`--type`·`--category`·`--tag`·`--json`)는 받지 않는다. 요청 사용법에 없다.
- 거래가 0건이어도 머리 줄은 쓴다(`--out`이면 `0건을 내보냈습니다: …`).
- 태그 안의 `;`는 지금 태그 규칙상 막지 않아 이음표와 겹칠 수 있다. 가져오기 단위의 일로 남긴다.
