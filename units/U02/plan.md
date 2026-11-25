# U02 데이터 저장소 — 구현 플랜

프로젝트: `/Users/watson/dev-workspace/gagyebu` (main, 기준 커밋 `2d55e5b`)

## 지금 상태

- `bin/gagyebu.js`: `process.exitCode = await run(argv)`. 예외 처리는 없다(던지면 Node 기본 스택 출력, 종료 1).
- `src/cli.js` `run(argv)`: 동기 함수. `--version`과 모르는 명령은 직접 `console.error` 두 줄 + `return 2`. 명령은 `commands[name].run(args, { commands })`로 부르고 그 반환값이 종료 코드다.
- `src/commands/help.js`: 사용법 오류를 직접 `console.error('오류: …')`, `console.error('사용법: gagyebu help')`, `return 2`로 낸다.
- `src/options.js` `parseOptions(argv, { values, flags })` → `{ args, options, error }`. `--data`는 아직 어떤 명령도 받지 않는다(테스트 spec에만 있음).
- 테스트: `test/cli.test.js`는 `spawnSync`로 bin을 돌려 stdout·stderr·status를 정확히 비교한다. `test/options.test.js`는 단위 테스트. 데이터·홈 관련 코드와 테스트는 아직 없다.

## 요구사항 (request.md 완료 조건)

1. 데이터 파일 경로 함수: `--data <경로>` 값 > 환경 변수 `GAGYEBU_DATA` > `~/.gagyebu/data.json`. `~`로 시작하는 경로는 홈으로 푼다.
2. 읽기: 파일이 없으면 초기값 `{ "version": 1, "nextId": 1, "transactions": [] }`을 돌려주고 파일은 만들지 않는다. JSON이 깨졌거나 `version`이 숫자가 아니거나 지금 코드(1)보다 높으면 `오류: 데이터 파일을 읽을 수 없습니다: <경로> (<이유>)`로 종료 1이 되는 알아볼 수 있는 오류를 던진다.
3. 쓰기: 폴더가 없으면 만들고, 같은 폴더의 임시 파일에 쓴 뒤 rename. 들여쓰기 2칸, 끝에 줄바꿈.
4. CLI 진입점의 공통 오류 경로: 명령 처리 중 던진 처리 오류 → 종료 1, 사용법 오류 → 종료 2, 각각 stderr `오류: …` 한 줄(사용법 오류는 SPEC대로 그 아래 사용법 한 줄). 예상 못 한 오류는 스택과 함께 종료 1.
5. 테스트(임시 폴더만 사용): 경로 우선순위, 없는 파일, 깨진 파일, 높은 version, 쓰기 후 다시 읽기, 쓰기가 임시 파일을 남기지 않음.

범위 밖: 거래 명령, `--data` 옵션을 실제 명령에 붙이는 일, 스키마 올리기(옛 version 변환).

## 커밋

### 1. 처리 오류와 사용법 오류를 진입점에서 공통으로 처리한다

- 파일: `src/errors.js`(새), `src/cli.js`, `src/commands/help.js`, `test/cli.test.js`
- `src/errors.js`:
  - `export class DataError extends Error` — 처리 오류(종료 1).
  - `export class UsageError extends Error` — `constructor(message, usage)`. `usage`는 stderr 둘째 줄에 그대로 찍을 문자열(예: `'사용법: gagyebu help'`, 모르는 명령은 `'사용법은 gagyebu help를 보세요.'`).
- `src/cli.js`:
  - `export function reportError(error)`: `UsageError` → `console.error(\`오류: ${message}\`)`, `console.error(usage)`, 2. `DataError` → `오류: ${message}` 한 줄, 1. 그 밖 → `console.error(error)`(스택 포함), 1.
  - `run(argv)`는 본문을 `try { … } catch (error) { return reportError(error); }`로 감싼다. `--version`·모르는 명령의 오류도 `throw new UsageError(…)`로 바꿔 같은 경로를 탄다. 명령이 Promise를 돌려줄 수 있도록 `run`을 `async`로 하고 `return await commands[command].run(…)`(bin은 이미 `await`한다).
- `src/commands/help.js`: 직접 출력 + `return 2`를 `throw new UsageError(…, '사용법: gagyebu help')`로 바꾼다.
- 테스트:
  - 기존 `cli.test.js`의 모든 기대 출력이 바이트 단위로 그대로 통과해야 한다(리팩터가 출력을 바꾸지 않았는지 확인).
  - 새 단위 테스트(`cli.test.js` 또는 `test/errors.test.js`): `t.mock.method(console, 'error')`로 출력을 잡고 `reportError`에
    - `new DataError('x')` → 반환 1, 호출 1번, 인자 `'오류: x'`
    - `new UsageError('x', '사용법: gagyebu y')` → 반환 2, 호출 2번, `'오류: x'`·`'사용법: gagyebu y'`
    - `new TypeError('boom')` → 반환 1, 첫 인자가 그 오류 객체(스택을 찍는다)
- 확인: `npm test`

### 2. 데이터 파일 경로를 정하는 함수를 더한다

- 파일: `src/store.js`(새), `test/store.test.js`(새)
- `export function resolveDataPath(dataOption, env = process.env, home = os.homedir())`:
  - 후보 = `dataOption || env.GAGYEBU_DATA || '~/.gagyebu/data.json'` (빈 문자열은 없는 것으로 본다).
  - 후보가 정확히 `~`이면 `home`, `~/`로 시작하면 `path.join(home, 나머지)`. `~user` 꼴은 풀지 않는다.
  - 결과는 `path.resolve(...)`로 절대 경로.
- 테스트(실제 홈·환경 변수를 건드리지 않게 `env`·`home`을 인자로 넘김):
  - 옵션·환경 변수·기본값이 모두 있을 때 옵션이, 옵션이 없으면 환경 변수가, 둘 다 없으면 `<home>/.gagyebu/data.json`이 나온다.
  - `~/x/d.json`·`~` → home 기준 절대 경로. 상대 경로 `a/d.json` → `path.resolve('a/d.json')`.
  - 빈 `GAGYEBU_DATA`는 기본값으로 떨어진다.
- 확인: `npm test`

### 3. 데이터 파일을 읽고 쓰는 함수를 더한다

- 파일: `src/store.js`, `test/store.test.js`
- `export const CURRENT_VERSION = 1`
- `export function readData(filePath)`:
  - `readFileSync(filePath, 'utf8')`. `ENOENT`이면 새 초기값 객체 `{ version: 1, nextId: 1, transactions: [] }`를 돌려준다(부를 때마다 새 객체, 파일·폴더를 만들지 않음).
  - 그 밖의 읽기 실패(권한, 폴더 등), `JSON.parse` 실패, 최상위가 객체가 아님, `version`이 정수가 아니거나 1보다 작음, `version > CURRENT_VERSION` → `throw new DataError(\`데이터 파일을 읽을 수 없습니다: ${filePath} (${이유})\`)`.
  - 이유 문구: 파싱 실패는 `JSON 형식이 잘못되었습니다`, version 문제는 `version이 올바르지 않습니다: <값>`, 높은 version은 `지원하지 않는 version입니다: <값>`, 그 밖의 읽기 실패는 `error.code ?? error.message`.
- `export function writeData(filePath, data)`:
  - `mkdirSync(dirname, { recursive: true })`
  - 임시 파일 `path.join(dirname, \`.${basename}.${process.pid}.tmp\`)`에 `JSON.stringify(data, null, 2) + '\n'`를 쓰고 `renameSync(tmp, filePath)`.
  - 실패하면 임시 파일을 지우고(`rmSync(tmp, { force: true })`) `DataError(\`데이터 파일을 쓸 수 없습니다: ${filePath} (${error.code ?? error.message})\`)`를 던진다.
- 테스트(`mkdtempSync(path.join(os.tmpdir(), 'gagyebu-'))`, 끝나면 `rmSync(…, { recursive: true, force: true })`):
  - 없는 파일 → 초기값과 `deepEqual`, 호출 뒤 파일·폴더가 생기지 않음(`existsSync` false). 두 번 부른 결과가 같은 객체가 아님.
  - 깨진 JSON(`{`) → `DataError`, 메시지가 `데이터 파일을 읽을 수 없습니다: <경로> (`로 시작.
  - `{"version":"1"}`, `{"nextId":1}`(version 없음) → `DataError`.
  - `{"version":2,…}` → `DataError`, 메시지에 `지원하지 않는 version`.
  - 없는 하위 폴더 `<tmp>/a/b/data.json`에 `writeData` → `readData`가 같은 값, 파일 내용이 `JSON.stringify(v, null, 2) + '\n'`과 정확히 같음.
  - 쓰기 뒤 그 폴더의 `readdirSync`가 `['data.json']`뿐(임시 파일 없음). 이미 있는 파일을 덮어쓴 경우도 같다.
  - (가능하면) `bin`을 거쳐 처리 오류가 종료 1로 나가는 것은 다음 단위에서 명령이 생길 때 확인한다 — 이 단위에서는 커밋 1의 `reportError` 단위 테스트로 충분.
- 확인: `npm test`, 그리고 `git status`가 깨끗하고 실제 `~/.gagyebu`가 생기지 않았음.

## 점검 항목

- `reportError`: `UsageError` → stderr 정확히 두 줄(`오류: <메시지>`, 사용법 한 줄), 종료 2. `DataError` → stderr 정확히 한 줄 `오류: <메시지>`, 종료 1. 그 밖의 오류 → 스택 포함 출력, 종료 1. stdout에는 아무것도 쓰지 않는다.
- `run`: 명령이 던진 오류를 모두 `reportError`로 보낸다. `help`·`--version`·모르는 명령의 기존 stdout·stderr·종료 코드가 U01 테스트 그대로다.
- `resolveDataPath`: 옵션 > `GAGYEBU_DATA` > `~/.gagyebu/data.json`. 빈 문자열은 없는 것으로 본다. `~`·`~/…`만 홈으로 푼다. 늘 절대 경로를 돌려준다. 테스트는 실제 `process.env`·홈을 바꾸지 않는다.
- `readData`: 없는 파일 → 새 초기값 객체, 파일·폴더를 만들지 않는다. 깨진 JSON·정수 아닌/없는/1 미만 `version`·1보다 큰 `version`·그 밖의 읽기 실패 → `DataError`, 메시지가 `데이터 파일을 읽을 수 없습니다: <경로> (<이유>)` (CLI에서는 `오류: ` 접두로 한 줄, 종료 1).
- `writeData`: 폴더를 만든다. 같은 폴더의 임시 파일에 쓴 뒤 rename한다. 내용은 `JSON.stringify(data, null, 2) + '\n'`. 성공·실패 어느 쪽이든 임시 파일이 남지 않는다. 실패는 `DataError`.
- 모든 테스트는 `mkdtemp` 임시 폴더만 쓰고 지운다. 외부 의존성 없음. 사용자에게 보이는 문구와 커밋 제목은 한국어 "무엇을 한다" 꼴.

## 정한 것

- 오류 종류는 `src/errors.js`의 `DataError`(종료 1)·`UsageError`(종료 2) 두 클래스로 한다. 요청의 "알아볼 수 있는 오류"를 `instanceof`로 가르는 가장 단순한 방법이다.
- `UsageError`의 둘째 줄은 문자열 그대로 받는다. 모르는 명령의 안내(`사용법은 gagyebu help를 보세요.`)가 `사용법: …` 꼴이 아니어서, 기존 출력을 바꾸지 않으려면 접두를 붙이지 않는 편이 낫다.
- 기존 help·`--version`·모르는 명령의 오류도 새 경로로 옮긴다. 공통 경로를 실제 CLI 테스트가 덮게 되고, 출력은 그대로라 기존 테스트가 회귀를 잡는다.
- `run`을 `async`로 바꾼다. 다음 단위 명령이 비동기여도 오류가 같은 경로를 타게 하려는 것이고, bin은 이미 `await`한다. 저장소 함수 자체는 CLI 한 번 실행에 충분한 동기 fs로 둔다.
- `version`은 SPEC대로 "정수"이며 1 이상이어야 한다(요청의 "숫자가 아니면"보다 조금 엄격). 1보다 낮은 정상 버전은 아직 없다. 옛 버전 올리기는 범위 밖이라 version 1 파일은 읽은 그대로 돌려준다.
- 쓰기 실패도 같은 꼴의 `DataError`(`데이터 파일을 쓸 수 없습니다: …`)로 한다. 요청에 문구가 없어 읽기 오류와 맞췄다.
- 빈 `--data`/`GAGYEBU_DATA` 값은 없는 것으로 본다. `--data`를 실제로 받는 명령이 생길 때(다음 단위) 빈 값을 사용법 오류로 막을지 정한다.
- 상대 경로는 현재 폴더 기준 절대 경로로 풀어 오류 메시지가 늘 같은 꼴이 되게 한다.
