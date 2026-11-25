상태: 멈춤

2차 리뷰에 major 1건이 남아 병합을 중단했다. `gagyebu --version --nope`가 버전 0.1.0을 출력하고 종료 코드 0을 반환한다. 명세는 알 수 없는 옵션에 오류와 사용법을 출력하고 종료 코드 2를 반환하도록 정한다.

작업 공간: `/Users/watson/orca/workspaces/gagyebu/u01` (브랜치 `unit/U01`, HEAD `e4c6ee5`)

검증: `npm test` 11개 통과. 위 major는 직접 실행으로 재현했다.

2차 리뷰에서 1차의 help 옵션 오류가 해결됐음을 확인했다. minor 1건은 `gagyebu help nope`가 위치 인자를 무시하고 종료 코드 0을 반환하는 문제다.
