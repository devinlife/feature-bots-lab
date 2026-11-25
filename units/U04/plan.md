# U04 거래 목록 — 구현 플랜

프로젝트: `/Users/watson/dev-workspace/gagyebu` (main, 기준 커밋 `339dfeb`)

## 지금 상태

- `src/cli.js`: `commands = { help, add }`(삽입 순서가 help 목록 순서). 명령은 `UsageError(message, usage)`(종료 2, stderr `오류: …` + 사용법 한 줄)·`DataError`(종료 1)를 던지기만 하면 `reportError`가 처리한다.
- `src/options.js` `parseOptions(argv, { values, flags })` → `{ args, options, error }`. 오류 문구 `--x 값이 없다`, `--x은 값을 받지 않는다`(해라체).
- `src/store.js`: `resolveDataPath(options.data)`, `readData(path)`(없으면 `{ version: 1, nextId: 1, transactions: [] }`이고 파일을 만들지 않는다).
- `src/commands/add.js`: `isValidDate(value)`(형식 + 실제 날짜, 모듈 안 함수), `transactions`가 배열이 아니면 던지는 `DataError` 문구, 해라체 오류 문구 7개와 `summary`.
- `src/format.js`: `formatWon(amount)`만 있다. 표시 폭 계산은 아직 없다. `src/commands/help.js`의 `summary`도 해라체.
- 테스트: `test/add.test.js`의 `fixture(t)`(임시 폴더, `GAGYEBU_DATA`를 임시 경로로 덮음, `spawnSync`로 bin 실행)와 `assertUsageError`. `test/cli.test.js:21`에 help 기대 출력이 문자열로 박혀 있다.

## 요구사항 (request.md 완료 조건)

1. 사용법: `gagyebu list [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--type expense|income] [--category <분류>] [--json] [--data <경로>]`
2. 날짜 오름차순, 같은 날은 id 오름차순.
3. `--from`·`--to`는 그날을 포함한다. 날짜 형식이 틀리거나 `--from`이 `--to`보다 늦으면 사용법 오류(종료 2).
4. 표: 머리 `번호 날짜 구분 금액 분류 메모`, 금액은 오른쪽 맞춤 쉼표와 `원`, 구분은 `지출`·`수입`. 한글은 두 칸 폭으로 세어 칸을 맞춘다(폭 계산 함수는 따로 둔다). 표 아래에 `<N>건, 수입 <합>원, 지출 <합>원` 한 줄.
5. 거래가 없으면 `거래가 없습니다.` 한 줄, 종료 0.
6. `--json`: 거래 객체 배열을 그대로(필터·정렬 적용) 쓴다.
7. `help`에 `list`가 보인다.
8. 테스트: 필터 조합, 정렬, 표의 칸 맞춤(한글 포함), 빈 목록, JSON 출력, 오류 종료 코드.
9. 문구 관례: 사용자에게 보이는 문구(오류, 확인 줄, 안내)는 합니다체. `docs/SPEC.md` CLI 관례에 한 줄을 더하고, 지금까지의 `…한다`·`…이다` 꼴 문구를 합니다체로 고친다(테스트도 함께).

범위 밖: 날짜 입력 편의(`오늘`·`MM-DD`), 검색·태그, `--account`, `transfer` 거래 표시.

## 커밋

### 1. 사용자에게 보이는 문구를 합니다체로 바꾼다

- 파일: `docs/SPEC.md`, `src/options.js`, `src/commands/add.js`, `src/commands/help.js`, `test/options.test.js`, `test/cli.test.js`, (해당하면) `test/add.test.js`
- `docs/SPEC.md` `## CLI 관례`에 한 줄: `- 사용자에게 보이는 문구(오류, 확인 줄, 안내)는 합니다체로 쓴다(예: \`…여야 합니다\`, \`…없습니다\`).`
- 바꿀 문구(전부):
  - `options.js`: `--${name} 값이 없다` → `--${name} 값이 없습니다`, `--${name}은 값을 받지 않는다` → `--${name}은 값을 받지 않습니다`
  - `add.js`: `금액이 없다` → `금액이 없습니다`, `금액은 양의 정수여야 한다: …` → `…여야 합니다: …`, `--type은 expense 또는 income이어야 한다: …` → `…이어야 합니다: …`, `날짜는 YYYY-MM-DD 형식의 있는 날이어야 한다: …` → `…이어야 합니다: …`, `--category 값이 비었다`·`--data 값이 비었다` → `…값이 비었습니다`, `summary` `거래 하나를 더한다.` → `거래 하나를 더합니다.`
  - `help.js`: `summary` `사용법과 명령 목록을 보여 준다.` → `사용법과 명령 목록을 보여 줍니다.`
  - 이미 합니다체인 것(`추가했습니다`, `데이터 파일을 읽을 수 없습니다`, `알 수 없는 명령`, `사용법은 … 보세요.`)은 그대로.
- 테스트: `options.test.js:38,39,43`, `cli.test.js:21,52`의 기대 문자열을 새 문구로. `test/add.test.js`에 오류 문구를 그대로 비교하는 곳이 있으면 함께 고친다. 테스트 이름(`test('…한다')`)은 사용자에게 보이지 않으니 그대로 둔다.
- 확인: `npm test`; `grep -rnE "(없다|않는다|한다|이다|비었다|준다)[\`'.:]" src`가 아무것도 내지 않는다.

### 2. 한글을 두 칸으로 세는 표시 폭 함수와 표 형식 함수를 더한다

- 파일: `src/format.js`, `test/format.test.js`
- `export function displayWidth(text)`: 코드 포인트마다(`for…of`) 넓은 글자면 2, 아니면 1을 더한다. 넓은 글자 범위: `U+1100–115F`(한글 자모 초성), `U+2E80–A4CF`(CJK·한글 호환 자모 포함, `U+303F` 제외), `U+AC00–D7A3`(한글 음절), `U+F900–FAFF`, `U+FE30–FE4F`, `U+FF00–FF60`, `U+FFE0–FFE6`, `U+20000–3FFFD`. 정규식 하나로 써도 된다.
- `export function formatTable(rows, { right = [] } = {})`: `rows`는 문자열 배열의 배열(첫 줄이 머리). 칸마다 너비 = 그 칸 셀들의 `displayWidth` 최댓값. 칸 사이는 공백 두 칸. `right`에 든 칸 번호는 왼쪽을 공백으로 채우고(오른쪽 맞춤), 나머지는 오른쪽을 채운다. 각 줄 끝 공백은 없앤다(`trimEnd`). 줄들을 `\n`으로 이어 돌려준다(끝 줄바꿈 없음).
- 테스트:
  - `displayWidth`: `''`→0, `'abc'`→3, `'식비'`→4, `'점심 2인'`→8, `'ㄱ'`→2, `'１'`(전각)→2, `'1,000원'`→7.
  - `formatTable([['번호','이름'],['1','가나'],['10','a']], { right: [0] })` → `'번호  이름\n   1  가나\n  10  a'`(한글 머리 폭 4에 맞춰 숫자가 오른쪽 정렬되고, 마지막 칸 끝 공백 없음).
  - 한글·영문이 섞인 칸에서 다음 칸 시작 위치(앞까지의 `displayWidth` 합)가 모든 줄에서 같은지 확인하는 테스트 하나.
- 확인: `npm test`

### 3. list 명령으로 거래를 표나 JSON으로 보인다

- 파일: `src/commands/list.js`(새), `src/dates.js`(새), `src/commands/add.js`, `src/cli.js`, `test/cli.test.js`, `test/list.test.js`(새)
- `src/dates.js`: `add.js`의 `isValidDate`를 그대로 옮겨 `export`. `add.js`는 이것을 import한다(동작 변경 없음).
- `src/commands/list.js`:
  - `export const summary = '거래 목록을 보여 줍니다.'`
  - `const USAGE = '사용법: gagyebu list [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--type expense|income] [--category <분류>] [--json] [--data <경로>]'`
  - `run(argv)`:
    1. `parseOptions(argv, { values: ['from', 'to', 'type', 'category', 'data'], flags: ['json', 'help'] })`. `error` → `UsageError(error, USAGE)`.
    2. `options.help` → `console.log(USAGE)`, `return 0`.
    3. 남는 인자 → `UsageError(\`예상하지 않은 인자 ${args[0]}\`, USAGE)`.
    4. `--from`·`--to`가 있고 `isValidDate`가 아니면 `UsageError(\`--from은 YYYY-MM-DD 형식의 있는 날이어야 합니다: ${v}\`, USAGE)`(`--to`도 같은 꼴, `--to는`).
    5. 둘 다 있고 `from > to`(문자열 비교) → `UsageError(\`--from이 --to보다 늦습니다: ${from} > ${to}\`, USAGE)`.
    6. `--type`이 있고 `expense`·`income`이 아니면 `UsageError(\`--type은 expense 또는 income이어야 합니다: ${v}\`, USAGE)`. `--category=`·`--data=`(빈 값) → `--category 값이 비었습니다`·`--data 값이 비었습니다`.
    7. 사용법 검사가 끝난 뒤에만 `readData(resolveDataPath(options.data))`. `transactions`가 배열이 아니면 `DataError(\`데이터 파일을 읽을 수 없습니다: ${filePath} (transactions가 올바르지 않습니다)\`)`.
    8. 필터: `from <= date`, `date <= to`, `type ===`, `category ===`(정확히 같은 문자열). 정렬: 복사본을 `date` 문자열 비교, 같으면 `id` 숫자 비교로 오름차순.
    9. `--json` → `console.log(JSON.stringify(list, null, 2))`(빈 목록이면 `[]`), `return 0`. 객체는 저장된 그대로(필드 추가·삭제 없음).
    10. 목록이 비면 `console.log('거래가 없습니다.')`, `return 0`.
    11. 표: 머리 `['번호','날짜','구분','금액','분류','메모']`, 행 `[String(id), date, type === 'income' ? '수입' : '지출', formatWon(amount), category, memo]`, `formatTable(rows, { right: [0, 3] })`. 그 아래 `${n}건, 수입 ${formatWon(수입 합)}, 지출 ${formatWon(지출 합)}` 한 줄(빈 줄 없이). `return 0`.
  - 읽기 전용: `writeData`를 부르지 않는다. 파일이 없으면 `거래가 없습니다.`이고 파일·폴더를 만들지 않는다.
- `src/cli.js`: `commands`에 `list: await import('./commands/list.js')`를 `add` 뒤에.
- `test/cli.test.js`: help 기대 출력에 `  list  거래 목록을 보여 줍니다.\n`을 add 줄 뒤에(이름 폭 4 그대로).
- `test/list.test.js`(`add.test.js`처럼 임시 폴더 fixture, `GAGYEBU_DATA`는 임시 경로로 덮고 데이터는 `writeFileSync`로 미리 써서 `--data`로 준다). 기본 데이터: 날짜·id가 뒤섞인 순서로 저장된 거래 4~5개(같은 날 id 둘, 수입·지출, 분류 `식비`·`월급`, 메모 있는 것·빈 것, 금액 `1,234,567`처럼 폭이 다른 것):
  - 정렬: `--json` 결과의 id 순서가 날짜 오름차순·같은 날 id 오름차순.
  - 필터: `--from`만, `--to`만, `--from`=`--to`(그날만, 경계 포함), `--type income`, `--category 식비`, `--from … --to … --type expense --category 식비` 조합 각각의 id 목록. 맞는 것이 없는 필터 → `거래가 없습니다.\n`.
  - 표: 정확한 기대 stdout 문자열 하나(머리, 오른쪽 맞춤된 번호·금액, 한글 분류·메모 폭 맞춤, 빈 메모 줄의 끝 공백 없음, 마지막 줄 `N건, 수입 X원, 지출 Y원`). 그리고 모든 표 줄에서 `분류` 칸 시작 위치(앞부분 `displayWidth`)가 같은지 확인.
  - 합계 줄은 필터 적용 뒤의 건수·합이다(`--type expense`면 `수입 0원`).
  - JSON: `--json`의 `JSON.parse(stdout)`가 필터·정렬 적용한 저장 객체 배열과 `deepEqual`. 빈 목록은 `[]`.
  - 빈 목록: 데이터 파일이 없을 때 → 종료 0, stdout `거래가 없습니다.\n`, 임시 폴더가 비어 있음. `transactions: []` 파일도 같은 출력.
  - 사용법 오류(종료 2, stdout 빈 글, stderr 둘째 줄이 USAGE): `--from 2026-02-30`, `--to 2026-1-5`, `--from 오늘`, `--from 2026-03-01 --to 2026-02-01`, `--type transfer`, `--nope`, 남는 인자 `x`, `--json=1`, 값 없는 `--from`, `--category=`, `--data=`. 하나는 stderr 첫 줄을 정확히 비교(`오류: --from이 --to보다 늦습니다: 2026-03-01 > 2026-02-01`).
  - 처리 오류: 깨진 JSON → 종료 1, `transactions`가 배열이 아닌 파일 → 종료 1. 두 경우 파일 내용 그대로.
  - `list --help` → 종료 0, stdout `USAGE\n`.
  - 실행 뒤 데이터 파일 바이트가 그대로(읽기 전용) 한 번 확인.
- 확인: `npm test`; 손으로 `node bin/gagyebu.js add …`로 임시 파일에 몇 건 넣고 `list --data <임시>`를 터미널에서 봐서 칸이 맞는지 눈으로 확인.

## 점검 항목

- 문구: `src/` 안 사용자에게 보이는 문구(오류, 확인 줄, help 요약)에 `…한다`·`…이다`·`…없다`·`…비었다` 꼴이 없다. `docs/SPEC.md` CLI 관례에 합니다체 줄이 있다.
- `parseOptions`: `--x 값이 없습니다`, `--x은 값을 받지 않습니다`. 테스트가 새 문구로 비교한다.
- `add`: 문구만 바뀌고 동작·종료 코드·저장 내용은 그대로(`isValidDate`를 `src/dates.js`에서 가져와도 같은 테스트가 통과).
- `displayWidth`: 한글 음절·자모·CJK·전각은 2, ASCII는 1. `formatTable`과 별도 함수로 있고 단위 테스트가 있다.
- `formatTable`: 칸 사이 두 칸, 지정 칸 오른쪽 맞춤, 줄 끝 공백 없음, 한글 셀이 있어도 모든 줄의 칸 시작 위치(표시 폭 기준)가 같다.
- `list`: 모르는 옵션·남는 인자·값 없는 옵션·플래그에 값(`--json=1`) → 종료 2, stdout 비어 있음, stderr 정확히 두 줄 `오류: …`와 list 사용법 한 줄.
- `list`: `--from`·`--to`가 `YYYY-MM-DD`가 아니거나 없는 날 → 종료 2. `--from`이 `--to`보다 늦으면 종료 2. 같으면 그날만 보인다(경계 포함).
- `list`: `--type`이 `expense`·`income` 밖이면 종료 2. `--category`는 정확히 같은 분류만 남긴다.
- `list`: 사용법 오류는 데이터 파일을 읽기 전에 보고한다(깨진 파일 + 사용법 오류 → 종료 2).
- `list`: 데이터 파일을 쓰지 않는다. 파일이 없으면 만들지 않고 `거래가 없습니다.` 종료 0.
- `list`: 순서는 날짜 오름차순, 같은 날 id 오름차순(저장 순서와 무관).
- `list`(표): 머리 `번호 날짜 구분 금액 분류 메모`, 번호·금액 오른쪽 맞춤, 금액 `formatWon`, 구분 `지출`·`수입`, 아래 한 줄 `<N>건, 수입 <합>원, 지출 <합>원`(필터 뒤 기준). 거래가 없으면 표·합계 없이 `거래가 없습니다.` 한 줄.
- `list --json`: 필터·정렬 적용한 저장 객체 배열 그대로, 빈 목록은 `[]`, 종료 0, 합계 줄 없음.
- `list`: 깨진 파일·`transactions` 형식 오류 → 종료 1, stderr 한 줄 `오류: 데이터 파일을 읽을 수 없습니다: <경로> (…)`.
- `help`: 목록에 `list  거래 목록을 보여 줍니다.`가 add 뒤에 보인다. `list --help`는 USAGE 한 줄, 종료 0.

## 정한 것

- 문구 바꾸기를 첫 커밋으로 따로 둔다: list가 새 관례로 바로 쓰고, 문구 변경 diff가 기능 diff에 섞이지 않는다.
- help 요약(`summary`)도 사용자에게 보이는 안내라서 합니다체로 바꾼다. 테스트 이름과 코드 주석은 사용자에게 보이지 않으니 그대로 둔다.
- 번호도 금액처럼 오른쪽 맞춤한다: 자릿수가 다른 id가 섞이면 왼쪽 맞춤이 읽기 어렵다. 머리 `번호`·`금액`도 같은 칸 규칙(오른쪽)을 따른다.
- 표 형식은 `formatTable`로 `format.js`에 둔다: 요청이 폭 계산 함수를 따로 두라 했고, 칸 맞춤을 단위 테스트로 바로 확인할 수 있다. 뒤 단위(월 요약·연간 보고)도 표를 낸다.
- 넓은 글자 범위는 Unicode East Asian Wide/Fullwidth의 주요 블록만 넣는다. 이모지·결합 문자는 다루지 않는다(가계부 입력에서 드물고, 필요하면 범위를 늘린다).
- 칸 구분은 공백 두 칸, 마지막 칸(메모)은 채우지 않고 줄 끝 공백을 없앤다. 합계 줄은 표 바로 아래(빈 줄 없음).
- `--json`은 `JSON.stringify(…, null, 2)`: 사람이 봐도 읽히고 기계 판독에 지장이 없다.
- `--from`·`--to` 비교는 `YYYY-MM-DD` 문자열 비교로 충분하다(검증 뒤라 형식이 고정).
- `isValidDate`는 `src/dates.js`로 옮겨 add와 list가 같이 쓴다. U05(날짜 입력 편의)도 여기에 더하면 된다.
- 데이터 파일 구조 검사는 `transactions`가 배열인지까지만 한다(list는 `nextId`를 쓰지 않는다).
