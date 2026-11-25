# U24 플랜: 사용 설명서와 끝-끝 시험

## 지금 상태

- `README.md`는 세 줄짜리 안내뿐이다(“사용법은 기능이 생기는 대로 채운다”, serve 안내 한 줄).
- 명령은 `src/registry.js`가 `src/commands/*.js`를 `order` 순으로 등록하고, `src/commands/help.js`가 `  <이름>  <summary>` 줄로 21개 명령을 찍는다(help, add, transfer, recurring, list, search, edit, rm, category, account, balance, summary, stats, report, export, import, budget, undo, backup, restore, serve).
- 21개 명령 모두 이미 `gagyebu <명령> --help`에 종료 0으로 사용법을 낸다(직접 확인함). 하위 명령이 있는 account·category·budget·recurring은 `parseSubcommand`(`src/options.js`)가 하위 명령 사용법을 모두 찍는다. 빠진 명령은 없다.
- 모든 명령의 `--help`를 한 번에 도는 테스트는 없다(`test/cli.test.js`는 help 자체와 명령 등록만 본다).
- 데이터: `--data` > `GAGYEBU_DATA` > `~/.gagyebu/data.json`(`resolveDataPath`, `src/store.js`). 되돌리기 이력은 `<데이터 파일>.history.json`(최근 20개). 백업 기본 폴더는 `<데이터 폴더>/backups`(`backupDirectory`, `src/backup.js`). serve 기본 포트 4780, `127.0.0.1`.
- 끝-끝 흐름을 임시 폴더에서 직접 돌려 보았다. 확인된 제약: (1) `export`는 이체를 `type=transfer`, 받는 계좌 없이 내보내고 `import`는 transfer 행을 거부해 파일 전체를 들이지 않는다. (2) `import`는 없는 계좌를 만들지 않는다(“없는 계좌입니다”). (3) `backup --json`은 `--list`와 함께여야 한다.

## 재사용과 자리

- 테스트는 `test/helpers.js`의 `runCli`, `tempDir`, `testEnv`, `readJson`을 쓴다. `testEnv(dir, { GAGYEBU_TODAY: '2026-03-15' })`로 날짜를 고정한다(`testEnv`는 기본으로 `GAGYEBU_TODAY`를 지운다).
- 명령 목록은 `src/registry.js`의 `commands`를 import해서 얻는다(새 목록을 손으로 적지 않는다).
- help 출력의 명령 이름은 `runCli(['help'])` stdout에서 두 칸 들여쓴 줄의 첫 낱말로 읽는다.
- e2e에서 같은 JSON 출력 비교가 반복되면 테스트 파일 안의 작은 지역 함수(`json(args, env)` = `runCli` 후 status 0 확인, `JSON.parse(stdout)`) 하나로 둔다. 다른 테스트에서도 쓰게 되면 그때 `test/helpers.js`로 옮긴다.
- 새 `src` 코드는 없다(빠진 `--help`가 없으므로). 업무 로직 추가 없음.

## 요구사항(요청의 완료 조건)

1. `README.md`에 다음 절이 있다: 설치(Node 24, `npm link` 또는 `node bin/gagyebu.js`), 데이터 파일 위치, 빠른 시작(분류·계좌·거래 몇 개·요약까지 명령 6~10줄), 명령별 사용법 요약 표(명령, 하는 일, 주요 옵션), 웹 화면 띄우기, 백업·되돌리기, 종료 코드 표.
2. README의 명령 표와 `gagyebu help`의 명령 목록이 같다. 테스트가 README 표에서 명령 이름을 읽어 help 목록과 대조한다.
3. 모든 명령이 `gagyebu <명령> --help`로 자기 사용법을 보인다(종료 0). 빠진 명령은 채운다(지금 없음).
4. `test/e2e.test.js`: 빈 임시 데이터로 계좌 추가 → 반복 거래 규칙 → `recurring apply` → 거래 몇 건 add(입력 편의 포함) → 이체 → 예산 → `summary`·`report`·`stats`·`balance`의 `--json` 값 확인 → `export` → 새 데이터 파일로 `import` → 같은 요약 값 → `undo`로 import 되돌림 → `backup`·`restore`. 날짜는 `GAGYEBU_TODAY`로 고정.
5. 테스트: README 대조, 모든 명령 `--help`, e2e.

## 커밋 목록

### 1. 모든 명령의 --help 사용법을 시험한다

- 파일: `test/cli.test.js`
- 테스트: `commands`(registry)의 모든 이름에 대해 `runCli([name, '--help'])` → status 0, stderr `''`, stdout이 `사용법: gagyebu `로 시작하고, help가 아닌 명령은 stdout 첫 줄에 `gagyebu <name>`이 들어 있다. 명령 수가 0이 아님도 확인(빈 반복으로 통과하지 않게).
- 확인: `npm test`

### 2. README에 사용 설명서를 쓰고 명령 표를 help와 대조한다

- 파일: `README.md`, `test/readme.test.js`(새 파일)
- README 내용(합니다체가 아닌 문서체여도 되나 한국어로, 기존 README 문체를 따른다):
  - 설치: Node 24 이상, 의존성 없음. 클론한 폴더에서 `npm link` 후 `gagyebu …`, 또는 `node bin/gagyebu.js …`.
  - 데이터 파일 위치: `--data` > `GAGYEBU_DATA` > `~/.gagyebu/data.json`. 이력 파일 `<데이터 파일>.history.json`.
  - 빠른 시작: 6~10줄 코드 블록. 예: `gagyebu category add 경조사`, `gagyebu account add 통장 --opening 1000000`, `gagyebu add 1만2천 --category 식비 --memo 점심`, `gagyebu add 3000 --date 어제 --category 교통`, `gagyebu add 300만 --type income --category 급여 --account 통장`, `gagyebu transfer 10만 --from 통장 --to 현금`, `gagyebu budget set 식비 30만`, `gagyebu summary`. 이 명령들이 실제로 성공하는지 빈 임시 데이터로 손으로 한 번 돌려 본다.
  - 명령 표: `| 명령 | 하는 일 | 주요 옵션 |`, 각 행의 명령 칸은 `` `이름` `` 꼴. 행 순서는 `gagyebu help`와 같다. 하는 일은 각 명령의 `summary`, 주요 옵션은 `--help` 사용법에서 고른다(하위 명령은 `list`·`add`·`rm`·`apply` 등을 적는다).
  - 각 명령의 전체 사용법은 `gagyebu <명령> --help`로 본다는 한 줄.
  - 웹 화면: `gagyebu serve [--port 4780]`, `http://127.0.0.1:4780/`, `/?month=YYYY-MM`, JSON API(`/api/transactions`, `/api/summary`, `/api/report`), 보고서 페이지의 거래 추가 폼. 기존 README의 serve 문단을 이 절로 옮긴다.
  - 백업·되돌리기: `undo`, `undo --list`(최근 20개), `backup`(기본 `<데이터 폴더>/backups`, `--dir`), `backup --list`, `restore <파일> --yes`.
  - 종료 코드 표: 0 성공, 1 데이터·처리 오류, 2 사용법 오류.
- 테스트(`test/readme.test.js`): README를 읽어 `## ` 명령 표 절의 `| \`이름\` |` 행에서 이름 배열을 뽑고, `runCli(['help'])` stdout의 명령 이름 배열과 `deepEqual`(순서까지). 뽑은 배열이 비어 있지 않음도 확인.
- 확인: `npm test`, 빠른 시작 명령을 임시 `GAGYEBU_DATA`로 손으로 돌려 모두 종료 0.

### 3. 처음부터 끝까지 쓰는 흐름을 시험한다

- 파일: `test/e2e.test.js`(새 파일)
- 하나의 `test` 안에서 순서대로(각 단계 status 0 확인). env A = `testEnv(dir, { GAGYEBU_TODAY: '2026-03-15' })`:
  1. `account add 통장 --opening 1000000`
  2. `recurring add 50만 --day 10 --type expense --category 주거 --account 통장 --memo 월세`
  3. `recurring apply` → `list --json`에 2026-03-10 주거 500000 한 건
  4. `transfer 10만 --from 통장 --to 현금 --date 2026-03-01`(이체는 export 범위 밖에 두려고 1일로 둔다, 정한 것 참고)
  5. `add 1만2천 --category 식비 --memo 점심`(오늘 = 2026-03-15), `add 3000 --date 어제 --category 교통`(2026-03-14), `add 300만 --type income --category 급여 --account 통장`
  6. `budget set 식비 30만`
  7. `--json` 값 확인:
     - `summary --json`: month `2026-03`, income 3000000, expense 515000, net 2485000, 식비 항목 budget 300000.
     - `report --json`: year 2026, 2026-03 달 income 3000000·expense 515000.
     - `stats --json --from 2026-03-01 --to 2026-03-15`: count 3, total 515000.
     - `balance --json`: 현금 −15000+100000 = 85000, 통장 1000000−500000+3000000−100000 = 3400000, total 3485000.
     (실제 키 이름은 각 명령의 `--json` 출력을 보고 맞춘다. 위 값은 직접 돌려 확인한 값이다.)
  8. `export --from 2026-03-02 --out <dir>/x.csv` → 4건
  9. env B = 같은 dir의 `b.json`: `account add 통장`, `import <dir>/x.csv` → `summary --json`이 7의 A 요약과 `deepEqual`.
  10. B에서 `undo` → `list --json`이 `[]`, `summary --json`의 income·expense 0.
  11. A에서 `backup --dir <dir>/bk` → `backup --list --dir <dir>/bk --json` 한 건, transactions 5. 이어 `add 1 --category 식비` → `restore <백업 파일> --yes` → `list --json` 길이 5, `summary --json`이 7의 값과 같다.
- 확인: `npm test`. 테스트는 임시 폴더만 쓴다(사용자 홈의 데이터 파일을 건드리지 않는다).

## 점검 항목

- `README.md`: 요구사항 1의 일곱 절이 모두 있다. 빠른 시작 명령은 6~10줄이고 빈 데이터에서 순서대로 실행하면 모두 종료 0이다.
- `README.md` 명령 표: `gagyebu help`의 21개 명령과 이름·순서가 같다. 하는 일·주요 옵션 칸의 옵션 이름은 해당 명령 `--help` 사용법에 실제로 있는 것만 쓴다.
- `README.md` 사실: 데이터 경로 우선순위, 이력 20개, 백업 기본 폴더, serve 주소·포트, 종료 코드 0/1/2가 코드와 SPEC과 일치한다.
- `test/readme.test.js`: README 표에서 이름을 읽어 help 목록과 순서까지 대조하고, 표가 비면 실패한다.
- `test/cli.test.js`: registry의 모든 명령에 `--help` → 종료 0, stderr 빈 문자열, stdout `사용법: gagyebu `로 시작. 명령을 손으로 나열하지 않는다.
- `test/e2e.test.js`: 요구사항 4의 단계가 모두 있고, 날짜는 `GAGYEBU_TODAY`로 고정, 데이터는 `tempDir` 안에만 쓴다. summary·report·stats·balance의 `--json` 값을 숫자로 확인한다. import 뒤 요약이 원본과 같고, undo 뒤 import 거래가 사라지고, restore 뒤 백업 시점으로 돌아온다.
- `src/` 변경 없음(빠진 `--help`가 없으므로). 생기면 그 명령의 사용법 오류 관례(종료 2, `오류: …` + 사용법 한 줄)를 지킨다.
- `npm test` 통과.

## 정한 것

- **이체와 CSV 왕복**: 지금 `export`는 이체를 받는 계좌 없이 내보내고 `import`는 transfer 행을 거부해 파일 전체가 실패한다. 이를 고치는 것은 새 기능(범위 밖)이라, e2e에서는 이체를 2026-03-01에 두고 `export --from 2026-03-02`로 이체를 빼고 내보낸다. 요약(수입·지출)은 이체를 세지 않으므로 “같은 요약 값”이 성립한다. 이 왕복 공백은 Implementer 보고에 따로 적어 사람이 다음 단위로 다룰지 정하게 한다.
- **import 대상의 계좌**: `import`는 계좌를 만들지 않으므로 새 데이터 파일에 `account add 통장`을 먼저 한다. 분류는 기본 분류(주거·식비·교통·급여)라 따로 더하지 않는다.
- **`--help` 채우기**: 21개 모두 이미 있어 src는 고치지 않고 회귀 테스트만 더한다.
- **README 대조 범위**: 명령 이름과 순서만 대조한다. 하는 일·옵션 문구까지 기계 대조하면 문서가 코드 문자열 복사가 되어 부담이 크다.
- **README 표 순서**: help와 같은 순서(registry `order`)로 맞춰 대조를 순서까지 한다.
