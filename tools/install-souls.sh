#!/bin/sh
# bots/<bot>.SOUL.md를 ~/.orca/bots/<bot>/SOUL.md로 복사한다. --check는 복사하지 않고 차이만 보인다(bot이 스스로 고쳤는지 확인).
set -e
cd "$(dirname "$0")/.."
for b in planner implementer reviewer; do
  dst="$HOME/.orca/bots/$b/SOUL.md"
  if [ "$1" = "--check" ]; then
    diff -q "bots/$b.SOUL.md" "$dst" >/dev/null && echo "$b: 같음" || { echo "$b: 다름"; diff "bots/$b.SOUL.md" "$dst" || true; }
  else
    cp "bots/$b.SOUL.md" "$dst" && echo "$b: 설치"
  fi
done
