# U19 플랜: 백업과 복원

## 지금 상태

- `src/store.js`: `readData(filePath)`가 JSON 파싱 → `validateData`(version 검사, `MIGRATIONS`로 올리기, 필드 검사). 파일이 없으면(ENOENT) 빈 초기값을 돌려준다. 오류는 `readError` → `데이터 파일을 읽을 수 없습니다: <경로> (<이유>)`.
- `src/store.js`: `writeData`는 `commandSummary`가 있으면 바꾸기 전 데이터를 `<데이터>.history.json`에 `{ at: toISOString(), command, data }`로 남긴다(U18). `cli.js`가 명령마다 `setCommandSummary(describeCommand(...))`를 부른다.
- `src/commands/undo.js`: `--list` 표와 `되돌렸습니다: <command> (<at>)` 줄에 `at`(UTC ISO)을 그대로 찍는다. `--list --json`도 `at` 그대로.
- `src/input.js` `today()`: 로컬 날짜를 `padStart`로 직접 만든다. `src/format.js`: `formatTable`, `withParticle`.
- `src/commands/export.js`: 파일 쓰기와 `EEXIST` 처리 예시. `test/helpers.js`: `runCli`, `tempDir`, `testEnv`, `writeJson`, `readJson`, `currentData`, `transaction`, `assertUsageError`.

## 재사용과 자리

- 데이터 검사: 백업 읽기는 `readData`와 **같은** `validateData`(JSON, version, 옛 버전 올리기)를 쓴다. `store.js`에서 "텍스트 → 검사된 데이터" 부분을 내부 함수로 빼서 `readData`와 새 `readBackup(filePath)`이 함께 쓴다. 검사 로직을 복사하지 않는다.
- 저장: `restore`는 `writeData(filePath, data)`로 쓴다. 이것만으로 원자적 쓰기와 이력(U18) 기록이 따라와 `undo`가 된다. 별도 이력 코드를 쓰지 않는다.
- 로컬 시각 형식: `src/format.js`에 `formatLocalDateTime(date)` → `YYYY-MM-DD HH:MM:SS`(로컬)를 둔다. `undo`의 표시, 백업 파일 이름(`YYYYMMDD-HHMMSS`는 이 값에서 `-`·`:` 지우고 공백을 `-`로), `input.js` `today()`(앞 10자)가 이것 하나를 쓴다.
- 새 업무 로직은 `src/backup.js`(값을 돌려주는 공용 모듈): `backupDirectory(dataPath, dirOption)`, `createBackup(dataPath, directory, now = new Date())` → `{ path, count }`, `listBackups(directory)` → `[{ name, size, count | null }]`(새것부터). 명령 모듈 `src/commands/backup.js`, `src/commands/restore.js`는 인자 해석과 출력만.
- 인자: `parseOptions`, `parseNonemptyOption`(`--dir`), `validateDataOption`/`resolveDataPath`, `unexpectedArgument`, `UsageError`/`DataError`. 표: `formatTable`. 거래 수: `data.transactions.length`.
- 테스트: `test/helpers.js`의 도우미만 쓴다. 새 도우미가 두 파일 이상에 필요하면 `helpers.js`에 둔다.

## 요구사항(완료 조건)

1. `backup [--dir <폴더>]`: 데이터 파일을 `<폴더>/gagyebu-<YYYYMMDD-HHMMSS>.json`으로 복사. 기본 폴더는 데이터 파일 옆 `backups/`(없으면 만든다). 데이터 파일이 없으면 `오류: 백업할 데이터 파일이 없습니다`, 종료 1. 같은 초에 두 번이면 `-2`, `-3`… 출력 `백업했습니다: <경로> (거래 <N>건)`.
2. `backup --list [--dir <폴더>]`: 백업 파일을 새것부터 이름, 크기, 거래 수(읽지 못하면 `읽을 수 없음`)로 보인다.
3. `restore <백업 파일> [--yes]`: 백업을 데이터 읽기와 같은 검사(JSON, version, 옛 버전 올리기)로 확인한 뒤 데이터 파일을 바꾼다. 확인 실패 시 데이터 파일을 건드리지 않고 종료 1. `--yes`가 없으면 바꾸지 않고 `지금 데이터(거래 <N>건)를 백업(거래 <M>건)으로 바꾸려면 --yes를 붙이세요.` 종료 1.
4. `restore`는 되돌리기 이력에 남아 `undo`로 복원 전으로 돌아간다.
5. `undo --list`와 `되돌렸습니다` 줄의 시각은 로컬 `YYYY-MM-DD HH:MM:SS`. 이력 파일의 `at` 저장 형식(UTC ISO)은 그대로. 백업 파일 이름 시각도 로컬.
6. 테스트: 파일 이름과 충돌, 목록 정렬, 깨진 백업 거부와 원본 보존, `--yes` 없이 거부, 복원 뒤 undo.

범위 밖: 자동 백업, 오래된 백업 지우기, 압축.

## 커밋

### 1. 시각을 로컬 `YYYY-MM-DD HH:MM:SS`로 보이는 형식 함수를 더하고 undo 표시에 쓴다

- 파일: `src/format.js`(`formatLocalDateTime`), `src/input.js`(`today()`가 `formatLocalDateTime(new Date()).slice(0, 10)`을 쓰게), `src/commands/undo.js`(표와 `되돌렸습니다` 줄), `test/format.test.js`, `test/undo.test.js`.
- `at`이 날짜로 해석되지 않으면(`Number.isNaN(new Date(at).getTime())`) 저장된 문자열을 그대로 보인다.
- 테스트:
  - `format.test.js`: `formatLocalDateTime(new Date(2026, 0, 2, 3, 4, 5))` → `2026-01-02 03:04:05`(로컬 생성자라 TZ와 무관), 한 자리 월·일·시·분·초 0 채움.
  - `undo.test.js`: 기존 기대값(`at` 그대로)을 로컬 형식으로 고친다. `testEnv(dir, { TZ: 'Asia/Seoul' })`로 이력 `at: '2026-01-01T00:00:00.000Z'` → 표와 `되돌렸습니다` 줄에 `2026-01-01 09:00:00`. `--list --json`의 `at`은 저장값 그대로임을 확인. 해석 안 되는 `at`은 그대로 보인다.
  - `input.test.js`의 `today` 테스트가 그대로 통과.
- 확인: `npm test`.

### 2. 데이터 읽기와 같은 검사로 백업 파일을 읽는 함수를 store에 더한다

- 파일: `src/store.js`, `test/store.test.js`.
- `readData`의 "JSON 파싱 + `validateData`" 부분을 내부 함수(예: `parseDataText(filePath, text, label)`)로 빼고, `readBackup(filePath)`을 내보낸다. `readBackup`은 파일이 없으면 초기값이 아니라 오류. 오류 문구 `백업 파일을 읽을 수 없습니다: <경로> (<이유>)`(이유는 `readData`와 같음: `ENOENT`, `JSON 형식이 잘못되었습니다`, `version이 올바르지 않습니다: …`, `지원하지 않는 version입니다: …`, 필드 오류).
- 테스트: 옛 버전(1) 백업을 올려 읽는다, 깨진 JSON·없는 파일·미래 version·잘못된 거래 → `DataError`와 위 문구. 기존 `readData` 테스트 전부 통과(문구 바뀌지 않음).
- 확인: `npm test`.

### 3. 데이터 파일을 시각이 붙은 백업으로 남기는 backup 명령을 더한다

- 파일: `src/backup.js`(새), `src/commands/backup.js`(새, `order = 106`), `test/backup.test.js`(새).
- `backup.js`:
  - `backupDirectory(dataPath, dir)`: `dir ?? path.join(path.dirname(dataPath), 'backups')`, 상대 경로는 현재 폴더 기준으로 `path.resolve`.
  - `createBackup(dataPath, directory, now = new Date())`: 데이터 파일 없음 → `DataError('백업할 데이터 파일이 없습니다')`. 거래 수는 `readData(dataPath)`(깨진 데이터면 그 오류, 종료 1, 백업 파일 만들지 않음). `mkdirSync(recursive)` 후 `copyFileSync(src, target, constants.COPYFILE_EXCL)`; `EEXIST`면 `-2`, `-3`…으로 다시. 원본 바이트 그대로 복사(올리기 안 함). 돌려줌 `{ path, count }`.
  - `listBackups(directory)`: 폴더가 없으면 `[]`. 이름이 `^gagyebu-(\d{8}-\d{6})(?:-(\d+))?\.json$`인 파일만. (시각, 번호[없으면 1]) 내림차순 — 문자열 역순 정렬은 `-2`를 기본보다 뒤에 놓으므로 쓰지 않는다. 각 항목 `{ name, size(바이트), count }`, `readBackup` 실패면 `count: null`.
- 명령: `사용법: gagyebu backup [--list] [--json] [--dir <폴더>] [--data <경로>]`. 옵션 values `dir`, `data`; flags `list`, `json`, `help`. 남는 인자 → 사용법 오류. `--json`은 `--list`와 함께만(undo와 같은 문구 `--json은 --list와 함께 써야 합니다`).
  - 만들기 출력: `백업했습니다: <절대 경로> (거래 <N>건)`.
  - 목록 출력: `formatTable([['이름', '크기', '거래'], ...])`, 크기 `1,234B`(`toLocaleString('en-US')`+`B`), 거래 `<N>건` 또는 `읽을 수 없음`, 크기·거래 열 오른쪽 정렬. 백업이 없으면 `백업이 없습니다.` 종료 0. `--json`: `[{ name, size, transactions }]`(못 읽으면 `transactions: null`).
  - backup은 데이터 파일을 바꾸지 않으므로 이력에 남지 않는다.
- 테스트(`test/backup.test.js`):
  - `createBackup`을 고정 `now = new Date(2026, 10, 26, 9, 5, 7)`로 세 번 → `gagyebu-20261126-090507.json`, `-2`, `-3`; 내용이 원본과 바이트 같다.
  - CLI `backup`: 기본 폴더 `<데이터 옆>/backups/` 생성, 출력 줄 형식(정규식으로 이름 확인), 거래 N건. `--dir`로 다른 폴더.
  - 데이터 파일 없음 → 종료 1, `오류: 백업할 데이터 파일이 없습니다`, `backups/` 만들지 않음.
  - `--list` 정렬: 서로 다른 시각 파일 두 개 + 같은 초의 `-2`·`-3` + 깨진 백업 + 패턴 밖 파일(`notes.txt`) → 새것부터 `-3`, `-2`, 기본, 옛것; 깨진 것 `읽을 수 없음`; 패턴 밖 제외. `--json`도 같은 순서.
  - 빈/없는 폴더 → `백업이 없습니다.`. 사용법 오류(모르는 옵션, 남는 인자, `--dir ''`, `--json`만) → 종료 2.
- 확인: `npm test`, 임시 폴더에서 `GAGYEBU_DATA=… node bin/gagyebu.js backup` 두 번 → `-2` 확인.

### 4. 백업으로 데이터를 되살리는 restore 명령을 더한다

- 파일: `src/commands/restore.js`(새, `order = 107`), `test/restore.test.js`(새).
- 흐름: 인자 하나(백업 경로) 필수 → `readBackup`(실패면 그 오류, 종료 1, 데이터·이력 파일 그대로) → `readData(데이터 경로)`로 지금 거래 수 → `--yes` 없으면 `DataError('지금 데이터(거래 N건)를 백업(거래 M건)으로 바꾸려면 --yes를 붙이세요.')` 종료 1 → 있으면 `writeData(데이터 경로, 올린 백업 데이터)` → `복원했습니다: <백업 경로> (거래 <M>건)`.
- 사용법: `사용법: gagyebu restore <백업 파일> [--yes] [--data <경로>]`. 인자 없음 `백업 파일이 없습니다`, 둘 이상이면 `unexpectedArgument`, 모르는 옵션 → 종료 2.
- 테스트(`test/restore.test.js`):
  - 깨진 백업(깨진 JSON, 미래 version, 잘못된 거래, 없는 파일) → 종료 1, stderr `오류: 백업 파일을 읽을 수 없습니다: …`, 데이터 파일 바이트 그대로, 이력 파일 생기지 않음/그대로.
  - `--yes` 없이 → 종료 1, stderr 위 문구(N, M 숫자 확인), 데이터·이력 그대로.
  - `--yes` → 데이터가 백업 내용(현재 버전으로 올린 것, version 1 백업으로 확인)이 된다. 이어 `undo` → 복원 전 데이터와 같고 `되돌렸습니다: restore <경로> --yes (…)`.
  - `backup` → `add` → `restore <백업> --yes` 왕복으로 거래 수가 되돌아온다.
  - 사용법 오류 → 종료 2.
- 확인: `npm test`.

## 점검 항목

- `backup`: 데이터 파일 없음 → 종료 1, stderr `오류: 백업할 데이터 파일이 없습니다` 한 줄, 폴더·파일을 만들지 않는다.
- `backup`: 이름은 로컬 시각 `gagyebu-YYYYMMDD-HHMMSS.json`; 같은 이름이 있으면 덮어쓰지 않고(`COPYFILE_EXCL`) `-2`, `-3`…; 백업 내용은 데이터 파일과 바이트 같다.
- `backup`: 출력 `백업했습니다: <경로> (거래 <N>건)`, 종료 0. 데이터 파일과 이력 파일을 바꾸지 않는다.
- `backup --list`: 새것부터(같은 초면 번호 큰 것 먼저), 열 이름·크기·거래, 못 읽는 백업은 `읽을 수 없음`, 패턴 밖 파일 제외, 표 칸 맞춤. `--json`은 같은 순서의 배열.
- `backup`·`restore`: 모르는 옵션·남는 인자·빈 `--dir`/`--data`·빠진 백업 인자 → 종료 2, stderr `오류: …`와 해당 명령 사용법 한 줄. `--help` → 사용법, 종료 0.
- `restore`: 백업 검사는 `readData`와 같은 `validateData`를 거친다(검사 코드 복사 없음). 실패 시 데이터·이력 파일 바이트 그대로, 종료 1, `오류: 백업 파일을 읽을 수 없습니다: <경로> (<이유>)`.
- `restore`: `--yes` 없으면 아무 파일도 바꾸지 않고 종료 1, 문구 `지금 데이터(거래 <N>건)를 백업(거래 <M>건)으로 바꾸려면 --yes를 붙이세요.`
- `restore --yes`: `writeData`로 쓰고 이력에 항목 하나가 생긴다; `undo` 한 번으로 복원 전 데이터로 돌아간다. 옛 버전 백업은 현재 version으로 올린 데이터가 저장된다.
- `undo`: `--list` 표와 `되돌렸습니다` 줄의 시각은 로컬 `YYYY-MM-DD HH:MM:SS`; 이력 파일의 `at`은 계속 `toISOString()`; `--list --json`의 `at`은 저장값 그대로.
- 공용 모듈: 업무 로직은 `src/backup.js`·`src/store.js`에 있고 명령 모듈은 인자 해석과 출력만 한다. 로컬 시각 형식은 `formatLocalDateTime` 하나(`today()`도 사용).
- 사용자 문구는 합니다체, 테스트는 임시 폴더만 쓴다, `npm test` 통과.

## 정한 것

- `--yes` 없이 거부하는 문구는 오류이므로 stderr에 `오류: ` 앞붙임으로 낸다(종료 1이라 SPEC의 오류 관례를 따름). 문구는 요청 그대로(끝 마침표 포함).
- 백업 읽기 오류 문구는 `백업 파일을 읽을 수 없습니다: <경로> (<이유>)`. `readData` 문구를 쓰면 데이터 파일이 깨진 것처럼 읽히기 때문.
- 백업할 데이터가 깨져 있으면 거래 수를 셀 수 없으므로 `readData` 오류로 종료 1, 백업을 만들지 않는다. 깨진 파일 구출은 범위 밖.
- 지금 데이터 파일이 깨져 있으면 `restore`도 `readData`/`writeData`(이력)에서 실패한다. undo로 돌아갈 상태를 남겨야 하므로 U18 동작을 따르고 우회하지 않는다.
- 지금 데이터 파일이 없으면 N=0으로 보고 복원한다(`readData` 초기값).
- 백업은 원본 바이트 복사(올리기 없이), 복원은 올린 데이터 저장. 요청 문구("복사", "옛 버전 올리기")를 그대로 따른 것.
- `backup --list`에 `--json`을 둔다(SPEC: 목록을 내는 명령은 `--json`). 크기는 바이트 `1,234B`.
- 시각 테스트: 파일 이름은 `createBackup`에 `now`를 넘겨 고정한다(시계 환경 변수를 새로 만들지 않는다). CLI 시각 표시는 `TZ` 환경 변수로 고정.
- `undo --list --json`의 `at`은 기계 판독용이라 저장값(UTC ISO) 그대로 둔다. 해석 안 되는 `at`은 원문을 보인다.
- 명령 순서: `backup` 106, `restore` 107(undo 105 다음).
