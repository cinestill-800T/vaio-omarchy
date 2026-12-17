import json
from pathlib import Path

base = Path.home()/'.codex/sessions'
latest = ''
result = {}
for day in sorted(base.glob('????/??/??'), reverse=True)[:8]:
    files = sorted(day.glob('*.jsonl'), key=lambda p:p.stat().st_mtime, reverse=True)
    for path in files[:12]:
        try:
            with path.open('rb') as f:
                f.seek(max(0, path.stat().st_size - 524288))
                rows = f.readlines()
        except OSError:
            continue
        for row in reversed(rows):
            if b'"rate_limits":{' not in row:
                continue
            try:
                event = json.loads(row)
                payload = event['payload']
                limits = payload['rate_limits']
                if payload['type'] != 'token_count' or limits['limit_id'] != 'codex':
                    continue
                window = limits['primary']
                if event['timestamp'] > latest and window['resets_at']:
                    result = dict(left=100-window['used_percent'], reset=window['resets_at'], minutes=window['window_minutes'])
                    latest = event['timestamp']
                break
            except (ValueError, KeyError, TypeError):
                continue
    if result:
        break
print(json.dumps(result))
