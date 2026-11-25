# 웹 서버와 JSON API

## 요청

`gagyebu serve`로 로컬 웹 서버를 띄우고, 거래와 요약을 JSON API로 내보낸다. 보고서 화면은 다음 단위다.

## 완료 조건

- `serve [--port <번호>] [--data <경로>]`: `node:http`로 `127.0.0.1`에만 연다. 기본 포트 4780, `--port 0`은 빈 포트. 뜨면 `http://127.0.0.1:<포트> 에서 듣고 있습니다 (Ctrl+C로 끝냅니다)` 한 줄. 포트가 쓰이면 `오류: 포트 <N>을 쓸 수 없습니다`(종료 1). SIGINT·SIGTERM에 서버를 닫고 종료 0.
- 요청마다 데이터 파일을 새로 읽는다(CLI로 더한 거래가 바로 보인다).
- `GET /api/transactions?from=&to=&type=&category=&account=&tag=`: `list --json`과 같은 필터·정렬·결과. 잘못된 값은 400과 `{ "error": "<오류 문구>" }`.
- `GET /api/summary?month=YYYY-MM`: `summary --json`과 같은 결과. 기본 이번 달.
- `GET /api/report?year=YYYY`: `report --json`과 같은 결과.
- 그 밖의 경로 404, GET이 아닌 메서드 405, 모두 JSON 오류 본문. 데이터 파일 오류는 500과 오류 문구.
- 응답은 `content-type: application/json; charset=utf-8`.
- CLI 명령과 같은 함수를 불러 결과를 만든다(같은 로직을 두 번 쓰지 않는다).
- 테스트: `--port 0`으로 띄워 `fetch`로 각 경로·필터·오류 코드를 확인하고, CLI `--json` 출력과 같은지 대조한다. 서버를 자식 프로세스로 띄운 테스트 하나로 시작 문구와 SIGTERM 종료를 확인한다.

## 범위 밖

- HTML 화면, 쓰기 API(뒤 단위), 인증
