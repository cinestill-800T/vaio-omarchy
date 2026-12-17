import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import tempfile
import time
import wave

ROOT = Path(__file__).resolve().parent
RUNTIME = Path(os.environ['XDG_RUNTIME_DIR'])
TMUX = ['tmux', '-L', 'vaio-cmus', '-f', '/dev/null']
CLASS = 'org.vaio.musicprompt'


def output(*args):
    return sp.check_output(args, text=True).strip()


def popup():
    if sp.call([*TMUX, 'has-session', '-t', '=music'], stderr=sp.DEVNULL):
        sp.check_call([*TMUX, 'new-session', '-d', '-x', '100', '-y', '16',
                       '-s', 'music', str(ROOT / 'console')])
    sp.check_call([*TMUX, 'set-option', '-t', 'music', 'status', 'off'])
    clients = json.loads(output('hyprctl', 'clients', '-j'))
    existing = next((w for w in clients if w['class'] == CLASS), None)
    if existing:
        sp.check_call(['hyprctl', 'dispatch', 'hl.dsp.focus({window="address:' + existing['address'] + '"})'])
    else:
        sp.Popen(['ghostty', '--class=' + CLASS, '--title=cmus · Codex',
                  '--font-size=10', '-e', *TMUX, 'attach-session', '-t', 'music'],
                 start_new_session=True, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    return output(*TMUX, 'display-message', '-pt', 'music', '#{pane_id}')


def recognize(path):
    sid = json.loads(output('superwhisper', 'transcribe', str(path)))['session_id']
    for _ in range(240):
        data = json.loads(output('superwhisper', 'status'))
        last = data.get('last') or {}
        if last.get('session_id') == sid:
            return ' '.join((last.get('text') or '').split())
        time.sleep(.2)
    raise RuntimeError('音声認識がタイムアウトしました')


def paste(pane, text):
    for _ in range(50):
        if '›' in output(*TMUX, 'capture-pane', '-pt', pane):
            break
        time.sleep(.1)
    else:
        raise RuntimeError('Codexの入力欄を確認できません')
    clean = ''.join(c for c in text if c.isprintable() or c == '　')
    if not clean:
        raise RuntimeError('音声を認識できませんでした')
    sp.run([*TMUX, 'load-buffer', '-b', 'speech', '-'], input=clean.encode(), check=True)
    sp.check_call([*TMUX, 'paste-buffer', '-p', '-d', '-b', 'speech', '-t', pane])


def record(stop):
    with tempfile.TemporaryDirectory(dir=RUNTIME) as directory:
        path = Path(directory) / 'voice.wav'
        proc = sp.Popen(['pw-record', '--rate=16000', '--channels=1', '--format=s16', str(path)])
        try:
            start = time.monotonic()
            pane = popup()
            sp.call(['notify-send', '-t', '1300', 'cmus · 録音中', '右Altを離すと文字に変換します'])
            while not stop.exists():
                if proc.poll() is not None or time.monotonic() - start > 120:
                    raise RuntimeError('録音を終了しました。マイクと右Altを確認してください')
                time.sleep(.03)
        finally:
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=3)
        # pw-record can exit 1 on SIGINT even after finalizing a valid WAV.
        try:
            with wave.open(str(path), 'rb') as audio:
                if len(audio.readframes(3200)) < 6400:
                    raise RuntimeError('右Altを押したまま少し長めに話してください')
        except (OSError, wave.Error, EOFError) as error:
            raise RuntimeError('マイクから録音できませんでした') from error
        paste(pane, recognize(path))


if __name__ == '__main__':
    stop = RUNTIME / 'cmus-voice-stop'
    if sys.argv[1] == 'stop':
        stop.touch()
    elif sys.argv[1] == 'popup':
        popup()
    else:
        with (RUNTIME / 'cmus-voice-lock').open('w') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                record(stop)
            except Exception as error:
                sp.call(['notify-send', 'cmus 音声入力', str(error)])
