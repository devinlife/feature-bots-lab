# U18 되돌리기 — 구현 플랜

## 지금 상태

- `src/store.js`: `loadData`/`readData`가 데이터를 읽고 검증한다. `writeData(filePath, data)`는 같은 폴더 임시 파일(`.gagyebu-<uuid>.tmp`, 0o600, 기존 권한 보존)에 쓰고 rename하는 원자적 쓰기다. 실패하면 임시 파일을 지우고 `DataError`.
- 데이터를 바꾸는 명령은 모두 `writeData`를 부른다: `add`, `edit`, `rm`, `category`(2곳, 분기별), `budget`(2곳, 분기별), `import`(더할 것이 있을 때만). 한 번 실행에 최대 한 번이다. 읽기 명령(`list`, `search`, `summary`, `stats`, `report`, `export`, `serve`, `help`)은 부르지 않는다.
- `src/cli.js` `run(argv)`가 명령 이름을 고르고 `commands[name].run(args, …)`를 부른다. 오류는 `reportError`가 `오류: …`로 찍는다(UsageError 2, DataError 1).
- 명령 등록은 `src/registry.js`(파일만 두면 등록). `test/cli.test.js`는 명령 파일과 `order` 중복을 확인하고, help 출력은 `commands`에서 만들어 비교하므로 새 명령도 자동으로 포함된다.
- SPEC "기능(끝 모습)"에 "되돌리기"가 있다. 계좌·이체·반복 거래 명령은 아직 없지만 `writeData`만 거치면 나중에 자동으로 기록된다.

## 재사용과 자리

- 원자적 쓰기: `writeData`의 본문을 `store.js` 안의 `writeJsonFile(filePath, value, label)`로 빼고, 데이터와 이력 둘 다 이것을 쓴다(오류 문구 `<label>을 쓸 수 없습니다: <경로> (<원인>)`, label은 `데이터 파일`·`이력 파일`). 새 원자적 쓰기 코드를 따로 만들지 않는다.
- 이력 읽기·기록·꺼내기는 `src/store.js`에 둔다(데이터 파일 옆 파일이고 `writeData`가 부르므로 같은 모듈. 따로 빼면 store↔history 순환 import가 생긴다).
  - `historyPath(filePath)` → `${filePath}.history.json`
  - `readHistory(filePath)` → 항목 배열(파일 없으면 `[]`). 깨졌으면 `DataError('이력 파일을 읽을 수 없습니다: <경로> (<원인>)')`. 올바른 모양: 배열, 각 항목이 `at`(문자열), `command`(문자열), `data`(null 아닌 객체·배열 아님).
  - `popHistory(filePath)` → 가장 최근 항목을 돌려주고 나머지를 `writeJsonFile`로 쓴다(없으면 `null`). undo 명령은 이것과 데이터 복원만 한다.
  - `setCommandSummary(text)` / `describeCommand(argv)`: 지금 실행 중인 명령 요약을 모듈 상태로 둔다. `describeCommand`는 인자를 공백으로 잇되, 비었거나 공백·따옴표·제어 문자가 있는 인자는 `JSON.stringify`로 감싼다(예 `add 12000 --category 식비`, `add 5000 --memo "점심 값"`).
- `writeData(filePath, data)`: 요약이 정해져 있으면(=CLI에서 실행 중) 저장 전에 `readData(filePath)`로 바꾸기 전 상태를 읽어 `{ at: new Date().toISOString(), command, data }`를 이력 끝에 붙이고 최근 20개만 남겨 쓴 뒤, 데이터를 쓴다. 요약이 없으면(라이브러리 직접 호출, 기존 store 테스트) 이력을 남기지 않는다. 이력이 깨졌으면 stderr에 경고 한 줄을 쓰고 `[]`에서 새로 시작한다. **명령 모듈은 하나도 고치지 않는다.**
- `src/cli.js`: 명령을 부르기 직전에 `setCommandSummary(describeCommand([command, ...args]))` 한 줄. `undo` 명령은 데이터 복원에 `writeData`가 아니라 `writeJsonFile`을 써서 이력을 남기지 않는다.
- 표 출력은 `src/format.js`의 `formatTable(rows, { right })`, 옵션 해석은 `parseOptions`, `--data` 검증은 `validateDataOption`/`resolveDataPath`, 오류는 `UsageError`/`unexpectedArgument`/`DataError`.
- 테스트 도우미는 `test/helpers.js`의 `runCli`, `tempDir`, `testEnv`, `readJson`, `writeJson`, `assertUsageError`. 새 도우미가 필요하면 거기에 더한다.

## 요구사항

1. 데이터를 바꾸는 모든 명령은 저장하기 전에 바꾸기 전 상태를 데이터 파일 옆 `<데이터 파일 이름>.history.json`에 남긴다. 최근 20개까지, 항목은 `{ at, command, data }`, `command`는 사람이 읽는 명령 요약(예 `add 12000 --category 식비`).
2. 이력은 저장소의 쓰기 함수(`writeData`) 한 곳에서 남긴다. 명령마다 따로 넣지 않는다. 읽기만 하는 명령은 이력을 남기지 않는다.
3. `undo`: 가장 최근 항목의 `data`로 데이터 파일을 되돌리고 그 항목을 이력에서 뺀다. 출력 `되돌렸습니다: <command> (<at>)`. 이력이 없으면 `되돌릴 것이 없습니다.` 종료 0. `undo` 자신은 이력을 남기지 않는다.
4. `undo --list`: 최근 항목을 새것부터 번호, 시각, 명령 요약으로 보인다.
5. 이력 파일이 깨졌으면 `undo`는 종료 1로 알리고, 다른 명령은 이력을 새로 시작하며 stderr에 경고 한 줄.
6. 이력 쓰기도 원자적 쓰기를 쓴다.
7. 테스트: 여러 명령 뒤 차례로 되돌리기, 20개 상한, 읽기 명령은 이력 없음, 깨진 이력, `--list`.

## 커밋

### 1. 데이터를 저장할 때 바꾸기 전 상태를 이력에 남긴다

- 바꿀 파일: `src/store.js`(`writeJsonFile` 추출, `historyPath`, `readHistory`, `setCommandSummary`, `describeCommand`, `writeData`에서 이력 기록), `src/cli.js`(명령 요약 설정 한 줄)
- 테스트: 새 `test/history.test.js`
  - `add` 두 번과 `budget` 한 번 뒤 이력 파일에 3개, 오래된 것부터, 각 `command`가 실행한 명령 요약이고 `data`가 그 명령 직전 데이터 파일 내용과 같다(첫 `add`의 `data`는 파일이 없을 때의 초기값).
  - 21번 쓰면 20개만 남고 가장 오래된 항목이 빠진다.
  - 읽기 명령(`list`, `summary`, `export`, `--help` 하나 이상)과 실패한 쓰기 명령(사용법 오류)은 이력 파일을 만들지도 바꾸지도 않는다.
  - 깨진 이력(JSON 아님, 배열 아님, 항목 모양 틀림 중 둘 이상)에서 `add`는 종료 0, 데이터는 저장되고, stderr는 `경고: 이력 파일이 깨져 새로 시작합니다: <경로> (<원인>)` 한 줄, 이력은 새 항목 1개.
  - 공백 있는 인자는 따옴표로 감싸 요약된다(`describeCommand` 단위 테스트).
  - 기존 `test/store.test.js`의 `writeData` 직접 호출은 이력 파일을 만들지 않는다(기존 테스트가 그대로 통과).
- 확인: `npm test`

### 2. 바로 앞 상태로 되돌리는 undo 명령을 더한다

- 바꿀 파일: 새 `src/commands/undo.js`(`name='undo'`, `order=105`, `summary='마지막으로 바꾼 데이터를 되돌립니다.'`), `src/store.js`(`popHistory`)
- 사용법: `사용법: gagyebu undo [--list] [--json] [--data <경로>]`. `--json`은 `--list`와 함께만 쓴다(SPEC: 목록을 내는 명령은 `--json`).
- 테스트: 새 `test/undo.test.js`
  - `add`, `add`, `budget` 뒤 `undo` 세 번: 매번 출력이 `되돌렸습니다: <그 명령 요약> (<at>)`이고 데이터 파일이 그 명령 직전 상태와 같으며 이력이 하나씩 준다. 네 번째는 `되돌릴 것이 없습니다.` 종료 0.
  - `undo`는 이력 항목을 더하지 않는다(되돌린 뒤 이력 개수 = 전 개수 − 1).
  - `undo --list`: 새것부터 `1`, `2`, …와 시각, 명령 요약이 표로 나온다. 이력이 없으면 `되돌릴 것이 없습니다.`. `--list --json`은 새것부터 `[{ "at", "command" }]`(데이터는 빼고), 없으면 `[]`.
  - 깨진 이력: `undo`와 `undo --list` 모두 종료 1, stderr `오류: 이력 파일을 읽을 수 없습니다: <경로> (<원인>)`, 데이터와 이력 파일은 그대로.
  - 사용법 오류: 남는 인자, 모르는 옵션, `--list` 없는 `--json`, 빈 `--data` → 종료 2와 사용법 한 줄.
  - `undo --help` → 사용법, 종료 0.
- 확인: `npm test`, 임시 `GAGYEBU_DATA`로 `bin/gagyebu.js add 12000 --category 식비` → `undo --list` → `undo` 손으로 한 번.

## 점검 항목

- `writeData`: CLI에서 실행된 명령이 저장할 때만 이력을 남긴다. 저장 전 상태(`readData` 결과)가 `data`, `at`은 ISO 시각, `command`는 `describeCommand([명령, ...인자])`. 이력 쓰기 → 데이터 쓰기 순서(이력 쓰기 실패 시 데이터는 그대로, 종료 1).
- 이력 파일: 경로 `<데이터 파일>.history.json`, 최대 20개, 오래된 것부터 저장, `writeJsonFile`(임시 파일 + rename, 0o600)로만 쓴다. 다른 쓰기 경로가 없다.
- 명령 모듈(`add`, `edit`, `rm`, `category`, `budget`, `import`)에 이력 관련 코드가 한 줄도 없다. 읽기 명령은 이력 파일을 만들거나 바꾸지 않는다.
- 깨진 이력: 쓰기 명령은 종료 코드를 바꾸지 않고 stderr에 `경고: …` 한 줄만 더한 뒤 새 이력으로 시작한다. `undo`/`undo --list`는 `오류: 이력 파일을 읽을 수 없습니다: …` 종료 1, 아무 파일도 바꾸지 않는다.
- `undo`: 데이터 복원은 `writeJsonFile`로(이력 기록 없음), 그 다음 `popHistory`로 줄인 이력을 쓴다. 출력 `되돌렸습니다: <command> (<at>)`, 비었으면 `되돌릴 것이 없습니다.` 종료 0.
- `undo`: 모르는 옵션·남는 인자·`--list` 없는 `--json`·빈 `--data` → 종료 2, stderr `오류: …`와 사용법 한 줄. 문구는 합니다체.
- `undo --list`: 새것부터 번호·시각·명령 요약, `formatTable`로 칸 맞춤. `--json`은 `at`, `command`만.
- `test/cli.test.js`의 명령 등록·order 중복·help 출력 테스트가 그대로 통과한다(order 105는 비어 있다).
- 테스트는 임시 폴더의 데이터 파일만 쓴다.

## 정한 것

- **요약 전달 방식**: 명령 모듈을 고치지 않으려고 `cli.js`가 실행 직전 모듈 상태로 요약을 정하고 `writeData`가 그것을 읽는다. 요약이 없으면(직접 호출) 이력을 남기지 않아 기존 store 테스트와 라이브러리 사용이 바뀌지 않는다.
- **요약 문자열**: 명령 이름과 인자를 그대로 잇는다(`--data` 경로도 포함). 공백·따옴표·제어 문자가 있거나 빈 인자만 `JSON.stringify`로 감싸 한 줄을 유지한다.
- **바꾸기 전 상태**: `readData`로 다시 읽은 값(옛 버전이면 올린 값, 파일이 없으면 초기값)을 저장한다. 되돌리면 그 값이 파일로 쓰인다. 파일이 없던 상태로 되돌리면 초기값 파일이 남는다(파일 삭제는 하지 않는다).
- **쓰는 순서**: 이력 먼저, 데이터 나중("저장하기 전에"). 데이터 쓰기가 실패하면 이력에 현재와 같은 항목이 하나 남을 수 있고, 그 undo는 아무것도 바꾸지 않는 되돌리기가 된다. 받아들인다.
- **undo 순서**: 데이터 복원 먼저, 이력 줄이기 나중. 이력 쓰기가 실패해도 데이터는 이미 되돌려졌고 같은 항목을 다시 undo하면 같은 상태가 된다(안전).
- **시각**: `new Date().toISOString()`(UTC). 형식이 고정이라 표 칸이 맞는다.
- **깨진 이력 판정**: JSON 아님, 배열 아님, 항목의 `at`·`command`가 문자열 아님, `data`가 객체 아님. `data` 내부는 검증하지 않는다(되돌린 뒤 다음 명령의 `readData`가 검증한다).
- **`--list --json`**: SPEC의 "목록을 내는 명령은 `--json`" 관례를 따라 더한다. 데이터 본문은 빼고 `at`, `command`만.
- **order 105**: `budget`(100)과 `serve`(110) 사이.
