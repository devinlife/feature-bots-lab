#!/usr/bin/env python3
"""bot마다 세션 수와 토큰 사용량을 센다. Claude bot은 ~/.claude/projects의 세션 기록, Codex bot은 ~/.codex/sessions의 rollout에서 읽는다."""
import json, glob, os, sys
from datetime import datetime, timezone

since = datetime.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else '2026-11-25T23:30:00+09:00')
home = os.path.expanduser('~')

def claude(bot):
    sessions, usage, seen = 0, dict(input=0, output=0, cache_read=0, cache_write=0), set()
    for f in glob.glob(f'{home}/.claude/projects/-Users-watson--orca-bots-{bot}/*.jsonl'):
        used = False
        for line in open(f):
            d = json.loads(line)
            if d.get('type') != 'assistant':
                continue
            ts = d.get('timestamp')
            if not ts or datetime.fromisoformat(ts.replace('Z', '+00:00')) < since:
                continue
            m = d['message']; mid = m.get('id')
            if mid in seen:
                continue
            seen.add(mid); used = True
            u = m.get('usage', {})
            usage['input'] += u.get('input_tokens', 0); usage['output'] += u.get('output_tokens', 0)
            usage['cache_read'] += u.get('cache_read_input_tokens', 0); usage['cache_write'] += u.get('cache_creation_input_tokens', 0)
        sessions += used
    return sessions, usage

def codex(bot):
    sessions, usage = 0, dict(input=0, output=0, cache_read=0, cache_write=0)
    for f in glob.glob(f'{home}/.codex/sessions/2026/11/2[56]/*.jsonl'):
        lines = open(f).readlines()
        meta = json.loads(lines[0]).get('payload', {})
        if meta.get('cwd') != f'{home}/.orca/bots/{bot}':
            continue
        if datetime.fromisoformat(meta.get('timestamp', '1970-01-01T00:00:00Z').replace('Z', '+00:00')) < since:
            continue
        last = None
        for line in lines:
            d = json.loads(line)
            if d.get('type') == 'event_msg' and d['payload'].get('type') == 'token_count' and d['payload'].get('info'):
                last = d['payload']['info']['total_token_usage']
        if last:
            sessions += 1
            usage['input'] += last.get('input_tokens', 0) - last.get('cached_input_tokens', 0)
            usage['cache_read'] += last.get('cached_input_tokens', 0)
            usage['output'] += last.get('output_tokens', 0)
    return sessions, usage

print(f"{'bot':12} {'세션':>4} {'입력':>10} {'캐시 읽기':>12} {'캐시 쓰기':>10} {'출력':>9}")
for bot, fn in (('planner', claude), ('implementer', codex), ('reviewer', claude)):
    s, u = fn(bot)
    print(f"{bot:12} {s:4} {u['input']:10,} {u['cache_read']:12,} {u['cache_write']:10,} {u['output']:9,}")
