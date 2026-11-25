# 단위별 관찰

## U01 CLI 골격

- 흐름은 기대대로 돌았다. owner → Planner 3초, Planner 플랜 38초, Implementer 시작 8초, 구현 1분, 리뷰 r1 20초, 고침 26초, r2 15초.
- bot 사이 메일이 대화를 깨운다. question의 답은 물은 대화로 돌아오고, handoff를 받은 bot의 마지막 메시지는 넘긴 쪽(owner 포함)에 메일로 돌아온다.
- 문제: 리뷰가 같은 종류의 문제를 회차마다 하나씩 찾았다(r1 `help --nope`, r2 `--version --nope`). 2회차 상한에 걸려 멈췄다. → v2.
- 개입: owner가 Implementer의 U01 대화에 r3 허락과 점검 지시를 보냈다(`--chat <id>`).
