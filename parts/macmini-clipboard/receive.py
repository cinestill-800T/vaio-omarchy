import base64
from pathlib import Path
import subprocess
import sys

def receive(stream):
    if stream.readline() != b'ready\n':
        raise RuntimeError('Pasteboard watcher unavailable')
    print('Mac mini connected', flush=True)
    for line in stream:
        if not line.startswith(b'text ') or not line.endswith(b'\n'):
            continue
        try:
            data = base64.b64decode(line[5:-1], validate=True)
            data.decode('utf-8')
            if data and b'\0' not in data:
                subprocess.run(['wl-copy', '--type', 'text/plain;charset=utf-8'],
                               input=data, check=True, timeout=8)
        except (ValueError, subprocess.SubprocessError):
            print('Clipboard update failed', file=sys.stderr)

if __name__ == '__main__':
    with Path(__file__).with_name('watch.js').open('rb') as script:
        with subprocess.Popen(['ssh', '-T', '-oBatchMode=yes', '-oConnectTimeout=6',
                               '-oServerAliveInterval=10', '-oServerAliveCountMax=2',
                               'macmini', 'exec /usr/bin/osascript -l JavaScript -'],
                              stdin=script, stdout=subprocess.PIPE) as ssh:
            receive(ssh.stdout)
