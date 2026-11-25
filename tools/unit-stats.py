#!/usr/bin/env python3
"""units/*/log.md의 시간 기록으로 단위마다 걸린 시간과 리뷰 회차를 표로 보인다."""
import re, sys, pathlib
from datetime import datetime

root = pathlib.Path(__file__).resolve().parent.parent / 'units'

def events(p):
    out = []
    for line in p.read_text().splitlines():
        m = re.match(r'(\S+)\s+(\S+)\s+(.*)', line.strip())
        if not m:
            continue
        try:
            t = datetime.fromisoformat(m[1])
        except ValueError:
            continue
        out.append((t, m[2], m[3]))
    return out

def first(ev, who, what):
    return next((t for t, w, s in ev if w == who and s.startswith(what)), None)

def last(ev, who, what):
    ts = [t for t, w, s in ev if w == who and s.startswith(what)]
    return ts[-1] if ts else None

def mins(a, b):
    return f'{(b - a).total_seconds() / 60:5.1f}' if a and b else '    -'

rows = []
for d in sorted(p for p in root.iterdir() if p.is_dir()):
    log = d / 'log.md'
    if not log.exists():
        continue
    ev = events(log)
    sent = first(ev, 'owner', '보냄')
    p0, p1 = first(ev, 'planner', '시작'), first(ev, 'planner', '넘김')
    i0 = first(ev, 'implementer', '시작')
    r1 = first(ev, 'implementer', '리뷰 r1 요청')
    end = last(ev, 'implementer', '완료') or last(ev, 'implementer', '멈춤')
    rounds = sum(1 for _, w, s in ev if w == 'reviewer' and re.match(r'r\d+ 끝', s))
    review = sum((b - a).total_seconds() for a, b in zip(
        [t for t, w, s in ev if w == 'reviewer' and re.match(r'r\d+ 시작', s)],
        [t for t, w, s in ev if w == 'reviewer' and re.match(r'r\d+ 끝', s)])) / 60
    res = (d / 'result.md')
    state = res.read_text().splitlines()[0].replace('상태:', '').strip() if res.exists() else '진행 중'
    rows.append((d.name, state, mins(sent, end), mins(sent, p0), mins(p0, p1), mins(i0, r1), f'{review:5.1f}', rounds))

print(f"{'단위':6} {'상태':6} {'전체':>5} {'대기':>5} {'플랜':>5} {'첫구현':>5} {'리뷰':>5} 회차")
for r in rows:
    print(f'{r[0]:6} {r[1]:6} {r[2]} {r[3]} {r[4]} {r[5]} {r[6]} {r[7]}')
