# U28 참조 무결성 — 구현 플랜

기준: main `cc53ee4`

## 지금 상태

- `src/account.js` `removeAccount`: 등록 → `countAccountUse(transactions)`(거래·받는 이체) → 마지막 계좌 순으로 거부. 반복 규칙은 세지 않는다.
- `src/category.js` `removeCategory`: 등록 → `countCategories(transactions, type)` → 예산(`Object.hasOwn(budgets, name)`) 순으로 거부. 반복 규칙은 세지 않는다. 계좌와 분류가 각자 센다.
- `src/transaction-counts.js` `countTransactionsBy`: 위 두 곳과 `listAccounts`·`listCategories`가 쓰는 거래 수 맵.
- `src/store.js` `validateData`: 거래 레코드는 `validateTransaction`으로 하나씩만 본다. id 중복·`nextId`는 검사하지 않는다. `validateRecurring`은 규칙 id 중복과 `nextRecurringId > maxId`(없으면 `maxId + 1`)를 검사한다.
- `src/transaction.js` `requireNextId`: `buildTransaction`·`buildTransfer`가 쓸 때 `nextId`가 양의 정수인지 본다(`nextId 또는 transactions가 올바르지 않습니다`). 이 검사 하나 때문에 `filePath` 인자가 `buildTransaction`·`buildTransfer`·`buildImportEntry`·`importTransactions`·`applyRecurring`으로 내려간다.

## 재사용과 자리

- 사용 수 세기는 `src/transaction-counts.js`를 `src/usage.js`로 바꾸고 그 안의 한 함수 `countUses(data, field, type)`가 한다. `field`는 `'account'` 또는 `'category'`(이때 `type` 필요). 돌려주는 값은 `Map<이름, { transactions, budgets, recurring }>`.
  - 계좌: 거래의 `account`, 이체의 `toAccount`(`account`와 다를 때만, 지금 `countAccountUse` 규칙 그대로), 규칙의 `account`. `budgets`는 늘 0.
  - 분류: `type`이 같은 거래의 `category`, `type`이 같은 규칙의 `category`, `type === EXPENSE`일 때 `budgets`의 키마다 1.
  - `listAccounts`·`listCategories`(목록의 "거래 N건")와 `removeAccount`·`removeCategory`가 모두 이것을 쓴다. `countAccountUse`, `countCategories`, `countTransactionsBy`, `transaction-counts.js`는 없앤다(`countCategories`는 category.js 밖에서 쓰지 않는다).
- 거부 문구는 지금처럼 `DataError`로 던지고 명령(`commands/account.js`, `commands/category.js`)은 고치지 않는다.
- id·nextId 검사는 `src/store.js`의 `validateData`에 `validateRecurring`과 같은 꼴의 `validateTransactionIds(data, transactions, invalid)`로 둔다. `readData`·`readBackup`·`restoreData`가 모두 거친다.
- 테스트 도우미: `test/helpers.js`의 `currentData`, `transaction`, `writeJson`, `runCli`. recurring 규칙은 `test/recurring.test.js`의 `rule()`을 본떠 객체를 직접 쓴다(도우미로 빼지 않는다, 한 번만 더 쓰이면 그때).

## 요구사항

1. `account rm <이름>`: 반복 규칙이 그 계좌를 쓰면 `오류: <N>개 반복 규칙이 쓰는 계좌입니다: <이름>`, 종료 1, 파일 보존.
2. `category rm <이름> [--type]`: 같은 구분의 반복 규칙이 그 분류를 쓰면 `오류: <N>개 반복 규칙이 쓰는 분류입니다: <이름>`, 종료 1, 파일 보존.
3. 거래·예산·반복 규칙 사용 수는 한 함수(`countUses`)가 센다.
4. `readData`: 거래 id가 겹치면 `데이터 파일을 읽을 수 없습니다: <경로> (거래 #<id>가 두 번 있습니다)`, 종료 1.
5. `readData`: `nextId`가 가장 큰 거래 id 이하이면 `… (nextId(<값>)가 가장 큰 거래 번호(<값>)보다 커야 합니다)`, 종료 1. 거래가 없으면 가장 큰 번호는 0.
6. 테스트: 반복 규칙이 쓰는 계좌·분류 삭제 거부, id 중복과 nextId 읽기 오류.
7. `recurring.test.js`의 "규칙의 분류나 계좌가 없어지면 적용과 미리보기 모두 아무 거래도 저장하지 않는다"는 그대로 둔다.

## 커밋

### 1. 계좌·분류 사용 수를 한 함수로 센다

- 파일: `src/transaction-counts.js` → `src/usage.js`(`countUses`), `src/account.js`, `src/category.js`
- 동작 변화 없음(반복 규칙 수는 세지만 아직 거부에 쓰지 않는다). 목록의 거래 수는 `.transactions`.
- 테스트: `test/account.test.js`, `test/category.test.js`의 기존 테스트가 그대로 통과. `countUses` 단위 테스트 하나를 `test/account.test.js` 또는 새 `test/usage.test.js`에: 계좌(일반 거래, 받는 이체, 같은 계좌 이체는 한 번, 규칙)와 분류(다른 구분은 세지 않음, 지출 예산, 규칙)의 세 수.
- 확인: `npm test`

### 2. 반복 규칙이 쓰는 계좌·분류를 지우지 않는다

- 파일: `src/account.js` `removeAccount`, `src/category.js` `removeCategory`
- 검사 순서: 계좌는 등록 → 거래 → 반복 규칙 → 마지막 계좌. 분류는 등록 → 거래 → 예산 → 반복 규칙.
- 테스트:
  - `test/account.test.js` "쓰지 않는 계좌를 지우고 …": 규칙 2개가 쓰는 계좌 → `2개 반복 규칙이 쓰는 계좌입니다: 카드`.
  - `test/category.test.js` "공용 분류 삭제는 등록, 거래, 예산을 순서대로 …": 고정 데이터에 `recurring`을 더하고 규칙이 쓰는 분류 → `1개 반복 규칙이 쓰는 분류입니다: …`, 다른 구분의 같은 이름 규칙은 막지 않음. 제목에 반복 규칙을 넣는다.
  - CLI: `test/account-command.test.js`와 `test/category.test.js`에 각 하나. 규칙이 쓰는 계좌·분류를 `rm` → 종료 1, stderr 한 줄, stdout 빈칸, 파일·이력 보존.
- 확인: `npm test`

### 3. 거래 id 중복과 낮은 nextId를 데이터 읽기 오류로 거부한다

- 파일: `src/store.js` (`validateTransactionIds`를 `validateData`에서 거래 검증 뒤, `validateRecurring` 앞에 호출, 결과 `nextId`를 돌려줄 데이터에 넣음)
- 규칙: 순서대로 보며 처음 겹친 id로 `거래 #<id>가 두 번 있습니다`. `nextId`가 없으면 `maxId + 1`(nextRecurringId와 같음). 안전한 정수가 아니면 `nextId가 올바르지 않습니다`(nextRecurringId 문구와 같은 꼴). 정수인데 `<= maxId`면 `nextId(<값>)가 가장 큰 거래 번호(<maxId>)보다 커야 합니다`.
- `src/transaction.js`의 `requireNextId`는 이제 readData가 보장하므로 지운다. 그것만 쓰던 `filePath` 인자(`buildTransaction`, `buildTransfer`, `buildImportEntry`, `importTransactions`, `applyRecurring`)와 호출부(`server.js`, `commands/add.js`, `commands/transfer.js`, `commands/import.js`, `commands/recurring.js`)도 지운다. `buildTransfer`의 `usage`는 남는다.
- 테스트:
  - `test/store.test.js`에 새 테스트: id 중복(`#2`가 두 번) / `nextId`가 최대와 같음 / 최대보다 작음 / 거래 없는데 `nextId: 0` / `nextId: 1.5`·`'2'` → 각 문구. `nextId`가 없으면 `maxId + 1`로 읽음. 백업(`readBackup`)도 같은 검사를 받는지 하나.
  - CLI 하나: `nextId: 1`에 `#1` 거래가 있는 파일에 `add` → 종료 1, 파일 보존(감사 B3 재현).
  - 기존 `nextId 또는 transactions가 올바르지 않습니다`를 기대하는 곳을 새 문구로 고친다: `test/add.test.js:216`(`nextId: 0`, 거래 없음 → `nextId(0)가 가장 큰 거래 번호(0)보다 커야 합니다`), `test/recurring.test.js:247`(`nextId: true` → `nextId가 올바르지 않습니다`), `test/transaction.test.js:123`(requireNextId 단언 삭제, 인자에서 `filePath` 제거).
  - 다른 테스트 고정 데이터가 `nextId`를 거래 id보다 낮게 쓰거나 id 없이(`transaction()`은 id가 없다) 파일에 쓰는 곳이 깨질 수 있다. 실패하면 고정 데이터의 `nextId`·`id`를 맞게 고친다(검사를 느슨하게 하지 않는다).
- 확인: `npm test`, `grep -rn "requireNextId\|nextId 또는" src test`가 비어 있음.

## 점검 항목

- `account rm`: 반복 규칙이 쓰는 계좌 → 종료 1, stderr `오류: <N>개 반복 규칙이 쓰는 계좌입니다: <이름>` 한 줄, stdout 비고 데이터·이력 파일 그대로.
- `account rm`: 거래가 쓰면 거래 문구가 먼저(`<N>건의 거래가 쓰는 계좌입니다`), 반복 규칙이 마지막 계좌 검사보다 먼저.
- `category rm`: 같은 구분의 반복 규칙이 쓰는 분류 → 종료 1, `오류: <N>개 반복 규칙이 쓰는 분류입니다: <이름>`. 다른 구분의 같은 이름 규칙은 막지 않는다. 거래 → 예산 → 반복 규칙 순.
- 사용 수를 세는 코드는 `src/usage.js`의 `countUses` 하나뿐이다. `account.js`·`category.js`에 거래·예산·규칙을 직접 도는 세기 코드가 남지 않는다. 목록 출력(`account list`, `category list`)의 숫자와 JSON 모양은 바뀌지 않는다.
- `readData`(그리고 `readBackup`·`restoreData`): 거래 id 중복 → `데이터 파일을 읽을 수 없습니다: <경로> (거래 #<id>가 두 번 있습니다)`, 종료 1, 스택 없음.
- `readData`: `nextId <= 가장 큰 거래 id` → `(nextId(<값>)가 가장 큰 거래 번호(<값>)보다 커야 합니다)`, 종료 1. 정수가 아니면 `(nextId가 올바르지 않습니다)`. 없으면 `maxId + 1`.
- `requireNextId`와 그것만을 위한 `filePath` 인자가 남지 않는다.
- `recurring.test.js`의 "규칙의 분류나 계좌가 없어지면 …" 테스트는 고치지 않는다.
- 범위 밖(이름 바꾸기, 연쇄 삭제)을 건드리지 않는다. 새 사용자 문구는 SPEC의 오류 관례(`오류: …` 한 줄, 데이터 오류 종료 1)를 따른다.
- `npm test` 통과.

## 정한 것

- 공용 함수 자리: 계좌와 분류 둘이 쓰므로 둘 중 어느 쪽도 아닌 `src/usage.js`. 기존 `transaction-counts.js`는 거래만 세는 이름이라 바꾼다.
- `countUses`가 목록의 거래 수까지 맡는다. 목록용 세기를 따로 두면 받는 이체 규칙이 두 벌이 된다.
- 예산 사용 문구는 지금 문구(`예산이 있는 분류입니다`)를 그대로 둔다. 요청은 반복 규칙 문구만 정했다.
- 검사 순서: 기존 검사 뒤에 반복 규칙을 넣는다(기존 테스트 문구가 바뀌지 않게). 계좌의 "마지막 계좌"는 사용 검사 뒤에 그대로 둔다.
- 정수가 아닌 `nextId`: 요청 문구는 정수 비교용이라 `nextRecurringId`와 같은 꼴 `nextId가 올바르지 않습니다`로 정했다. `nextId`가 없으면 `nextRecurringId`처럼 `maxId + 1`.
- `requireNextId` 삭제: readData가 같은 것을 더 강하게 보장하므로 남기면 검증이 두 벌이 된다. 그것만 쓰던 `filePath` 인자도 함께 지운다.
- 검사를 `validateData`에 두어 백업 읽기와 되돌리기 검증도 같은 규칙을 받는다("반복 규칙과 같은 방식").
