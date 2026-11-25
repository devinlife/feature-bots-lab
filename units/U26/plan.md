# U26 플랜: 문구와 사용법 오류 정리

## 지금 상태

- `src/options.js` `parseOptions`: 오류 문구 `--${name}은 값을 받지 않습니다`(조사 고정 → `--help은`, `--clear-tags은`), `알 수 없는 옵션 --${name}`(명사구).
- `예상하지 않은 인자 ${x}` 명사구가 `src/` 15곳에 복사돼 있다(cli, category.js, commands/{export,rm,help,list,budget×3,edit,add,search,summary,category}).
- `알 수 없는 명령 x`(cli.js), `알 수 없는 예산 하위 명령 x`(commands/budget.js), `알 수 없는 분류 하위 명령 x`(commands/category.js)도 같은 명사구 꼴이다.
- `src/transaction.js` `거래 #${id}가 없습니다`: 숫자 뒤 조사 고정(`#3가`가 틀림).
- `src/input.js` `today()`: `GAGYEBU_TODAY`가 틀리면 `UsageError`(종료 2, 사용법 줄 붙음).
- `src/commands/export.js`: `--out`이 데이터 파일이어도 `--force`면 덮어쓴다.
- 테스트: `test/add.test.js`의 `assertUsageError`는 종료 코드·형태만 보고 문구는 몇 곳만 따로 본다. 다른 명령 테스트는 이미 표로 문구를 본다(`--help은` 등 틀린 문구를 굳히고 있다: summary·list·cli·edit·options·transaction 테스트).

## 재사용과 자리

- 조사 함수: `src/format.js`에 `withParticle(word, pair)`를 둔다. 문자열 형식 도우미가 모인 곳이다. 단위 테스트는 `test/format.test.js`.
- `예상하지 않은 인자입니다: x` 오류: `src/errors.js`에 `unexpectedArgument(value, usage)`(UsageError를 돌려줌)를 두고 15곳이 `throw unexpectedArgument(args[n], USAGE)`로 쓴다. 문구 한 곳.
- 사용법 오류 테스트 도우미: `test/helpers.js`에 `assertUsageError(result, message, usage)`를 둔다(종료 2, stdout 빈 값, stderr === `오류: ${message}\n${usage}\n`). add.test.js의 지역 도우미를 이것으로 바꾼다. 다른 테스트 파일은 이미 문구를 보므로 문구만 고친다(옮겨도 되지만 필수 아님).
- export의 데이터 파일 경로는 이미 `loadData`가 돌려주는 `filePath`를 쓴다.
- `GAGYEBU_TODAY` 오류는 기존 `DataError`(src/errors.js).

## 요구사항

1. 조사를 받침으로 고르는 함수 하나를 두고 동적 조사 자리에 쓴다(`은/는`, `이/가`, `을/를`, `으로/로`). 영문·숫자로 끝나면 읽는 소리 기준. `--help는`, `--json은`, `--clear-tags는`, `--force는`. 틀린 문구와 그것을 굳힌 테스트를 고친다.
2. 명사구 오류를 합니다체로: `알 수 없는 옵션입니다: --x`, `예상하지 않은 인자입니다: x`, `알 수 없는 명령입니다: x`, `알 수 없는 예산 하위 명령입니다: x`, `알 수 없는 분류 하위 명령입니다: x`. `src/` 전체에서 사용자 문구에 `…한다`·`…이다`·명사구로 끝나는 오류가 남지 않는다.
3. `GAGYEBU_TODAY`가 틀리면 사용법 줄 없이 종료 1, `오류: GAGYEBU_TODAY가 YYYY-MM-DD가 아닙니다: <값>`.
4. 사용법 오류 테스트 도우미가 메시지 첫 줄을 확인하고, add 테스트의 거부 사례마다 기대 문구를 적는다.
5. `export --out`이 데이터 파일 자신(심볼릭 링크로 가리키는 경우 포함)이면 `--force`가 있어도 `오류: 데이터 파일에는 내보낼 수 없습니다: <out 그대로>`(종료 1), 데이터 파일은 바이트 그대로.
6. 테스트: 조사 함수 표, 바뀐 문구들.

## 커밋

### 1. 받침에 맞춰 조사를 고르는 함수를 더하고 옵션·거래 번호 문구에 쓴다

- `src/format.js`: `withParticle(word, pair)` — `pair`는 `'은/는'`·`'이/가'`·`'을/를'`·`'으로/로'`. 앞쪽은 받침 있을 때, 뒤쪽은 없을 때. `'으로/로'`는 ㄹ받침도 뒤쪽(`로`). `word + 조사`를 돌려준다.
  - 한글 끝: `(code - 0xAC00) % 28`(0이면 받침 없음, 8이면 ㄹ).
  - 숫자 끝: 끝 자리 읽기 영(ㅇ)·일(ㄹ)·이·삼(ㅁ)·사·오·육(ㄱ)·칠(ㄹ)·팔(ㄹ)·구. (`10`→십 등 자릿수 읽기는 하지 않는다: 끝 자리만. `#10가`가 아니라 `#10이`가 되도록 끝이 0이면 받침 있음으로 둔다 — 영/십/백/천 모두 받침이 있어 결과가 같다.)
  - 영문 끝(대소문자 무시): `l`→ㄹ받침, `m`·`n`(그래서 `ng`도)→받침 있음, 그 밖(모음, `s`, `p`, `g`, `e` 등)→받침 없음. `ponytail:` 주석으로 한계 명시(`out`(아웃)·`type`(타입)처럼 철자로 안 맞는 말은 틀린다; 그런 자리는 고정 문구로 둔다).
  - 기호 등 그 밖의 끝 글자: 받침 없음 쪽.
- `src/options.js`: `` `${withParticle(`--${name}`, '은/는')} 값을 받지 않습니다` ``.
- `src/transaction.js`: `` `거래 #${withParticle(String(id), '이/가')} 없습니다` ``.
- `src/store.js` `${field}가 문자열이 아닙니다`: `withParticle(field, '이/가')`로 바꾼다(결과는 같고 한 함수로 통일).
- 고정 조사가 붙은 리터럴(`--from은`, `--to는`, `--type은`, `--month는`, `--force는`, `--clear-tags는`, `--from이`)은 이미 맞으므로 그대로 둔다.
- 테스트:
  - `test/format.test.js`: 표 테스트 — 받침 있음(`월급`→`월급은`·`월급이`·`월급을`·`월급으로`), 받침 없음(`기타`→`기타는`·`기타가`·`기타를`·`기타로`), ㄹ받침(`서울`→`서울로`, `서울은`), 영문(`--help`→`--help는`, `--json`→`--json은`, `--clear-tags`→`--clear-tags는`, `--force`→`--force는`, `--from`→`--from은`, `--to`→`--to는`, `--tool`→`--tool로`), 숫자(`1`→`1이`,`1로`; `2`→`2가`,`2로`; `3`→`3이`,`3으로`; `10`→`10이`), 네 쌍 모두 한 번 이상.
  - 문구 고침: `test/summary.test.js`·`test/list.test.js`·`test/cli.test.js`(`--help는`), `test/edit.test.js`(`--clear-tags는`), `test/transaction.test.js`(`거래 #3이`; `#2가`는 그대로).
- 확인: `npm test`.

### 2. 명사구 오류 문구를 합니다체로 바꾸고 인자 오류를 공용 함수로 모은다

- `src/errors.js`: `export function unexpectedArgument(value, usage) { return new UsageError(`예상하지 않은 인자입니다: ${value}`, usage); }`
- 15곳의 `new UsageError(`예상하지 않은 인자 ${…}`, …)`을 `unexpectedArgument(…)`로. `error ?? `예상하지 않은 인자 …`` 꼴(cli `--version`, help, budget, category)은 `error ? new UsageError(error, U) : unexpectedArgument(x, U)`처럼 바꾼다.
- `src/options.js`: `알 수 없는 옵션입니다: --${name}`.
- `src/cli.js`: `알 수 없는 명령입니다: ${command}`; `src/commands/budget.js`: `알 수 없는 예산 하위 명령입니다: ${command}`; `src/commands/category.js`: `알 수 없는 분류 하위 명령입니다: ${command}`.
- `grep -rnE "(한다|이다|없다)['\`]|예상하지 않은 인자 \\$|알 수 없는 [^']*[^다] \\$\\{" src`로 남은 것이 없음을 확인.
- 테스트: 위 문구를 기대하는 곳 모두(search, export, edit, category, summary, options, cli, list, budget, rm) 새 문구로. cli.test.js 개행 이스케이프 사례는 `알 수 없는 명령입니다: nope\\r\\nextra`.
- 확인: `npm test`, 위 grep 결과 없음.

### 3. 사용법 오류 테스트 도우미가 메시지를 확인하게 한다

- `test/helpers.js`: `assertUsageError(result, message, usage)` — `status === 2`, `stdout === ''`, `stderr === `오류: ${message}\n${usage}\n``. 실패 메시지에 `message`를 넣는다.
- `test/add.test.js`: 지역 `assertUsageError` 삭제, 공용 것 사용. 거부 사례 표(약 167행 루프, 옵션 값 없음 루프, `02-30`, `--nope`, `--tag 'a b'` 등)를 `[args, message]` 표로 바꿔 사례마다 기대 문구를 적는다(예: `--type 값이 없습니다`, `알 수 없는 옵션입니다: --nope`, `태그는 공백 없는 1~20자여야 합니다: a b`, 개행이 든 값은 `\\r\\n`으로 이스케이프된 문구).
- 확인: `npm test`. 기대 문구 하나를 일부러 틀려 실패하는지 한 번 본다(커밋하지 않음).

### 4. GAGYEBU_TODAY 오류를 처리 오류로 바꾼다

- `src/input.js` `today()`: `throw new DataError(`GAGYEBU_TODAY가 YYYY-MM-DD가 아닙니다: ${override}`)`. `UsageError` 사용이 남지 않으면 import 정리.
- 테스트: `test/summary.test.js` 해당 사례 → 종료 1, stderr `오류: GAGYEBU_TODAY가 YYYY-MM-DD가 아닙니다: 2026-02-30\n`(사용법 줄 없음). `test/add.test.js`에 `add 1`(날짜 생략) + `GAGYEBU_TODAY=2026-13-01` → 종료 1, 같은 꼴 문구, 데이터 파일 안 생김.
- 확인: `npm test`.

### 5. export가 데이터 파일에 덮어쓰지 않게 한다

- `src/commands/export.js`: `loadData` 뒤, 쓰기 전에 `out`이 있으면 `statSync(out, { throwIfNoEntry: false })`와 `statSync(filePath)`의 `dev`·`ino`를 비교해 같으면 `throw new DataError(`데이터 파일에는 내보낼 수 없습니다: ${out}`)`. stat은 링크를 따라가므로 심볼릭 링크도 잡는다. `--force` 유무와 상관없이 먼저 검사한다(없으면 `이미 있는 파일` 대신 이 문구).
- 테스트(`test/export.test.js`): (a) `--out <데이터 파일> --force` → 종료 1, stdout 빈 값, stderr `오류: 데이터 파일에는 내보낼 수 없습니다: <경로>\n`, 데이터 파일 바이트 그대로; (b) 데이터 파일을 가리키는 심볼릭 링크를 `--out`으로 `--force` → 같은 결과, 데이터 그대로; (c) `--force` 없이 데이터 파일 → 같은 문구.
- 확인: `npm test`.

## 점검 항목

- `withParticle`: 표 테스트 통과. `--help=1`·`--json=1`·`--force=1`·`--clear-tags=x` → `--help는`·`--json은`·`--force는`·`--clear-tags는 값을 받지 않습니다`.
- `parseOptions`: 모르는 옵션 → `알 수 없는 옵션입니다: --x`. 값 없는 옵션 → `--x 값이 없습니다`(그대로).
- 모든 명령(add, list, edit, rm, search, summary, budget·하위, category·하위, export, help, `--version`): 남는 인자 → 종료 2, stderr 첫 줄 `오류: 예상하지 않은 인자입니다: <x>`, 둘째 줄 그 명령 사용법. 문구는 `unexpectedArgument` 한 곳에만 있다.
- 모르는 명령 → `오류: 알 수 없는 명령입니다: <x>` + `사용법은 gagyebu help를 보세요.`(종료 2). 모르는 예산·분류 하위 명령도 `…입니다: <x>`.
- `src/` 사용자 문구에 `…한다`·`…이다`·명사구 끝 오류가 없다(커밋 2의 grep).
- `거래 #N`: `#3이 없습니다`, `#2가 없습니다`.
- `GAGYEBU_TODAY` 틀림 → 종료 1, stderr 정확히 한 줄 `오류: GAGYEBU_TODAY가 YYYY-MM-DD가 아닙니다: <값>`, 데이터 변경 없음.
- `export --out`이 데이터 파일(직접·심볼릭 링크) → `--force` 있어도 종료 1, `오류: 데이터 파일에는 내보낼 수 없습니다: <out>`, 데이터 파일 바이트 그대로.
- add 테스트의 거부 사례마다 기대 문구가 있고 공용 `assertUsageError`가 stderr 전체를 비교한다.
- SPEC 관례: 오류는 stderr `오류: …` 한 줄, 사용법 오류만 사용법 줄을 붙이고 종료 2, 처리 오류 종료 1, 합니다체.
- 범위 밖(새 기능, 구조 변경) 없음. `npm test` 통과, 테스트는 임시 폴더만 쓴다.

## 정한 것

- 조사 함수 자리는 `src/format.js`: 문자열 형식 도우미 모듈이라서. 영문 읽기는 철자 끝 글자 규칙(l/m/n)으로 하고 한계는 `ponytail:` 주석으로 남긴다. 지금 동적 자리(옵션 플래그 이름 help·json·force·clear-tags, 거래 번호, store 필드 이름)는 모두 이 규칙으로 맞는다. 사전을 두는 것은 과하다.
- 숫자는 끝 자리 읽기로 정한다(일·이·삼…; 끝 0은 영/십/백 모두 받침 있음).
- 명사구 `알 수 없는 명령 x`·하위 명령 문구도 요청의 "명사구 오류" 범주로 보고 함께 바꾼다.
- `예상하지 않은 인자` 15벌은 문구를 바꾸는 김에 `errors.js`의 `unexpectedArgument`로 모은다(같은 문구 두 번째부터 공용, AGENTS.md).
- 테스트 도우미는 `test/helpers.js`에 공용으로 두고 add만 필수로 옮긴다. 다른 파일은 이미 문구를 비교하고 있어 옮기는 것은 선택.
- export의 같은 파일 판단은 `dev`+`ino` 비교: 심볼릭 링크·하드 링크·상대 경로 모두 잡는다. `--force` 없을 때도 이 문구를 먼저 낸다(이유가 더 정확하다). 검사는 export 명령 안에 둔다(다른 명령에서 쓰지 않는다).
- `GAGYEBU_TODAY` 문구의 `<값>`은 환경 변수 값 그대로. 오류는 stderr 출력 시 기존 `reportError`가 개행을 이스케이프한다.
