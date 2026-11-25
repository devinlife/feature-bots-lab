상태: 완료

## 커밋

- `a28adfdff11ccb91a1cc75897acaca3a93c94de1` 거래 목록과 검색에 계좌 필터를 더한다
- `1fbe80f2b55b0e4f7a4dad3abb62ecfb56dd448d` 거래와 월별·연간 집계를 내보내는 JSON API를 만든다
- `50f9408b3bd4bf0489095d91bd5a1b9ed371ccbd` 로컬 JSON API를 실행하는 serve 명령을 더한다
- `dbfb3ff8e5ada44b8fd4efaa0bd7308eadb4df0e` API 경로를 그대로 비교하고 공용 입력 검증을 재사용한다

## 검증

- `npm test` 214개 통과.
- 기본 포트 4780의 IPv4 루프백 바인딩과 실제 Ctrl+C 종료 코드 0을 확인했다. SIGTERM 종료는 자식 프로세스 테스트로 확인했다.
- `main`에 fast-forward 병합하고 작업 공간과 단위 브랜치를 정리했다.

## 리뷰

- 2회차에서 critical 0, major 0, minor 1.
- 남긴 minor는 자동 종료 테스트가 SIGTERM만 다룬다는 점이다. 요청의 자동 테스트 조건을 충족하며 SIGINT는 수동 검증했다.

## 플랜과 달라진 점

- 첫 물음표에서 경로와 쿼리를 분리했다. 이중 슬래시 경로를 URL 호스트로 해석하는 오류를 수정하고 회귀 테스트를 추가했다.
- 기본 달·해 계산과 빈 옵션 값 검증을 기존 CLI에서도 공용 함수로 재사용했다.
