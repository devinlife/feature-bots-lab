# U15 반복 거래 — 구현 플랜

프로젝트: `/Users/watson/dev-workspace/gagyebu` (main `40dfe46` 기준). 검증 `npm test`.

## 지금 상태

- `src/commands/add.js`: 금액·`--type`·`--category`·`--account`·`--memo`·`--tag`를 하나씩 파싱(`parseAmount`, `parseType`, `parseCategory`, `parseNonemptyOption`, `parseTags`)하고 `buildTransaction`으로 분류·계좌 존재를 확인한다.
- `src/transaction.js`: `buildTransaction(data, entry, filePath)`가 `requireNextId` + `requireCategoryIndex` + `requireAccount`. `importTransactions`는 `{ ...data, nextId: data.nextId + added.length }`로 여러 건을 한 번에 만든다.
- `src/options.js`: `parseSubcommand`는 하위 명령별 `values`만 받는다. 깃발은 `list`의 `--json`만, 반복 옵션(`--tag`)은 못 받는다.
- `src/input.js`: `parseMonth(text, usage)`의 오류 문구가 `--month는`으로 고정이다. `currentMonth()`는 `GAGYEBU_TODAY`를 따른다.
- `src/store.js`: `validateData`가 `budgets`(없으면 `{}`) 등을 검증·정규화한다. 거래의 추가 필드는 그대로 통과한다(`recurringId`·`recurringMonth`는 손대지 않아도 보존된다).
- 하위 명령형 명령의 본보기: `src/commands/budget.js`, `src/commands/account.js`. 테스트 본보기: `test/budget.test.js`(fixture, `assertUsageError`, `currentData`, `transaction`).

## 재사용과 자리

- 재사용: `parseAmount`, `parseType`, `parseCategory`, `parseNonemptyOption`, `parseTags`, `parseId`, `parseMonth`, `currentMonth`(`src/input.js`); `buildTransaction`, `describeTransaction`(`src/transaction.js`); `requireCategoryIndex`(`src/category.js`), `requireAccount`(`src/account.js`); `parseSubcommand`(`src/options.js`); `loadData`, `validateDataOption`, `writeData`(`src/store.js`); `formatTable`, `formatWon`(`src/format.js`); 테스트는 `test/helpers.js`의 `runCli`, `assertUsageError`, `tempDir`, `testEnv`, `writeJson`, `readJson`, `currentData`, `transaction`.
- 공용으로 빼기(첫 커밋): `add`와 `recurring add`가 같은 값 검증을 쓰므로
  - `src/input.js`에 `parseEntryOptions(options, usage)` → `{ type, category, account, memo, tags }`(기본값 `expense`·`DEFAULT_CATEGORY`·`DEFAULT_ACCOUNT`·`''`·`[]`, 지금 `add.js`의 순서와 문구 그대로). `add.js`는 이것을 쓴다.
  - `src/transaction.js`에 `requireEntryReferences(data, { type, category, account })`(분류·계좌 존재, 지금 `buildTransaction` 안의 두 줄과 같은 문구). `buildTransaction`은 이것을 쓴다.
  - `parseMonth(text, usage, option = 'month')`: 문구를 `--${option}`으로. 기존 호출은 그대로 둔다.
  - `parseSubcommand`에 `flags`(하위 명령별 추가 깃발)와 `repeatable`(하위 명령별 반복 옵션)을 `values`와 같은 모양으로 더한다. 기존 `list`의 `--json`은 유지.
- 새 업무 로직: `src/recurring.js`(값을 돌려준다, 저장하지 않는다). 명령 `src/commands/recurring.js`는 인자 해석·`loadData`/`writeData`·출력만.
- 데이터 검증·정규화: `src/store.js`의 `validateData`.

## 요구사항(요청의 완료 조건)

1. 데이터에 `recurring` 배열(규칙: `id`, `day`(1~31), `type`, `amount`, `category`, `account`, `memo`, `tags`, `start`(YYYY-MM), `end`(YYYY-MM 또는 null)). 없으면 빈 배열로 본다.
2. `recurring add <금액> --day <일> [--type …] [--category …] [--account …] [--memo …] [--tag …] [--start YYYY-MM] [--end YYYY-MM]`: 값 검증은 `add`와 같다(분류·계좌 존재 포함). `start` 기본은 이번 달. 이체는 받지 않는다.
3. `recurring list [--json]`, `recurring rm <id>`.
4. `recurring apply [--month YYYY-MM] [--dry-run]`(기본 이번 달): 그 달에 걸친 규칙마다 거래 하나. 날짜는 그 달의 `day`일, 없는 날은 말일. 만든 거래에 `recurringId`·`recurringMonth`; 같은 규칙·같은 달은 두 번 만들지 않는다(다시 돌리면 0건). 결과 `<N>건을 만들었습니다(이미 있음 <M>건).`
5. 규칙을 지워도 이미 만든 거래는 남는다.
6. 테스트: 말일 처리(2월, 30일 달), 시작·끝 달 경계, 두 번 적용, dry-run, 규칙 검증.

## 커밋

### 1. 거래 값 검증과 하위 명령 옵션 해석을 공용으로 뺀다
- 파일: `src/input.js`(`parseEntryOptions`, `parseMonth`의 `option` 인자), `src/transaction.js`(`requireEntryReferences`, `buildTransaction`이 사용), `src/commands/add.js`(공용 함수 사용), `src/options.js`(`parseSubcommand`의 `flags`·`repeatable`).
- 테스트: `test/input.test.js`에 `parseEntryOptions` 기본값·잘못된 `--type`/빈 `--category` 오류, `parseMonth(..., 'start')` 문구 `--start는 YYYY-MM 형식의 달이어야 합니다: …`. `test/options.test.js`에 `parseSubcommand`가 하위 명령별 추가 깃발과 반복 옵션을 받고, 다른 하위 명령에서는 모르는 옵션으로 거절하는지.
- 확인: `npm test` 통과, 기존 `add`·`budget`·`account`·`category` 테스트가 바뀌지 않고 통과(동작 변화 없음).

### 2. 반복 규칙을 데이터에 두고 추가·목록·삭제 명령을 더한다
- 파일: `src/store.js`(`validateData`에서 `recurring` 검증·기본 `[]`, `nextRecurringId` 검증·기본값; 새 파일 기본 데이터에 `recurring: []`, `nextRecurringId: 1`), `src/recurring.js`(`addRule(data, rule)` → `{ recurring, nextRecurringId }`, `removeRule(recurring, id)` → `{ removed, recurring }`), `src/commands/recurring.js`(`name = 'recurring'`, `order = 26`, `add`/`list`/`rm`), `test/helpers.js`는 필요 시 `rule(overrides)` 도우미만.
- 테스트(`test/recurring.test.js`): add 성공(기본 `start` = `GAGYEBU_TODAY`의 달, `end` null, 금액 `1만2천` 파싱, `--tag` 여러 개), 규칙 검증(빠진 금액·`--day` 없음·`--day 0`/`32`/`1.5` → 종료 2, `--type transfer` → 종료 2, 없는 분류·계좌 → 종료 1 파일 불변, `--start 2026-13` → 종료 2, `--end`가 `--start`보다 이름 → 종료 2), list 표와 `--json`, 규칙 없을 때 안내, rm 성공·없는 번호 종료 1, 지운 번호를 다시 쓰지 않음, 데이터에 `recurring`이 없는 파일 읽기, 잘못된 `recurring` 파일 → 종료 1 `데이터 파일을 읽을 수 없습니다: … (recurring이 올바르지 않습니다)`.
- 확인: `npm test`, `gagyebu help`에 `recurring` 한 줄.

### 3. 이번 달 반복 거래를 만드는 apply를 더한다
- 파일: `src/recurring.js`(`ruleDate(day, month)`, `applyRecurring(data, month, filePath)` → `{ added, existing }`), `src/commands/recurring.js`(`apply`), `test/recurring.test.js`.
- 테스트: 말일 처리(`day 31`: 2026-02 → `2026-02-28`, 2028-02 → `2028-02-29`, 2026-04 → `2026-04-30`; `day 30` 2월 → 말일), 시작·끝 경계(`start` 달·`end` 달은 만들고 그 전·후 달은 안 만듦), 두 번 적용(두 번째 `0건을 만들었습니다(이미 있음 N건).`, 거래 수 불변), dry-run(출력은 있으나 파일·이력 불변), 만든 거래의 `recurringId`·`recurringMonth`·`id` 연속·`nextId` 증가, 규칙 삭제 후에도 만든 거래가 남고 재적용해도 그 규칙 것은 안 만듦, `--month` 잘못된 값 → 종료 2, 규칙의 분류가 지워졌으면 종료 1이고 아무것도 저장 안 함.
- 확인: `npm test`, 수동으로 `GAGYEBU_TODAY=2026-02-10 node bin/gagyebu.js recurring apply --data /tmp/…`.

## 점검 항목

- `recurring` 데이터: 없으면 `[]`로 읽는다. 규칙마다 `id` 양의 정수(서로 다름), `day` 1~31 정수, `type` ∈ `expense`·`income`, `amount` 양의 안전 정수, `category`·`account`·`memo` 문자열, `tags` 문자열 배열, `start` YYYY-MM, `end` YYYY-MM 또는 null; 어긋나면 `readError` 형식으로 종료 1. `undo`(restoreData)도 같은 `validateData`를 지난다.
- 규칙 번호: `nextRecurringId`로 매기고 지운 번호를 다시 쓰지 않는다. 파일에 없으면 `max(규칙 id, 거래 recurringId) + 1`(없으면 1).
- `recurring add`: 금액·`--type`·`--category`·`--account`·`--memo`·`--tag` 검증과 문구가 `add`와 같다(같은 공용 함수). 빠진 금액 → 종료 2 `오류: 금액이 없습니다` + 사용법 한 줄. 남는 인자 → 종료 2 `예상하지 않은 인자입니다`. `--day` 없음 → 종료 2 `오류: --day가 없습니다`, 범위 밖·정수 아님 → 종료 2 `오류: --day는 1에서 31 사이의 정수여야 합니다: <값>`. `--type transfer` → `parseType` 문구로 종료 2. 없는 분류·계좌 → 종료 1, 파일 불변. `--start`/`--end` 형식 오류 → 종료 2 `--start는 …`/`--end는 …`. `end < start` → 종료 2 `오류: --end가 --start보다 이릅니다: <end> < <start>`. 성공 줄 `반복 규칙을 더했습니다: #<id> 매달 <day>일 <구분> <금액> <분류>[ 메모][ #태그] (<start>~[<end>])`.
- `recurring list`: 표(번호·날·구분·금액·분류·계좌·메모·기간, 금액 오른쪽 정렬, `formatTable`), 비었으면 `반복 규칙이 없습니다.`; `--json`은 규칙 배열 그대로. 남는 인자 → 종료 2.
- `recurring rm <id>`: `parseId`로 검증(종료 2), 없는 번호 → 종료 1 `오류: 반복 규칙 #<id>이/가 없습니다`(`withParticle`), 성공 `반복 규칙을 지웠습니다: #<id>`. 그 규칙으로 만든 거래는 그대로.
- `recurring apply`: `--month`는 `parseMonth`(기본 `currentMonth()`). 대상 = `start <= month && (end === null || month <= end)`, 규칙 id 순. 날짜 = `min(day, 그 달 말일)`. 이미 `recurringId === 규칙 id && recurringMonth === month`인 거래가 있으면 "이미 있음". 새 거래는 `buildTransaction`으로 만들어(분류·계좌 존재 재확인) `recurringId`, `recurringMonth`를 더하고 `nextId`를 건수만큼 올린다. 하나라도 실패하면 아무것도 저장하지 않는다. 만든 거래마다 `추가했습니다: <describeTransaction>` 한 줄, 끝에 `<N>건을 만들었습니다(이미 있음 <M>건).` N이 0이면 `writeData`를 부르지 않는다(이력도 안 쌓임).
- `recurring apply --dry-run`: 같은 계산, 줄마다 `만들 거래: <describeTransaction>`, 끝 줄 `<N>건을 만들 예정입니다(이미 있음 <M>건).`; 데이터·이력 파일 불변.
- 공통: 모든 하위 명령이 `--help`, `--data`, 빈 `--data` 오류를 다른 하위 명령형 명령처럼 처리한다. 사용자 문구는 합니다체. 금액 출력은 `formatWon`.
- 구조: `src/commands/recurring.js`에 업무 로직(대상 판단·날짜 계산·중복 판단)이 없다. `add.js`와 `recurring.js`에 같은 파싱 줄이 복사돼 있지 않다.

## 정한 것

- 규칙 번호에 `nextRecurringId`를 둔다: max+1로 매기면 지운 규칙 번호가 새 규칙에 다시 쓰여, 옛 거래의 `recurringId` 때문에 새 규칙이 "이미 있음"으로 잘못 건너뛰어진다. 스키마 `version`은 올리지 않는다(새 필드는 없으면 기본값으로 읽는다).
- dry-run도 만들 거래를 한 줄씩 보이고 끝 문구를 `만들 예정입니다`로 바꾼다. 요청 문구 `만들었습니다`는 저장한 경우에만 쓴다.
- apply는 원자적이다: 규칙의 분류·계좌가 지워져 한 건이라도 실패하면 종료 1, 아무것도 만들지 않는다. 분류·계좌 삭제 시 규칙이 쓰는지 막는 일은 요청 밖이라 넣지 않는다.
- 사용자가 `rm`으로 지운 반복 거래는 다시 apply하면 다시 만들어진다(중복 판단은 남아 있는 거래로만 한다).
- 명령 순서 `order = 26`(add·transfer 다음).
- 웹 서버·CSV 내보내기·가져오기는 바꾸지 않는다(요청 밖).
