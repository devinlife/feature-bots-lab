상태: 완료

## main에 병합한 커밋

- `fa75dd1` 옵션 파서를 더한다
- `0a1e6ce` CLI 진입점과 help 명령을 더한다
- `e4c6ee5` help의 알 수 없는 옵션을 사용법 오류로 처리한다
- `2d55e5b` help와 버전의 잘못된 인자를 사용법 오류로 처리한다

## 검증과 리뷰

- `npm test` 12개 통과. CLI 직접 실행 16건에서 종료 코드와 stdout·stderr를 확인했다.
- 리뷰는 3회차까지 진행했다. 최종 리뷰에서 critical·major 0건이었다.
- 남긴 minor 1건은 `gagyebu help --help=nope`의 오류 문구에 쓰인 조사(`--help은`)다. 플랜에 적힌 깃발 오류 문구 형식을 유지하고 리뷰를 통과한 HEAD를 병합했다.
- main에 fast-forward로 병합하고 작업 공간과 `unit/U01` 브랜치를 정리했다.

## 플랜과 달라진 점

리뷰에서 발견한 사용법 오류를 처리하기 위해 두 커밋을 추가했다. `help`, `--help`, `--version`은 모르는 옵션과 남는 위치 인자를 오류와 사용법을 출력한 뒤 종료 코드 2로 처리한다. `gagyebu help --help`는 도움말을 출력한다.
