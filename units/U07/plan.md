# U07 분류 관리 — 구현 플랜

## 지금 상태

- `src/store.js`: `CURRENT_VERSION = 1`. `readData`는 ENOENT면 `{ version, nextId: 1, transactions: [] }`, version이 정수가 아니거나 1 미만·현재보다 크면 `DataError`. 옛 버전을 올리는 코드는 아직 없다. `writeData`는 임시 파일 + rename.
- `src/cli.js`: `commands` 맵(help·add·list·edit·rm)에 모듈을 걸고 `run(args, { commands })`로 넘긴다. `help`는 각 모듈의 `summary`로 목록을 낸다.
- `src/commands/add.js`·`edit.js`: `--category`는 빈 값만 사용법 오류로 막고 아무 이름이나 받는다. `add` 기본 분류는 `기타`. `edit`은 `Object.assign(transaction, changes)`.
- 도우미: `parseOptions(argv, { values, flags })`(options.js), `UsageError(message, usage)`·`DataError`(errors.js, cli가 종료 2/1로 바꾼다), `formatTable(rows, { right })`(format.js, 한글 두 칸 폭), `resolveDataPath`.
- 테스트는 `spawnSync`로 `bin/gagyebu.js`를 임시 폴더 데이터로 돌린다(test/add.test.js의 `fixture` 꼴). 기존 픽스처는 `version: 1`이고 `edit.test.js`가 등록되지 않은 분류(`생활비`, `월급` 등)를 쓴다.

## 요구사항

1. 데이터 최상위에 `categories: { "expense": [...], "income": [...] }`. 기본값 지출 `식비, 교통, 주거, 통신, 생활, 의료, 문화, 기타`, 수입 `급여, 용돈, 기타`.
2. `CURRENT_VERSION = 2`. 버전 1 파일을 읽으면 기본 분류에 그 파일 거래가 쓰는 분류를 구분별로 더해(기본 뒤, 처음 나온 순서, 중복 없이) `version: 2`로 올린다. 저장은 다음 쓰기 때. 거래 데이터는 바뀌지 않는다. 새 파일(ENOENT)도 버전 2 + 기본 분류.
3. `category list [--type expense|income] [--json]`: 구분별 목록과 분류마다 거래 수.
4. `category add <이름> [--type expense|income]`(기본 expense): 이미 있으면 `오류: 이미 있는 분류입니다: <이름>` 종료 1. 이름은 앞뒤 공백을 빼고 1~20자, 비면 사용법 오류(종료 2).
5. `category rm <이름> [--type …]`: 그 구분·분류를 쓰는 거래가 있으면 `오류: <N>건의 거래가 쓰는 분류입니다: <이름>` 종료 1. 없는 분류는 종료 1.
6. `add`·`edit`: 거래 구분에 등록되지 않은 분류면 `오류: 없는 분류입니다: <이름> (gagyebu category add로 더하세요)` 종료 1. `--category` 없이 `add`하면 `기타`.
7. 테스트: 버전 1 올리기, 각 하위 명령, 거래 명령의 분류 검사, 오류 종료 코드.

## 커밋

### 1. 데이터 스키마를 버전 2로 올리고 분류 목록을 둔다

- 바꿀 파일: `src/store.js`, `test/store.test.js`, 기존 명령 테스트 픽스처(필요한 곳만).
- 내용:
  - `DEFAULT_CATEGORIES`를 store.js에 둔다(내보냄). `CURRENT_VERSION = 2`.
  - ENOENT → `{ version: 2, nextId: 1, categories: <기본값 복사>, transactions: [] }`. 매번 새 배열(공유 참조 금지, `structuredClone`).
  - `version === 1` → `categories`를 기본값 복사본으로 만들고, `transactions`가 배열이면 `type`이 `expense`·`income`이고 `category`가 비지 않은 문자열인 거래마다 그 구분 목록에 없으면 뒤에 더한다. `version = 2`. 거래 객체는 건드리지 않는다.
  - `version === 2`인데 `categories`가 `{ expense: string[], income: string[] }` 꼴이 아니면 `DataError` `데이터 파일을 읽을 수 없습니다: <경로> (categories가 올바르지 않습니다)`.
  - 읽기만 하는 명령(`list`)은 쓰지 않으므로 파일은 버전 1로 남는다(요청대로 다음 쓰기 때 저장).
- 테스트(store.test.js):
  - 없는 파일 → 버전 2 + 기본 분류, 두 번 읽은 결과가 서로 다른 객체.
  - 버전 1 파일(지출 `커피`, 수입 `월급`, 기본에 있는 `식비` 거래 포함) → `version 2`, 지출 = 기본 8개 + `커피`, 수입 = 기본 3개 + `월급`, 중복 없음, `transactions`·`nextId`는 원본과 deepEqual. 읽기만으로는 파일 내용이 그대로인지.
  - 버전 2인데 `categories` 없음/배열 아님/항목이 문자열 아님 → DataError 메시지.
  - `지원하지 않는 version입니다` 케이스는 `CURRENT_VERSION + 1`(=3)로 기대값을 맞춘다.
- 기존 테스트: 버전 1 픽스처는 올리기로 계속 통과해야 한다. 쓰기 뒤 파일을 deepEqual로 비교하는 곳은 `version: 2`·`categories`를 기대값에 반영한다.
- 확인: `npm test`.

### 2. add와 edit이 등록된 분류만 받는다

- 바꿀 파일: `src/commands/add.js`, `src/commands/edit.js`, (공용 검사 한 함수를 둘 곳: `src/store.js` 또는 새 `src/category.js` 중 하나, 커밋 3에서도 쓴다), `test/add.test.js`, `test/edit.test.js`.
- 내용:
  - `add`: 읽은 뒤 `data.categories[type]`에 `category`가 없으면 `DataError('없는 분류입니다: <이름> (gagyebu category add로 더하세요)')`. 쓰지 않는다.
  - `edit`: `--type` 또는 `--category`가 주어지면 바뀐 뒤의 (구분, 분류) 조합으로 검사한다. `--type`만 바꿔 기존 분류가 새 구분에 없는 경우도 같은 오류(메시지의 이름은 기존 분류).
  - 오류일 때 파일은 바뀌지 않는다.
- 테스트:
  - add: 기본(`--category` 없음) → `기타`로 저장. 등록된 수입 분류(`--type income --category 급여`) 성공. 없는 분류 → 종료 1, stdout 빈, stderr 정확히 `오류: 없는 분류입니다: 커피 (gagyebu category add로 더하세요)\n`, 파일 그대로. 지출에만 있는 분류를 `--type income`으로 → 같은 오류.
  - edit: 없는 분류로 → 종료 1, 파일 그대로. `--type`만 바꿔 새 구분에 없는 분류가 되면 → 종료 1. 등록된 분류로 바꾸기 성공.
  - 기존 edit 테스트가 `생활비`·`월급` 같은 미등록 분류로 바꾸는 곳은 픽스처 `categories`에 그 이름을 넣거나 기본 분류로 바꾼다(검증 의도는 유지).
- 확인: `npm test`.

### 3. category 명령으로 분류를 보고 더하고 지운다

- 바꿀 파일: `src/commands/category.js`(새), `src/cli.js`(`commands`에 `category` 추가, `rm` 뒤), `test/category.test.js`(새), `test/cli.test.js`(help 목록 기대값이 있으면).
- 사용법 줄:
  - `사용법: gagyebu category list [--type expense|income] [--json] [--data <경로>]`
  - `사용법: gagyebu category add <이름> [--type expense|income] [--data <경로>]`
  - `사용법: gagyebu category rm <이름> [--type expense|income] [--data <경로>]`
  - 하위 명령이 없거나 모를 때: `사용법: gagyebu category list|add|rm [인자] [--옵션 값]`. `category --help`는 위 세 줄을 출력하고 종료 0. 하위 명령의 `--help`는 그 한 줄.
- 동작:
  - `list`: 텍스트는 `formatTable`로 `구분  분류  거래` 머리 + 행(`지출  식비  3건`), 지출 먼저, 등록 순서. 거래 수는 같은 구분·같은 분류의 거래 수. `--type`이면 그 구분만. `--json`은 `{ "expense": [{ "name": "식비", "count": 3 }, …], "income": [...] }`, `--type`이면 그 키만. 쓰지 않는다.
  - `add`: 이름을 trim해 저장. 확인 줄 `분류를 더했습니다: 지출 식비`(수입은 `수입`).
  - `rm`: 이름 trim 뒤 찾는다. 없으면 `DataError('없는 분류입니다: <이름>')`. 쓰는 거래 N>0이면 `<N>건의 거래가 쓰는 분류입니다: <이름>`. 성공 시 `분류를 지웠습니다: 지출 식비`.
  - 이름 검사(add·rm 공통): 인자 없음 → 사용법 오류 `분류 이름이 없습니다`. trim 뒤 0자 또는 21자 이상(코드 포인트 기준 `[...name].length`) → 사용법 오류 `분류 이름은 앞뒤 공백을 뺀 1~20자여야 합니다: <입력>`. 남는 인자 → `예상하지 않은 인자 <값>`.
- 테스트(category.test.js, add.test.js의 fixture 꼴):
  - list: 빈 데이터(없는 파일) → 기본 분류 전부 `0건`, `--type income` → 수입만, `--json` 구조와 count, 거래 수 집계(같은 이름이 지출·수입에 있을 때 구분별로 따로 센다: `기타`).
  - list가 버전 1 파일에서 올린 분류(거래가 쓰던 `커피`)를 보여 주고 파일은 그대로.
  - add: 성공 후 파일 `categories.expense` 끝에 추가, `version: 2`로 저장. `--type income`. `  커피  ` → `커피`로 저장. 중복 → 종료 1, stderr 정확히 `오류: 이미 있는 분류입니다: 식비\n`. 빈 이름·공백만·21자 → 종료 2 + 사용법 줄. 20자 성공.
  - add 후 `gagyebu add 1000 --category 커피` 성공(거래 명령과 이어짐).
  - rm: 쓰는 거래 없는 분류 삭제 성공. 거래 2건이 쓰면 종료 1, `오류: 2건의 거래가 쓰는 분류입니다: 식비\n`, 파일 그대로. 다른 구분에서 같은 이름을 쓰는 거래는 세지 않는다. 없는 분류 → 종료 1.
  - 공통: 하위 명령 없음·모르는 하위 명령·모르는 옵션·잘못된 `--type`·`--data ''` → 종료 2, stderr 둘째 줄이 해당 사용법. `--help`들 종료 0.
- 확인: `npm test`, 그리고 임시 `--data`로 `node bin/gagyebu.js category list` 수동 실행.

## 점검 항목

- 저장소 `readData`: 없는 파일 → `version 2`와 기본 분류(호출마다 새 객체). 버전 1 → 기본 + 거래가 쓰던 분류(구분별, 중복 없음, 기본 뒤 처음 나온 순), `version 2`. 거래·`nextId`는 그대로. 읽기만으로 파일을 쓰지 않는다. 버전 2의 `categories`가 꼴이 틀리면 `DataError`(종료 1). 버전 3 이상은 `지원하지 않는 version입니다`.
- `add`: `--category` 없으면 `기타`. 그 구분에 없는 분류 → 종료 1, stderr 한 줄 `오류: 없는 분류입니다: <이름> (gagyebu category add로 더하세요)`, 파일 변경 없음. 기존 사용법 오류(모르는 옵션·남는 인자·빠진 금액 → 종료 2 + 사용법 줄)는 그대로.
- `edit`: `--type`이나 `--category`를 바꾸면 바뀐 뒤 (구분, 분류)로 검사, 없으면 위와 같은 오류·종료 1·파일 변경 없음. 둘 다 안 바꾸면 검사하지 않는다.
- `category list`: 구분별·등록 순 목록과 구분별 거래 수. `--type`이 아닌 값 → 종료 2. `--json`은 `{ expense|income: [{ name, count }] }`. 파일을 쓰지 않는다.
- `category add`: 기본 구분 expense, trim해 저장. 중복 → 종료 1 `오류: 이미 있는 분류입니다: <이름>`. 빈 이름·공백만·20자 초과·이름 없음·남는 인자 → 종료 2, stderr `오류: …`와 `category add` 사용법 한 줄.
- `category rm`: 쓰는 거래 N건 → 종료 1 `오류: <N>건의 거래가 쓰는 분류입니다: <이름>`, 파일 그대로. 없는 분류 → 종료 1 `오류: 없는 분류입니다: <이름>`. 이름 검사는 add와 같다.
- `category`: 하위 명령 없음·모름 → 종료 2와 `category` 사용법. `gagyebu help` 목록에 `category`가 보인다.
- 공통 관례: 오류는 stderr 한 줄 `오류: …`, 문구는 합니다체, stdout은 오류 때 비어 있다, 쓰기는 `writeData`(임시 파일 + rename)만 쓴다, `--data ''` → 사용법 오류.
- 테스트는 임시 폴더 데이터만 쓴다. `npm test` 통과.

## 정한 것

- 버전 1 → 2 올리기는 `readData` 안에서 한다: 모든 명령이 거쳐 가고, "다음 쓰기 때 저장"이 따로 일 없이 이뤄진다.
- 올릴 때 `type`이 expense·income이 아니거나 `category`가 문자열이 아닌 거래는 분류 목록에 넣지 않는다(이체는 아직 없고, 깨진 값을 분류로 만들지 않기 위해).
- 거래 수와 `rm` 거부는 같은 구분의 거래만 센다: 분류 목록이 구분별이라 `기타`(지출)를 지울 때 수입 `기타` 거래가 막으면 안 된다.
- `edit`이 `--type`만 바꿀 때도 검사한다: "거래 구분에 등록되지 않은 분류"는 결과 조합의 조건이라서.
- `add`·`edit`의 `--category` 값은 trim하지 않는다(요청에 없음). 이름 trim은 `category add`·`rm`에만.
- `기타` 삭제도 막지 않는다(요청에 없음). 지운 뒤 `--category` 없는 `add`는 없는 분류 오류가 된다.
- `list`의 표 꼴, `--json` 꼴, 확인 줄 문구, 이름 오류 문구는 요청에 없어 위처럼 정했다(합니다체, 기존 확인 줄 `추가했습니다:` 꼴을 따름).
- 이름 길이는 코드 포인트 수로 센다(한글 20자 허용).
- `list` 명령의 `--category` 필터는 그대로 둔다(등록 여부 검사 안 함, 범위 밖).
