# 단위별 관찰

## U01 CLI 골격

- 흐름은 기대대로 돌았다. owner → Planner 3초, Planner 플랜 38초, Implementer 시작 8초, 구현 1분, 리뷰 r1 20초, 고침 26초, r2 15초.
- bot 사이 메일이 대화를 깨운다. question의 답은 물은 대화로 돌아오고, handoff를 받은 bot의 마지막 메시지는 넘긴 쪽(owner 포함)에 메일로 돌아온다.
- 문제: 리뷰가 같은 종류의 문제를 회차마다 하나씩 찾았다(r1 `help --nope`, r2 `--version --nope`). 2회차 상한에 걸려 멈췄다. → v2.
- 개입: owner가 Implementer의 U01 대화에 r3 허락과 점검 지시를 보냈다(`--chat <id>`).

## U02 데이터 저장소 (v2)

- 5분 30초. 플랜 1분 11초(점검 항목 포함), 구현 2분, r1 33초 minor 4, 고침 45초, r2 11초 minor 2.
- v2 효과: major 없이 r1 통과. 점검 항목이 구체적이었다(함수마다 오류 종류, 종료 코드, 임시 파일).
- minor 지적의 질이 좋다(파일 권한 보존, 프로그램 오류를 DataError로 삼키는 것). Implementer가 고쳤다.
- 낭비: minor만 고치고 r2를 요청했다. → v3.
