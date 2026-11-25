# U10 검색과 태그 — 구현 플랜

## 지금 상태

- `src/options.js` `parseOptions(argv, { values, flags })`: 값을 `Map.set`으로 넣어 같은 옵션을 반복하면 마지막 값이 남는다. 반복 옵션 개념은 없다.
- `src/commands/add.js`: 거래를 `tags: []`로 만든다. 확인 줄은 `src/transaction.js` `describeTransaction`(add·edit·rm이 같이 쓴다)이 `#id 날짜 구분 금액 분류 메모`로 만든다.
- `src/commands/edit.js`: 옵션마다 `changes`에 모아 `Object.assign`. 바꿀 값이 없으면 사용법 오류.
- `src/commands/list.js`: 필터(`--from --to --type --category`) 검증 → 필터 → 날짜·id 정렬 → `--json` 또는 `formatTable` 표(`번호 날짜 구분 금액 분류 메모`)와 합계 줄. 검증·출력이 `run` 한 함수에 다 있다.
- `src/cli.js` `commands` 객체의 순서가 `help` 목록 순서다(`test/cli.test.js`가 목록 전체를 비교한다).
- 이름 길이 검사는 `category.js` `parseName`처럼 `[...name].length`(코드 포인트)로 센다. 옛 데이터(v1)는 `tags`가 없을 수 있다.

## 요구사항

- `add`·`edit`에 `--tag <태그>`: 여러 번 줄 수 있고(`--tag 회식 --tag 법인`), 쉼표로도 나눈다(`--tag 회식,법인`). 각 태그는 앞뒤 공백을 빼고 `#`로 시작하면 뗀다. 빈 태그, 공백이 든 태그, 20자 넘는 태그는 사용법 오류. 같은 태그는 한 번만 둔다.
- 옵션 파서가 같은 옵션을 여러 번 받는다(받는 옵션 목록에 반복 가능 표시). 다른 옵션의 반복은 지금 동작(마지막 값)을 유지한다.
- `edit --tag`는 태그를 통째로 바꾼다. `edit --clear-tags`는 모두 지운다. 둘을 함께 쓰면 사용법 오류.
- `list --tag <태그>`: 그 태그가 있는 거래만. 여러 번 주면 모두 가진 거래만. 표의 메모 칸 뒤에 `#태그`를 보인다.
- `search <글> [list와 같은 필터와 --json]`: 메모, 분류, 태그에서 대소문자 무시 부분 일치. 결과는 `list`와 같은 표(와 같은 `--json`). 글이 비면 사용법 오류.
- `add` 확인 줄에 태그를 보인다.
- 테스트: 태그 정규화와 오류, 반복 옵션 파싱, `list --tag` 조합, `search`의 각 칸 일치, `--clear-tags`.
- 범위 밖: 태그 이름 바꾸기, 태그별 요약.

## 커밋

### 1. 옵션 파서가 반복 옵션을 모은다

- 파일: `src/options.js`, `test/options.test.js`
- 변경: `parseOptions(argv, { values, flags, repeatable = [] })`. `repeatable`에 든 이름(반드시 `values`에도 있다)은 값을 배열로 모은다(`--tag a --tag=b` → `{ tag: ['a', 'b'] }`). 주지 않으면 키가 없다. 그 밖의 값 옵션은 지금처럼 마지막 값.
- 테스트: 반복 옵션이 공백·등호 형식을 섞어도 순서대로 배열에 모인다 / 한 번만 줘도 배열 / 반복 표시 없는 옵션은 여전히 마지막 값 / 반복 옵션도 값이 없으면 `--tag 값이 없습니다`.
- 확인: `npm test`

### 2. add와 edit에 태그를 단다

- 파일: `src/transaction.js`, `src/commands/add.js`, `src/commands/edit.js`, `test/transaction.test.js`, `test/add.test.js`, `test/edit.test.js`, `test/rm.test.js`
- 변경:
  - `transaction.js`에 `parseTags(values, usage)`: 각 값을 쉼표로 나누고 → 앞뒤 공백을 빼고 → 맨 앞 `#` 하나를 뗀다. 빈 태그, `/\s/`가 든 태그, 20자(코드 포인트) 넘는 태그는 `UsageError`(`태그는 공백 없는 1~20자여야 합니다: <원래 조각>`). 처음 나온 순서로 중복을 뺀 배열을 돌려준다.
  - `describeTransaction`: 태그가 있으면 끝에 ` #회식 #법인`을 붙인다(`tags`가 배열이 아니면 없는 것으로 본다).
  - `add`: `--tag` 반복 옵션, `tags: parseTags(...)`. USAGE에 `[--tag <태그>]` 추가.
  - `edit`: `--tag` 반복 옵션과 `--clear-tags` 깃발. 둘 다 있으면 `UsageError('--tag와 --clear-tags는 함께 쓸 수 없습니다')`. `--tag` → `changes.tags = parseTags(...)`, `--clear-tags` → `changes.tags = []`. 둘 다 "바꿀 값"으로 센다. USAGE에 `[--tag <태그>] [--clear-tags]` 추가.
- 테스트:
  - `parseTags` 단위: `['회식,법인', ' #회식 ']` → `['회식', '법인']`, `#` 하나만 뗀다(`##a` → `#a`), 빈 조각(`''`, `'a,'`, `'#'`, `' '`)·공백 든 태그(`'a b'`)·21자 → 오류, 20자 통과.
  - `add`: `--tag 회식 --tag 법인,회식` → 저장된 `tags`가 `['회식','법인']`, 확인 줄 끝 ` #회식 #법인`. 잘못된 태그 → 종료 2, stderr `오류: …` + 사용법 한 줄, 파일 안 바뀜.
  - `edit`: `--tag`가 기존 태그를 통째로 바꾼다, `--clear-tags` → `[]`, 둘 함께 → 종료 2 파일 안 바뀜, `--clear-tags=x` → 종료 2.
  - `edit`·`rm` 기존 테스트에서 태그 있는 거래(`외식`)의 확인 줄 기대값을 ` #외식`으로 고친다.
- 확인: `npm test`, `gagyebu add 1만 --tag 회식,#법인 --data <임시>`

### 3. list에 --tag 필터와 태그 표시를 더한다

- 파일: `src/commands/list.js`, `test/list.test.js`
- 변경: `--tag` 반복 옵션. 값은 `parseTags`로 같은 규칙으로 정규화(`--tag #정기`도 된다, 잘못되면 사용법 오류). 필터는 주어진 태그를 모두 가진 거래(태그 비교는 정확히 같음). 표의 메모 칸은 `[memo, ...tags.map(t => '#' + t)]`에서 빈 것을 뺀 뒤 공백으로 이은 글. 머리글은 그대로 `메모`. `--json`은 지금처럼 거래 그대로. USAGE에 `[--tag <태그>]`.
- 테스트: `--tag` 하나 / 둘(모두 가진 것만) / 다른 필터(`--type`, `--from`)와 조합 / `--tag '#정기'` 정규화 / 잘못된 `--tag` → 종료 2 / 표에 `#태그`가 메모 뒤에 나오고 칸이 맞는다(한글 폭) / `tags`가 없는 옛 거래도 오류 없이 나온다.
- 확인: `npm test`

### 4. search 명령으로 거래를 찾는다

- 파일: `src/commands/list.js`, `src/commands/search.js`(새), `src/cli.js`, `test/search.test.js`(새), `test/cli.test.js`
- 변경:
  - `list.js`의 필터 검증·읽기·정렬·출력을 `export function showTransactions(argv, usage, match = () => true)`로 뺀다(옵션 파싱 포함, `args`는 돌려줘서 호출자가 검사). `list.run`은 이것을 부르고 남는 인자를 거부한다. 동작·문구는 그대로.
  - `search.js`: `summary = '글이나 태그로 거래를 찾습니다.'`. 인자 하나가 검색 글. 없으면 `검색할 글이 없습니다`, 앞뒤 공백을 뺀 글이 비면 `검색할 글이 비었습니다`, 둘 이상이면 `예상하지 않은 인자 …` — 모두 사용법 오류. 일치: `글.toLowerCase()`가 `memo`, `category`, 각 태그의 `'#' + tag` 중 하나의 `toLowerCase()`에 들어 있으면(그래서 `회식`도 `#회식`도 태그에 맞는다). USAGE: `사용법: gagyebu search <글> [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--type expense|income] [--category <분류>] [--tag <태그>] [--json] [--data <경로>]`.
  - `cli.js`: `commands`에서 `list` 다음에 `search`.
- 테스트: 메모 일치 / 분류 일치 / 태그 일치(`회식`, `#회식`) / 대소문자 무시(`COUPON`↔`coupon`) / 부분 일치 / 필터 조합(`--type`, `--tag`) / `--json` / 결과 없음 → `거래가 없습니다.` / 글 없음·빈 글(`''`, `'  '`)·인자 둘 → 종료 2와 search 사용법 / `--help`. `cli.test.js`의 help 목록 기대값에 `search` 줄 추가.
- 확인: `npm test`, `gagyebu search 회식 --data <임시>`

## 점검 항목

- `parseOptions`: `repeatable` 옵션만 배열로 모으고, 그 밖의 값 옵션 반복은 마지막 값(지금 동작) 그대로다. 오류 문구는 바뀌지 않는다.
- 태그 정규화(`add`·`edit`·`list`·`search`의 `--tag` 모두 같은 함수): 쉼표로 나눔 → trim → 맨 앞 `#` 하나 제거 → 빈 것·공백 든 것·20자 초과는 종료 2, stderr `오류: …` 한 줄과 그 명령의 사용법 한 줄, 데이터 파일 안 바뀜. 중복은 처음 순서로 한 번.
- `add`: `--tag` 없으면 `tags: []`(지금과 같음). 확인 줄은 태그가 있을 때만 끝에 ` #a #b`.
- `edit`: `--tag`는 통째 교체, `--clear-tags`는 `[]`, 둘 함께 → 종료 2. `--tag`나 `--clear-tags`만 있어도 "바꿀 값이 없습니다"가 나지 않는다.
- `list`: `--tag` 여러 번 → AND. 메모 칸 뒤 `#태그`, 칸 맞춤 유지. `tags`가 배열이 아닌 거래도 죽지 않는다. 기존 출력·문구는 태그 없는 거래에서 바이트 단위로 같다.
- `search`: 메모·분류·태그에서 대소문자 무시 부분 일치. 글 없음·빈 글·남는 인자·모르는 옵션 → 종료 2와 `search` 사용법 한 줄. 출력(표, 합계 줄, `거래가 없습니다.`, `--json`)은 `list`와 같은 코드에서 나온다.
- `help` 목록에 `search`가 `list` 다음에 나온다. 각 명령 USAGE와 `--help` 출력이 새 옵션을 담는다.
- 사용자 문구는 합니다체. 새 의존성 없음. `npm test` 통과.

## 정한 것

- 태그에서 `#`는 맨 앞 하나만 뗀다(`##a` → `#a`). 요청이 "`#`로 시작하면 뗀다"라 한 번으로 읽었다.
- 20자는 분류 이름과 같이 코드 포인트로 센다.
- 태그 표시는 `describeTransaction`(공용)에 넣어 `edit`·`rm` 확인 줄에도 나온다. 같은 거래를 같게 보이는 편이 낫고, 따로 두면 함수가 둘이 된다. 그 때문에 `edit`·`rm` 테스트 기대값 두 곳이 바뀐다.
- `list` 표는 새 칸을 만들지 않고 메모 칸 글 끝에 `#태그`를 붙인다("메모 칸 뒤에 표시").
- `list --tag`·`search --tag` 값도 `parseTags`로 정규화한다(입력 규칙을 한 가지로).
- `search`는 태그를 `#태그` 꼴로 비교해 `회식`과 `#회식` 모두 맞게 한다. 검색 글은 인자 하나(여러 낱말은 따옴표로).
- `search`는 `list`의 출력 코드를 함수로 빼서 같이 쓴다(복사하지 않는다).
