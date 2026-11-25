# U29 플랜: 손상된 데이터 파일 복원

## 지금 상태

- `src/commands/restore.js:31-41`: `readBackup` → `resolveDataPath(options.data)` → `readData(filePath)`로 현재 건수를 센다. 데이터 파일이 깨졌으면 여기서 `DataError`(종료 1). `--yes`여도 `writeData`가 이력용으로 `readData`를 다시 불러(`store.js` `writeData`의 `const before = readData(filePath)`) 또 실패한다.
- `src/store.js`: `loadData(options, usage)`가 `validateDataOption` + `resolveDataPath` + `readData`를 한다. restore는 앞의 둘을 따로 부른다(경로 정하기가 두 벌).
- `src/backup.js:24` `createBackup`: 시각 꼬리표를 `formatLocalDateTime(now).replace(/[-:]/g, '').replace(' ', '-')`로 만들고, 같은 이름이 있으면 `-2`, `-3`을 붙인다.
- `src/report.js` `summarizeMonth`: `TYPES`(수입·지출)만 센다. 이체는 결과에 없다. `src/commands/summary.js`는 분류가 둘 다 비면 `NO_TRANSACTIONS`를 찍는다.
- `src/transaction.js` `listTotals`: list가 쓰는 합계(`transferCount`, `transfer`), `src/listing.js:59`가 `이체 N건 합원` 꼴로 출력.
- 테스트: `test/restore.test.js`(백업 쪽 오류, `--yes` 없음 안내), `test/summary.test.js:218`이 이체만 있는 달을 "거래가 없습니다"로 굳히고 있다(이 단위에서 바꾼다), `test/report.test.js:18-`.

## 재사용과 자리

- 경로: `store.js`에 `dataPath(options, usage)`(= `validateDataOption` + `resolveDataPath`)를 두고 `loadData`가 이것을 부른다. restore도 이것만 부른다(`validateDataOption`·`resolveDataPath` 직접 호출 제거).
- 시각 꼬리표: `format.js`에 `formatFileStamp(date)`(YYYYMMDD-HHMMSS)를 두고 `createBackup`과 새 함수가 같이 쓴다(첫 커밋).
- 복원 업무 로직은 `src/backup.js`의 새 함수 `restoreBackup(filePath, backup, now = new Date())`에 둔다. 값을 돌려준다: `{ brokenPath }`(정상이면 `null`). 명령은 인자 해석·안내·출력만 한다.
- 이력 없이 쓰기: `writeData(filePath, data, null)`이면 이력을 건너뛰게 한다(조건을 `command !== undefined` → `command != null`로). 새 쓰기 함수를 만들지 않는다.
- 이체 합계: `summarizeMonth`가 `transferCount`, `transfer`를 함께 돌려준다. 문구는 `listing.js`와 같은 `${TYPE_LABELS[TRANSFER]} ${n}건 ${formatWon(sum)}`. 두 곳이 같은 문구를 쓰게 되므로 `format.js`에 `formatTransferTotal(count, amount)`로 빼서 listing과 summary가 함께 쓴다.
- 테스트 도우미: `test/helpers.js`의 `tempDir`, `testEnv`, `writeJson`, `currentData`, `transaction`, `runCli`.

## 요구사항

1. `restore <백업> --yes`는 현재 데이터 파일을 읽지 못해도(깨진 JSON, 깨진 레코드, 높은 version) 백업으로 바꾼다. 백업 자체 검사는 지금처럼(백업이 잘못되면 종료 1, 데이터·이력 보존).
2. 그때 깨진 원본은 `<데이터 파일>.broken-<YYYYMMDD-HHMMSS>`로 옮기고, 결과 줄 아래에 `깨진 데이터 파일을 남겨 두었습니다: <경로>`를 한 줄 더한다. 되돌리기 이력에는 남기지 않는다.
3. `--yes` 없는 안내의 현재 건수는 읽지 못하면 `읽을 수 없음`.
4. 데이터 파일 경로는 `loadData`와 같은 함수로 정한다.
5. `summary`: 이체만 있는 달은 수입 0원·지출 0원(차액 0원) 요약과 `이체 <N>건 <합>원` 한 줄.
6. 테스트: 깨진 JSON·깨진 레코드에서 복원 성공과 `.broken-` 파일 내용, `--yes` 없는 `읽을 수 없음`, 이체만 있는 달의 summary.

범위 밖: 깨진 파일 자동 고치기.

## 커밋

### 1. 데이터 경로와 파일 시각 꼬리표를 공용 함수로 뺀다
- `src/store.js`: `export function dataPath(options, usage)`; `loadData`가 이것을 쓴다.
- `src/format.js`: `formatFileStamp(date)`; `src/backup.js` `createBackup`이 이것을 쓴다.
- `src/commands/restore.js`: `dataPath(options, USAGE)` 한 번만 부른다(동작 그대로).
- 테스트: `test/format.test.js`에 `formatFileStamp(new Date(2026, 0, 2, 3, 4, 5))` → `20260102-030405`. 나머지는 기존 테스트가 그대로 통과(동작 변화 없음).
- 확인: `npm test`.

### 2. 깨진 데이터 파일이 있어도 restore가 백업으로 바꾼다
- `src/store.js` `writeData`: `command`가 `null`이면 이력을 쓰지 않는다.
- `src/backup.js` `restoreBackup(filePath, backup, now)`:
  - `readData(filePath)`가 성공하면 지금처럼 `writeData(filePath, backup)`(이력 남김), `{ brokenPath: null }`.
  - `DataError`면 `${filePath}.broken-${formatFileStamp(now)}`로 `renameSync`. 그 이름이 이미 있으면 `-2`, `-3`…을 붙인다(`lstatSync(…, { throwIfNoEntry: false })`로 확인; rename은 덮어쓰므로 확인 없이 하면 앞서 남긴 깨진 파일을 잃는다). 옮기지 못하면 `DataError('깨진 데이터 파일을 옮길 수 없습니다: <경로> (<code>)')`, 데이터 파일은 그대로. 옮긴 뒤 `writeData(filePath, backup, null)`, `{ brokenPath }`.
  - 다른 오류는 그대로 던진다.
- `src/backup.js`에 `currentCount(filePath)`(또는 같은 일을 하는 작은 함수): 건수, 읽지 못하면(`DataError`) `null`. 기존 `countTransactions`와 같은 모양이니 하나로 합칠 수 있으면 합친다(`readBackup`/`readData` 차이만 인자로).
- `src/commands/restore.js`: 안내는 `지금 데이터(${count === null ? '읽을 수 없음' : `거래 ${count}건`})를 백업(거래 ${backupCount}건)으로 바꾸려면 --yes를 붙이세요.`; `--yes`면 `restoreBackup` 호출, 결과 줄 출력 후 `brokenPath`가 있으면 `깨진 데이터 파일을 남겨 두었습니다: ${brokenPath}` 한 줄.
- 테스트(`test/restore.test.js`):
  - 깨진 JSON(`{깨진`)과 깨진 레코드(`currentData({ transactions: [null] })`), 높은 version 각각: `restore --yes` 종료 0, stdout 두 줄(`복원했습니다: …`, `깨진 데이터 파일을 남겨 두었습니다: <dataPath>.broken-…`), 데이터 파일 = 백업 내용, 폴더에서 `.broken-` 파일을 찾아 이름이 `/\.broken-\d{8}-\d{6}$/`이고 내용이 원래 깨진 바이트와 같음, 이력 파일은 생기지 않음(미리 있던 이력은 바이트 그대로).
  - 같은 꼬리표가 이미 있을 때 `-2`로 남는지는 `restoreBackup`에 `now`를 고정해 단위 테스트(`test/backup.test.js`).
  - `--yes` 없이 깨진 데이터: 종료 1, stderr `오류: 지금 데이터(읽을 수 없음)를 백업(거래 0건)으로 바꾸려면 --yes를 붙이세요.`, 데이터 파일 그대로, `.broken-` 파일 없음.
  - 정상 데이터 복원은 지금처럼 이력에 남는지 기존 테스트로 확인.
- 확인: `npm test`, 손으로 `GAGYEBU_DATA=<임시>/d.json`에 `{` 넣고 `bin/gagyebu.js restore <백업> --yes`.

### 3. 이체만 있는 달도 summary가 요약을 보인다
- `src/report.js` `summarizeMonth`: 그 달 이체의 `transferCount`, `transfer`를 함께 돌려준다(`--json`과 웹 API에도 생긴다).
- `src/format.js` `formatTransferTotal(count, amount)` → `이체 N건 합원`; `src/listing.js:59`와 summary가 함께 쓴다.
- `src/commands/summary.js`: 빈 달 판정은 수입·지출 분류와 이체가 모두 없을 때만. 이체가 있으면 `차액` 줄 다음에 `formatTransferTotal` 한 줄(수입·지출이 있어도 이체가 있으면 붙인다; list와 같은 규칙).
- 테스트: `test/summary.test.js:218` 기대를 바꿔 이체만 있는 달 → `2026년 2월\n수입 0원\n지출 0원\n차액 0원\n이체 1건 1,000원\n`(형식은 `formatWon` 실제 출력에 맞춘다). `february` 고정값 텍스트·JSON 기대에 이체 줄과 `transferCount: 1, transfer: 80000` 추가. `test/report.test.js` `summarizeMonth` 기대에 두 필드 추가. 다른 테스트(server, e2e)의 deepEqual이 깨지면 같은 필드만 더한다.
- 확인: `npm test`.

## 점검 항목

- `restore --yes`, 데이터 파일이 깨진 JSON / 깨진 레코드 / 높은 version: 종료 0, 데이터 파일 = 백업, `<데이터 파일>.broken-YYYYMMDD-HHMMSS` 내용 = 원래 바이트, stdout 마지막 줄 `깨진 데이터 파일을 남겨 두었습니다: <절대 경로>`, 이력 파일에 항목이 늘지 않음.
- `restore --yes`, 데이터 정상: 출력·이력 동작이 지금과 같다(`.broken-` 줄 없음).
- `restore --yes`, 데이터 파일 없음: 지금처럼 복원, `.broken-` 없음.
- `restore`, 백업이 잘못됨: 지금처럼 종료 1 `오류: 백업 파일을 읽을 수 없습니다: …`, 데이터·이력·`.broken-` 변화 없음(백업 검사가 데이터 파일 옮기기보다 먼저).
- `restore` `--yes` 없음, 데이터 깨짐: 종료 1, `지금 데이터(읽을 수 없음)를…`, 아무 파일도 바뀌지 않음.
- 같은 초에 두 번 깨진 파일이 남아도 앞 것을 덮어쓰지 않는다(`-2`).
- restore가 `resolveDataPath`·`validateDataOption`을 직접 부르지 않는다(`dataPath`만). `--data ''`는 지금처럼 종료 2.
- `createBackup`과 `.broken-`이 같은 `formatFileStamp`를 쓴다. 꼬리표 만드는 `replace` 코드가 한 곳만 남는다.
- `summary`: 이체만 있는 달 → 수입 0원·지출 0원·차액 0원과 `이체 N건 합원`; 아무것도 없는 달 → 지금처럼 `거래가 없습니다`. `list`와 이체 문구가 같은 함수(`formatTransferTotal`)에서 나온다.
- 명령 모듈에 업무 로직(파일 옮기기, 이체 집계)이 없다.
- 테스트는 임시 폴더만 쓴다.

## 정한 것

- **`--yes` 없는 안내 문구**: `지금 데이터(읽을 수 없음)를 백업(거래 N건)으로…`. 요청이 "현재 건수가 `읽을 수 없음`"이라 `거래 N건` 자리를 통째로 바꾼다.
- **읽지 못함의 범위**: `readData`가 던지는 `DataError` 전부(권한 오류 포함). 파일 없음은 `readData`가 빈 데이터를 돌려주므로 정상 경로다. 권한 오류면 rename도 실패할 가능성이 높고 그때는 옮길 수 없다는 오류로 끝난다(데이터 보존).
- **이름 충돌**: rename은 대상이 있으면 덮어쓰므로 `-2`부터 붙인다(백업 이름 규칙과 같다).
- **이력 건너뛰기 방법**: `writeData(…, null)`. 새 쓰기 함수를 만들지 않는 가장 작은 변경. 남아 있던 이력 파일은 건드리지 않는다(요청은 "남기지 않는다"만 요구).
- **summary의 이체 줄**: 이체만 있는 달뿐 아니라 이체가 있는 모든 달에 붙인다. "list와 어긋나지 않게"를 따르면 list처럼 늘 보이는 쪽이 맞고, 조건이 하나 줄어든다. `--json`에도 `transferCount`, `transfer`를 더한다(집계를 `summarizeMonth` 한 곳에 둔다).
