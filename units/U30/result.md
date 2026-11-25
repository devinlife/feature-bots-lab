상태: 완료

## 커밋

- 34a60cb 명령 옵션 해석을 parseCommand로 모은다
- d509623 여러 건 거래 추가를 appendTransactions로 모은다
- 185ff95 기본 날짜와 기본 달 해석을 공용 함수로 모은다
- 149776b 이름 해석과 조사 문구를 입력 모듈로 모은다
- 840f214 테스트 도우미 복사를 helpers.js로 모은다

## 검증

- 각 커밋에서 npm test 통과. 순서대로 338, 339, 340, 342, 342건 통과.
- 최종 npm test 요약

```text
ℹ tests 342
ℹ suites 0
ℹ pass 342
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 5072.057792
```

- 기반 859bfe6과 CLI 184건의 stdout, stderr, 종료 코드가 일치했다. 단일 명령 14개, list·search, 네 그룹의 도움말과 13개 하위 명령, 최상위 도움말과 버전을 실행했다. 모르는 옵션, 값이 빠진 옵션, 남거나 빠진 위치 인자, 도움말과 옵션 오류의 우선순위, 날짜와 데이터 경로 오류의 우선순위를 확인했다. 종료 2인 모든 경우는 stderr에 오류와 사용법 각 한 줄을 출력했다. 날짜·달·CSV 날짜 오류와 강제로 일으킨 파일 쓰기 오류의 문구도 기반과 일치했다.
- import와 recurring apply의 0건·미리보기에서 데이터와 이력 파일의 내용, inode, 수정 시각이 일치했다. 빈 데이터에서는 두 파일 모두 생성되지 않았다.
- 분류 표 테스트는 실제 출력의 공백과 마지막 줄바꿈까지 비교한다. formatTable의 칸 너비 계산을 잠시 text.length로 대체했을 때 거래 칸의 오른쪽 맞춤이 무너져 해당 테스트가 실패했다. 원본 코드 복원 후 전체 테스트가 통과했다.
- 커밋 5에서 분류 표 기대값을 제외하고 기존 테스트의 기대값을 유지했다. git diff --check 통과.

## 소스 점검

아래에서 ∅는 출력 없음이다.

```text
$ grep -lE "parseOptions\(|options\.help|console\.log\(USAGE\)" src/commands/*.js
src/commands/help.js

$ grep -n "console.log" src/options.js src/listing.js
src/listing.js:39:    console.log(JSON.stringify(list, null, 2));
src/listing.js:43:    console.log(NO_TRANSACTIONS);
src/listing.js:58:  console.log(formatTable(rows, { right: [0, 3] }));
src/listing.js:59:  console.log(\u0024{count});

$ grep -n "nextId" src/commands/*.js
∅

$ grep -rnE "=== undefined \? (today|currentMonth)\(\)|\?\? currentMonth\(\)" src
∅

$ grep -n 'validateDataOption(' src/listing.js src/commands/*.js
src/listing.js:31:  validateDataOption(options, usage);
src/commands/budget.js:46:  validateDataOption(options, usage);
src/commands/edit.js:56:  validateDataOption(options, USAGE);
src/commands/export.js:27:  validateDataOption(options, USAGE);
src/commands/import.js:32:  validateDataOption(options, USAGE);
src/commands/recurring.js:110:  validateDataOption(options, usage);
src/commands/serve.js:26:  validateDataOption(options, USAGE);

$ grep -nE '\}(은|는|이|가|을|를)[ ,]' src/*.js src/commands/*.js | grep -v withParticle
src/store.js:130:      throw invalid(`거래 #${id}가 두 번 있습니다`);

$ grep -rn 'function parseName' src
src/input.js:45:export function parseName(args, usage, label) {

$ grep -n "from '../category.js'" src/commands/account.js
∅

$ grep -n "parseName" src/category.js
∅

$ grep -nE '^function (output|assertError)\b' test/*.test.js
∅

$ grep -nF 'replace(/ +/g' test/category.test.js
∅
```

- 단일 명령 14개는 모두 parseCommand를 호출한다. help.js는 --data를 받지 않아 플랜의 예외대로 parseOptions를 쓴다.
- listing.js의 출력 네 곳은 printTransactions에 있다. parseCommand, parseSubcommand, parseListingArgs는 도움말 문자열을 반환하고 각 명령이 출력한다.
- 거래 번호 뒤의 고정 조사 ‘가’는 사용자 출력 보존을 위해 남겼다. withParticle을 적용하면 일부 번호에서 ‘이’로 바뀐다.

## 플랜과 달라진 점

- appendTransactions는 push(...transactions)의 함수 인자 개수 한도를 피하기 위해 거래를 한 건씩 순서대로 붙인다. 150,000건을 한 번에 넘겨 추가 순서와 다음 번호가 맞는지 확인했다.

## 리뷰와 병합

- 리뷰 r1에서 critical 0건, major 0건, minor 2건. 리뷰 뒤 npm test 342건 통과, 실패 0건.
- 테스트에서 이름이 다른 유사 도우미는 플랜의 정리 범위에 맞춰 유지했다. 해당 위치와 공용화 제안은 review-r1.json에 있다.
- 중복 거래 번호 진단의 고정 조사 ‘가’는 기존 CLI 오류 문구를 보존하기 위해 유지했다. 문구를 바꿀 경우 별도 변경으로 다룰 수 있다.
- main을 859bfe6에서 840f214로 fast-forward 했고, U30 작업 공간과 브랜치를 정리했다.
