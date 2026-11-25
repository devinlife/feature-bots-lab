# bot 설정 변경 기록

## v1 (2026-11-25)

- 흐름: owner → Planner(플랜) → Implementer(구현·검증·합치기) ⇄ Reviewer(리뷰, 최대 2회차).
- feature 템플릿에서 사람 승인(approve)을 뺐다. 작업 단위를 주는 owner가 단위가 끝난 뒤 결과를 리뷰하고 bot을 고친다.
- Orca 기본 방식(bot은 조정자, 코드 일은 worker에게)을 SOUL로 덮어 bot이 직접 읽고 고친다. 단위마다 `--chat new`로 새 대화를 열어 문맥이 쌓이지 않게 한다.
- Item 대신 단위 폴더 파일(plan, review, result, log)로 상태를 남긴다.

## v2 (2026-11-25, U01 뒤)

U01에서 리뷰가 같은 종류의 문제(인자·옵션을 무시하는 분기)를 회차마다 하나씩 찾아 2회차 상한에 걸려 멈췄다. r1은 `help --nope`, r2는 `--version --nope`였다.

- Planner: 플랜에 "점검 항목"(바뀌는 명령·함수마다 확인할 관례)을 둔다. 세 bot이 같은 기준을 본다.
- Implementer: 리뷰 전에 점검 항목으로 스스로 점검하고 직접 돌려 본다. 지적을 고칠 때 같은 종류를 모두 찾아 고친다. 리뷰 요청에 검토 대상 HEAD와 앞 회차 HEAD를 넣는다.
- Reviewer: 한 번에 모두 찾고 같은 종류는 한 지적에 모든 자리를 적는다. 2회차부터는 앞 지적과 고친 변경만 보고, 옛 코드에서 새로 찾은 것은 critical이 아니면 minor. 경중 기준을 구체화했다(드문 입력 조합의 관례 어긋남은 minor).

## v3 (U02 뒤)

U02의 r1은 minor 4건뿐이었는데 Implementer가 minor를 고친 뒤 r2를 요청했다(리뷰 한 회차 낭비).

- Implementer: minor만 고쳤으면 다시 리뷰하지 않고 `npm test` 뒤 합친다.

## v4 (U03 중)

U03에서 Implementer(Codex)가 플랜에 없는 저장소 잠금·nextId 한도 검사를 더했고, Reviewer는 잠금의 결함을 고치라는 major 2건을 냈다(범위 밖 코드를 더 단단히 만드는 쪽으로 흐름).

- Implementer: 플랜에 없는 방어 코드를 더하지 않는다. 필요해 보이면 result.md "제안"에 적는다.
- Reviewer: 요청·플랜 밖 기능·방어 코드는 고치라고 하지 않고 빼라고 지적한다(major).
- owner 개입: U03 대화에 잠금을 빼라고 알렸다.

## v5 (U04 뒤)

v4 뒤 새 대화로 시작한 U04에서도 Implementer가 "플랜 보완"(표의 개행 이스케이프, 합계 BigInt 정밀도)을 더했다. Reviewer가 v4 규칙대로 빼라는 major로 잡아 r2에서 통과했지만 한 회차가 더 들었다.

- Implementer: 범위 규칙을 맨 끝 "Never"에서 구현 단계(3번) 본문으로 옮기고 이유(리뷰 회차 증가)를 붙였다.

## v6 (U08 ∥ U10 뒤)

병렬 실험에서 U10이 늦게 끝나 rebase 중 help 테스트 충돌을 스스로 풀고 합쳤다. 테스트 충돌이라 문제없었지만, 코드 충돌을 푼 결과는 리뷰 없이 main에 들어갈 수 있다.

- Implementer: 충돌은 두 쪽을 살려 풀고, `src/` 충돌을 풀었으면 합치기 전에 리뷰를 한 회차 더 요청한다. 푼 충돌을 result.md에 적는다.
