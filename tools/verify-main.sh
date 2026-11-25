#!/bin/sh
# 단위가 끝난 뒤 owner가 돌리는 독립 확인: 프라이머리가 깨끗한 main인지, 테스트, 남은 작업 공간, bot이 SOUL을 고쳤는지.
P=/Users/watson/dev-workspace/gagyebu
cd "$P" || exit 1
echo "== $(git status --short --branch | head -5 | tr '\n' ' ')"
git log --oneline -8
npm test 2>&1 | grep -E "^ℹ (tests|pass|fail) "
echo "== worktrees: $(git worktree list | wc -l | tr -d ' '), branches: $(git branch | tr -d ' *' | tr '\n' ' ')"
"$(dirname "$0")/install-souls.sh" --check | grep -v ": 같음" || echo "SOUL 모두 같음"
