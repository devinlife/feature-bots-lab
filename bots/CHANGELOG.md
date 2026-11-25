# bot 설정 변경 기록

## v1 (2026-11-25)

- 흐름: owner → Planner(플랜) → Implementer(구현·검증·합치기) ⇄ Reviewer(리뷰, 최대 2회차).
- feature 템플릿에서 사람 승인(approve)을 뺐다. 작업 단위를 주는 owner가 단위가 끝난 뒤 결과를 리뷰하고 bot을 고친다.
- Orca 기본 방식(bot은 조정자, 코드 일은 worker에게)을 SOUL로 덮어 bot이 직접 읽고 고친다. 단위마다 `--chat new`로 새 대화를 열어 문맥이 쌓이지 않게 한다.
- Item 대신 단위 폴더 파일(plan, review, result, log)로 상태를 남긴다.
