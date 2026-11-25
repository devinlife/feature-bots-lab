# 명령 상용구 정리

## 요청

외부 감사 2가 찾은, 공용 함수가 없어 명령마다 복사된 상용구를 정리한다. 사용자에게 보이는 동작은 바꾸지 않는다(기존 테스트가 그대로 통과해야 한다).

## 완료 조건

- 단일 명령용 `parseCommand(argv, spec, usage)`를 두고, 지금 14개 명령 파일에 복사된 "옵션 해석 → 오류면 UsageError → `--help`면 사용법 출력 → 남는 인자 검사" 블록을 바꾼다. `parseSubcommand`와 같은 약속을 쓰고, 공용 함수 안에서 `console.log`를 하지 않게 한다(출력은 명령이 한다).
- 여러 건 추가 `appendTransactions`를 두어 `import`와 `recurring apply`가 쓴다(한 건 `appendTransaction`과 같은 규칙).
- 기본 날짜(오늘)·기본 달(이번 달)을 정하는 함수 하나씩을 두고 모든 자리가 쓴다.
- 바로 뒤에 `loadData`를 부르면서 `validateDataOption`을 먼저 다시 부르는 곳을 없앤다.
- 조사를 직접 적은 문구(`input.js`의 하드코딩된 `는` 등)를 `withParticle`로 바꾼다.
- 계좌 이름 해석이 `category.js`의 `parseName`을 빌려 쓰지 않게, 이름 해석을 공용 자리로 옮긴다.
- 테스트 도우미: `output`·`assertError`의 남은 복사를 `test/helpers.js`로 모으고, `category.test.js`가 공백을 줄이지 않고 표 칸 맞춤을 확인한다.
- `grep`으로 위 상용구가 명령 파일에 남지 않았는지 확인하고 그 결과를 result.md에 적는다.

## 범위 밖

- 새 기능, 동작 변화
