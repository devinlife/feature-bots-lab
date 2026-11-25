# Orca bot 셋으로 기능 개발하기: 구성과 일하는 방식

2026-11-25 23:33 ~ 2026-11-26 02:47(3시간 13분). owner(Claude Code 세션 하나)가 Orca bot 셋(Planner, Implementer, Reviewer)에게 작업 단위 30개를 차례로 넘겨 가계부 CLI·웹 앱 `gagyebu`를 PoC 수준까지 만들었다. owner는 시작 bot(Planner)에게만 단위를 넘기고, 넘긴 뒤의 플랜·구현·리뷰·합치기는 bot들이 메일로 주고받으며 끝냈다. 단위가 끝날 때마다 owner가 결과를 확인하고 bot 설정(SOUL.md)을 고쳤다. 설정은 v1에서 v10까지 바뀌었다.

## 결과 요약

| 항목 | 값 |
| --- | --- |
| 작업 단위 | 30개(U01–U30). 계획 24개 + 외부 감사로 더한 정리·결함 단위 6개 |
| 걸린 시간 | 벽시계 3시간 13분(단위 시간의 합은 4시간 25분, 병렬로 줄었다). 단위 하나 중앙값 8.4분(5.2~17.6분) |
| 리뷰 | 리뷰 58번. 1회차로 끝난 단위 11, 2회차 11, 3회차 7, 4회차 1. 1회차에서만 critical 1, major 24, minor 61 |
| 결과물 | `gagyebu`: 명령 21개, 소스 3,404줄, 테스트 6,208줄(342개, 모두 통과), 커밋 126개 |
| owner 개입 | 작업 중 대화에 직접 지시 3번(U01 r3 허락, U03 범위 바로잡기, U13 통합 결함 재개) |
| 외부 감사 | 2번(Opus 서브에이전트, 읽기 전용). 감사 2 판정 "PoC 수준으로 일관된 코드베이스" |

## 구성

### 리포 두 개

| 리포 | 역할 |
| --- | --- |
| `/Users/watson/dev-workspace/gagyebu` | 결과물. Orca에 등록. bot이 작업 공간(worktree)에서 구현하고 `main`에 fast-forward로만 합친다. 원격 없음 |
| `/Users/watson/dev-workspace/feature-bots-lab` | 실험 기록. bot 설정 원본(`bots/`), 단위 요청과 bot 산출물(`units/`), 관찰(`notes/`), 도구(`tools/`), 이 보고서 |

### bot 셋

| bot | 하네스·모델 | 실행 권한 | 맡은 일 |
| --- | --- | --- | --- |
| Planner | Claude Code, Sonnet 5.5 | `bypassPermissions`, 집 `~/.orca/bots/planner` | 단위 요청을 읽고 리포를 읽어 커밋 단위 플랜을 쓴다. 리포는 읽기만 한다 |
| Implementer | Codex CLI, gpt-6.2-sol(effort medium) | `danger-full-access`, 승인 없음 | 작업 공간을 만들어 플랜대로 커밋하고 검증(`npm test`)하고 리뷰를 받아 `main`에 합치고 정리한다 |
| Reviewer | Claude Code, Sonnet 5.5 | `bypassPermissions` | 작업 공간의 변경을 읽고 경중을 붙인 지적을 JSON으로 남긴다. 파일을 고치지 않는다(지시로만) |

- bot의 이름·하네스는 owner(사람)가 Orca 화면에서 만들 때 정했다. 그 뒤의 모든 설정은 각 bot 집의 `SOUL.md` 한 파일이다. owner는 `feature-bots-lab/bots/<bot>.SOUL.md`를 고치고 `tools/install-souls.sh`로 복사했다.
- Orca는 bot에게 자체 규칙을 준다. 기본은 "bot은 조정자이고 코드 일은 worker에게, 약속마다 Item을 만든다"이다. SOUL.md로 이것을 덮어 bot이 직접 읽고 고치고, 상태는 Item 대신 단위 폴더 파일로 남기게 했다.
- Claude 계열 bot은 사용자의 전역 Claude Code 설정(스킬 목록, MCP 도구, 훅)을 그대로 물려받는다. 첫 호출 문맥이 약 58K 토큰이었다.

### owner(이 세션)

- 단위 요청(`units/<단위>/request.md`)을 쓰고 `tools/send-unit.sh <단위>`로 Planner에게 넘긴다.
- `Monitor`로 모든 단위의 `log.md`를 지켜보다가 리뷰 결과·완료·멈춤·15분 정체를 알림으로 받는다.
- 단위가 끝나면 `tools/verify-main.sh`(프라이머리가 깨끗한 main인지, 테스트, 남은 작업 공간, bot이 SOUL을 고쳤는지)를 돌리고 실제 명령을 손으로 돌려 확인한다. 웹 단위는 서버를 띄워 `curl`로 확인했다.
- 결과를 보고 다음 요청을 고치거나 bot 설정을 고친다. 두 번은 Opus 서브에이전트에게 읽기 전용 외부 감사를 맡겼다.

## 일하는 방식

```
owner ──handoff(--chat new)──▶ Planner ──handoff(--chat new)──▶ Implementer ──question(--chat new)──▶ Reviewer
  ▲                              │ plan.md                        │ worktree, 커밋, npm test          │ review-rN.json
  │◀──── Planner의 마지막 메시지 ─┘                                 │◀──────── 답(마지막 메시지) ───────┘
  │                                                                 │ (critical·major면 고쳐 다시 question)
  │                                                                 ▼
  └──────────── log.md·result.md를 Monitor로 본다 ◀──── main fast-forward, 작업 공간 삭제, result.md
```

### 메일

모든 넘김은 `orca orchestration send --to bot:<이름>`이다.

| 종류 | 쓰임 | 동작 |
| --- | --- | --- |
| `handoff` | owner→Planner, Planner→Implementer | 받은 bot이 일을 넘겨받는다. 받은 bot의 마지막 메시지가 보낸 쪽에 메일로 돌아온다 |
| `question` | Implementer→Reviewer | Reviewer의 마지막 메시지가 답으로 물은 대화에 돌아와 Implementer를 깨운다 |
| `status` | owner→진행 중인 대화 | 일거리 없는 알림. 진행 중인 Implementer가 다음 턴에 읽고 따랐다(U03) |

- 단위마다 `--chat new`로 새 대화를 연다. 대화가 쌓이지 않고, 바뀐 SOUL.md가 다음 단위부터 바로 적용되며, 단위끼리 병렬로 돈다.
- 진행 중인 단위에 개입할 때는 `orca bot chats --bot <이름>`으로 그 단위 대화를 찾아 `--chat <id>`로 보냈다.

### 단위 폴더 계약

| 파일 | 쓰는 쪽 | 내용 |
| --- | --- | --- |
| `request.md` | owner | 요청, 완료 조건, 범위 밖 |
| `plan.md` | Planner | 지금 상태, 재사용과 자리, 요구사항, 커밋 목록(1~5), 점검 항목, 정한 것 |
| `handoff.txt`, `review-rN-request.txt` | Planner, Implementer | 넘김 본문(경로, 회차, HEAD) |
| `review-rN.json` | Reviewer | `{"findings":[{"severity","file","text","previous"}]}` |
| `result.md` | Implementer | 첫 줄 `상태: 완료/멈춤`, 커밋, 테스트, 리뷰 회차, 남긴 minor, 푼 충돌, 제안 |
| `log.md` | 모두 | `<시각> <bot> <사건>` 한 줄씩. owner의 감시와 시간 집계의 원천 |

### 판정과 되돌아가기

- 통과 기준은 Pod와 같게 "critical·major가 없으면 통과"다. 다만 판정은 엔진이 아니라 Implementer가 SOUL을 읽고 한다.
- 일반 리뷰는 최대 2회차, rebase 충돌을 푼 뒤의 리뷰는 따로 최대 2회차다. 넘으면 `상태: 멈춤`으로 끝내고 owner가 본다.
- minor만 고쳤으면 다시 리뷰하지 않는다. 범위 밖 코드는 빼라고 지적하되, 데이터 손실을 막는 작은 검사는 예외로 owner에게 넘긴다.

### 병렬

- 독립된 단위 둘(마지막에는 셋)을 동시에 보냈다. Implementer는 대화마다 따로 돌았고 작업 공간도 단위마다 따로였다.
- 늦게 끝난 단위가 `git rebase main`으로 충돌을 풀고, `src/` 충돌이면 리뷰를 한 회차 더 받았다. 충돌이 없으면 `range-diff`로 리뷰한 패치가 그대로인지 확인하고 합쳤다(U29).

## bot 설정의 변천

| 판 | 계기 | 바꾼 것 |
| --- | --- | --- |
| v1 | 시작 | Planner→Implementer⇄Reviewer, 사람 승인 없음, worker·Item 없이 bot이 직접 |
| v2 | U01: 같은 종류 문제를 회차마다 하나씩 찾아 2회차에 멈춤 | Planner 점검 항목, Implementer 자체 점검·같은 종류 모두 고치기, Reviewer 한 번에 모두 찾기·2회차는 고친 변경만·경중 기준 |
| v3 | U02: minor만 고치고 다시 리뷰 | minor만 고쳤으면 리뷰 없이 합친다 |
| v4 | U03: Codex가 플랜 밖 파일 잠금을 넣고 Reviewer는 그 결함을 고치라 함 | 플랜 밖 방어 코드 금지, Reviewer는 빼라고 지적 |
| v5 | U04: v4 뒤에도 "플랜 보완"을 넣음 | 금지를 "Never"에서 구현 단계 본문으로 옮기고 이유를 붙임 |
| v6 | U08∥U10 병렬: rebase 충돌을 리뷰 없이 합침 | `src/` 충돌을 풀면 리뷰 한 회차 더 |
| v7 | 외부 감사 1: 단위 사이 복사 누적 | Planner "재사용과 자리", Implementer 두 번째 복사는 공용으로, Reviewer grep으로 복사 찾기. 정리 단위 U25·U26 |
| v8 | U11: 범위 규칙이 데이터 파일 덮어쓰기 방지까지 뺌 | 데이터 손실 방지 검사는 예외 |
| v9 | U12∥U13: 충돌 뒤 리뷰가 통합 결함을 찾았는데 회차 상한에 걸림 | 충돌 뒤 리뷰는 회차를 따로 센다 |
| v10 | 외부 감사 2: 짚은 기존 복사를 범위 밖으로 남김, 단위 사이 참조 결함 | 짚은 복사는 모든 벌을 모은다, Reviewer가 단위 사이 참조를 본다. 결함 단위 U28·U29, 정리 단위 U30 |

자세한 근거는 `bots/CHANGELOG.md`, 단위별 관찰은 `notes/observations.md`.

## 단위별 기록

`python3 tools/unit-stats.py`의 출력(분 단위). "첫구현"은 Implementer 시작부터 첫 리뷰 요청까지, "리뷰"는 Reviewer가 쓴 시간의 합이다.

| 단위 | 내용 | 전체 | 플랜 | 첫구현 | 리뷰 | 회차 | 비고 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| U01 | CLI 골격 | 6.3 | 0.6 | 1.1 | 0.9 | 3 | 2회차 상한에 멈춤, owner 재개 |
| U02 | 데이터 저장소 | 5.5 | 1.2 | 2.0 | 0.7 | 2 | |
| U03 | 거래 추가 | 8.0 | 1.2 | 3.2 | 1.2 | 2 | 플랜 밖 잠금, owner 개입 |
| U04 | 거래 목록 | 7.2 | 1.6 | 3.1 | 1.1 | 2 | |
| U05 | 입력 편의 | 9.2 | 2.1 | 3.0 | 3.1 | 1 | |
| U06 | 수정·삭제 | 6.6 | 1.1 | 3.4 | 0.9 | 2 | |
| U07 | 분류 관리 | 6.5 | 1.3 | 3.9 | 0.5 | 1 | |
| U08 | 월 요약 | 5.3 | 1.1 | 2.6 | 0.5 | 1 | U10과 병렬 |
| U09 | 예산 | 6.8 | 1.1 | 4.3 | 0.6 | 1 | U11과 병렬 |
| U10 | 검색·태그 | 6.3 | 1.2 | 3.5 | 0.6 | 1 | 병렬, rebase 충돌 해결 |
| U11 | CSV 내보내기 | 9.7 | 1.1 | 4.0 | 1.6 | 3 | 병렬, 충돌 뒤 리뷰 |
| U12 | CSV 가져오기 | 9.0 | 1.8 | 3.7 | 1.6 | 2 | 병렬 |
| U13 | 계좌 | 14.8 | 1.4 | 4.7 | 2.4 | 4 | U12와의 통합 결함, owner 재개 |
| U14 | 이체·잔액 | 10.4 | 1.7 | 4.6 | 1.7 | 3 | |
| U15 | 반복 거래 | 13.3 | 1.4 | 5.5 | 2.6 | 3 | 셋 병렬 |
| U16 | 연간 보고 | 5.2 | 0.8 | 2.8 | 0.4 | 1 | 공용 파일 안 건드림(U25 효과) |
| U17 | 막대 차트 | 5.3 | 1.0 | 3.2 | 0.5 | 1 | |
| U18 | 되돌리기 | 12.0 | 1.5 | 4.3 | 2.0 | 3 | r1 critical(데이터 손실) |
| U19 | 백업·복원 | 8.3 | 1.6 | 4.6 | 0.8 | 1 | 셋 병렬 |
| U20 | 웹 서버·API | 8.4 | 1.4 | 3.7 | 1.3 | 2 | |
| U21 | 웹 보고서 | 11.1 | 1.1 | 4.7 | 1.6 | 3 | 셋 병렬 |
| U22 | 웹 거래 추가 | 12.1 | 2.3 | 5.5 | 2.3 | 2 | |
| U23 | 통계 | 6.1 | 1.1 | 3.1 | 0.8 | 2 | |
| U24 | 설명서·끝-끝 시험 | 9.1 | 1.5 | 4.0 | 1.5 | 2 | Planner가 이체 왕복 공백 발견 → U27 |
| U25 | 공용 로직 정리 | 17.6 | 2.6 | 8.3 | 2.6 | 2 | 감사 1 대응 |
| U26 | 문구 정리 | 13.3 | 1.9 | 4.0 | 1.8 | 3 | |
| U27 | CSV 이체 왕복 | 6.5 | 1.4 | 3.4 | 0.7 | 1 | |
| U28 | 참조 무결성 | 6.2 | 1.4 | 2.9 | 0.9 | 1 | 감사 2 대응, U29와 병렬 |
| U29 | 손상 파일 복원 | 8.8 | 1.2 | 3.1 | 1.4 | 2 | 감사 2 대응, rebase 뒤 range-diff 확인 |
| U30 | 명령 상용구 정리 | 10.0 | 2.5 | 5.3 | 1.4 | 1 | 감사 2 대응 |

## 토큰 사용

`python3 tools/bot-usage.py`(Claude는 세션 기록의 usage, Codex는 rollout의 마지막 누적값). 청구액이 아니다.

| bot | 세션 | 새 입력 | 캐시 읽기 | 캐시 쓰기 | 출력 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Planner | 30 | 690 | 24.1M | 1.7M | 303K |
| Implementer | 30 | 2.5M | 64.8M | – | 431K |
| Reviewer | 58 | 768 | 32.1M | 4.1M | 341K |

## 다시 돌리려면

1. Orca 화면에서 bot 셋을 만든다(Planner·Reviewer는 Claude Code, Implementer는 Codex).
2. `feature-bots-lab/tools/install-souls.sh`로 SOUL을 설치한다(`--check`는 차이만 본다).
3. `units/<단위>/request.md`를 쓰고 `tools/send-unit.sh <단위>`.
4. 단위가 끝나면 `tools/verify-main.sh`, 전체 집계는 `tools/unit-stats.py`·`tools/bot-usage.py`.
