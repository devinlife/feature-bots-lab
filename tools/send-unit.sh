#!/bin/sh
# 작업 단위 하나를 Planner에게 넘긴다. units/<단위>/request.md의 첫 줄(# 제목)이 메일 제목이 된다.
set -e
cd "$(dirname "$0")/.."
u="$1"; d="$PWD/units/$u"
[ -f "$d/request.md" ] || { echo "오류: $d/request.md 없음" >&2; exit 2; }
title=$(head -1 "$d/request.md" | sed 's/^# *//')
echo "$(date -Iseconds) owner 보냄" >> "$d/log.md"
{ echo "단위: $u"; echo "단위 폴더: $d"; echo "요청: $d/request.md"; echo; cat "$d/request.md"; } > "$d/owner-handoff.txt"
orca orchestration send --to bot:planner --chat new --type handoff --subject "[$u] $title" --body-file "$d/owner-handoff.txt" --json
