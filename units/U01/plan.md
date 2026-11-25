# U01 플랜: CLI 골격

## 지금 상태

- 리포는 첫 커밋(`433123a`)뿐이다: `AGENTS.md`, `docs/SPEC.md`, `README.md`, `.gitignore`, `package.json`.
- `package.json`: `"type": "module"`, 버전 `0.1.0`, `"test": "node --test"`. `bin` 항목은 없다.
- `src/`, `bin/`, `test/`는 아직 없다. 재사용할 도우미도 없다.
- 관례(AGENTS.md·SPEC): Node 24 ESM, 의존성 없음, 테스트는 `test/*.test.js`(`node:test`, `node:assert/strict`), 오류는 stderr `오류: …` 한 줄, 사용법 오류 종료 2.

## 요구사항

- `bin/gagyebu.js`가 진입점이다. 실행 권한, 첫 줄 `#!/usr/bin/env node`. `package.json`의 `bin`에 `"gagyebu": "bin/gagyebu.js"`로 등록.
- 명령은 이름 → 처리 모듈의 표 하나로 분배한다. 명령을 더할 때 표 한 줄 + 모듈 파일 하나면 된다.
- `gagyebu help`, `gagyebu --help`, 인자 없음: 사용법(명령 목록과 한 줄 설명)을 stdout, 종료 0.
- `gagyebu --version`: `package.json`의 버전을 stdout, 종료 0.
- 모르는 명령: stderr에 `오류: 알 수 없는 명령 <이름>` 한 줄과 `gagyebu help` 안내 한 줄, 종료 2.
- 옵션 파서: `--이름 값`, `--이름=값`, 값 없는 깃발(`--json`)을 다루는 작은 함수 하나. 모르는 옵션은 돌려줘서 명령이 사용법 오류(종료 2)로 다룰 수 있게 한다.
- 테스트: `bin/gagyebu.js`를 자식 프로세스로 돌려 위 출력·종료 코드를 확인하고, 옵션 파서를 단위 테스트한다.

## 커밋

### 1. 옵션 파서를 더한다

- 파일: `src/options.js`(새)
  - `parseOptions(argv, spec)` 하나. `spec = { values: ['data', ...], flags: ['json', ...] }`.
  - 돌려주는 값: `{ args, options, error }`. `args`는 `--`로 시작하지 않는 위치 인자, `options`는 `{ 이름: 값 }`(깃발은 `true`), `error`는 첫 문제의 문구 또는 `null`.
  - `--이름 값`/`--이름=값`은 `values`에 있는 이름만, 깃발은 `flags`에 있는 이름만 받는다.
  - `error` 문구: 모르는 옵션 `알 수 없는 옵션 --x`, 값 옵션에 값이 없음 `--data 값이 없다`, 깃발에 `=값` `--json은 값을 받지 않는다`. 앞에 `오류: `는 붙이지 않는다(출력하는 쪽이 붙인다).
- 테스트: `test/options.test.js`(새)
  - 위치 인자와 옵션이 섞인 순서를 지킨다(`['a', '--data', 'p', 'b']` → args `['a','b']`).
  - `--data p`와 `--data=p`가 같은 결과, `--data=`(빈 값)는 빈 문자열.
  - `--json` → `true`.
  - 모르는 옵션 → `error`에 `알 수 없는 옵션 --x`.
  - 값 옵션이 끝에 와 값이 없거나 다음 토큰이 `--`로 시작 → 값 없음 오류.
  - 깃발에 `=값` → 오류.
- 확인: `npm test`

### 2. CLI 진입점과 명령 표, help 명령을 더한다

- 파일:
  - `bin/gagyebu.js`(새, `chmod +x`): 셔뱅 + `process.exitCode = await run(process.argv.slice(2))` 정도의 얇은 껍데기.
  - `src/cli.js`(새): 명령 표와 `run(argv)`.
    - 표: `const commands = { help: await import('./commands/help.js') };` — 명령 하나 = 이 줄 하나.
    - 명령 모듈 모양: `export const summary = '한 줄 설명'`, `export function run(argv, ctx)` → 종료 코드(정수). `ctx = { commands }`(help가 표를 읽는다. help가 cli.js를 import하면 순환이 생기므로 넘겨준다).
    - `argv[0]`이 없거나 `--help` → help 실행. `--version` → `package.json`을 `import pkg from '../package.json' with { type: 'json' }`로 읽어 버전 출력, 0.
    - 모르는 명령 → stderr 두 줄 `오류: 알 수 없는 명령 <이름>` / `사용법은 gagyebu help를 보세요.`, 2.
  - `src/commands/help.js`(새): `사용법: gagyebu <명령> [인자] [--옵션 값]`, 빈 줄, 명령마다 `  <이름>  <summary>`(이름 칸 맞춤). 0을 돌려준다.
  - `package.json`: `"bin": { "gagyebu": "bin/gagyebu.js" }`.
- 테스트: `test/cli.test.js`(새). `node:child_process`의 `spawnSync(process.execPath, [binPath, ...args], { encoding: 'utf8' })`로 실제 실행.
  - 인자 없음, `help`, `--help`: 종료 0, stdout에 `사용법`과 `help` 줄, 세 출력이 같다.
  - `--version`: 종료 0, stdout이 `package.json`의 버전 + 줄바꿈.
  - `nope`: 종료 2, stdout 비었음, stderr 첫 줄 `오류: 알 수 없는 명령 nope`, 둘째 줄에 `gagyebu help`.
  - `bin/gagyebu.js` 첫 줄이 `#!/usr/bin/env node`이고 실행 권한이 있다(`fs.statSync(...).mode & 0o111`).
- 확인: `npm test`, 그리고 `./bin/gagyebu.js`, `./bin/gagyebu.js --version`, `./bin/gagyebu.js nope; echo $?`를 직접 돌려 본다.

## 정한 것

- 옵션 파서는 던지지 않고 `error`를 돌려준다. 요청이 "명령이 사용법 오류로 다룰 수 있게 돌려준다"이므로, 명령이 자기 사용법 줄을 붙여 종료 2를 내기 쉽다.
- 파서는 받는 옵션 목록(`spec`)을 받는다. 목록 없이는 `--json p`가 깃발+위치 인자인지 값 옵션인지 가를 수 없다.
- 단일 대시 줄임 옵션(`-j`)과 `--` 뒤 위치 인자 처리는 넣지 않는다. 요청에 없다.
- `gagyebu <명령> --help`(SPEC 관례)는 이 단위에 넣지 않는다. 완료 조건에 없고, 명령이 생기는 단위에서 더한다. 명령 모듈의 `summary`는 이번에 필요하다.
- 명령 표는 정적 `await import` 한 줄씩이다. help가 모든 `summary`를 읽어야 해서 지연 로딩의 이득이 없다.
- 모르는 명령 안내 둘째 줄 문구는 `사용법은 gagyebu help를 보세요.`로 정했다(요청은 "gagyebu help 안내 한 줄"만 정한다).
- 명령 이름이 `--`로 시작하지만 `--help`/`--version`이 아니면(예: `--foo`) 모르는 명령과 같게 처리해 종료 2.
