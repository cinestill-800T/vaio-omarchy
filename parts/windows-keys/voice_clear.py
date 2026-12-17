"""Local interactive Codex filter. Never inject keys into another window."""
import ctypes as C
import json
import os
from pathlib import Path
import pty
import select
import signal
import sys
import termios
import time
import tty

RECORDINGS = Path.home() / '.local/share/superwhisper/recordings'
WORDS = {'クリアして' + suffix for suffix in ('', '。', '！', '!', '.')}
PASTES = {seq for word in WORDS for seq in
          (word.encode(), b'\033[200~' + word.encode() + b'\033[201~')}


def spoken(root, now, used):
    for stamp in range(int(now), int(now) - 4, -1):
        path = root / str(stamp) / 'meta.json'
        if stamp == used:
            continue
        try:
            if not 0 <= now - path.stat().st_mtime <= 1.25:
                continue
            data = json.loads(path.read_bytes())
            if (data['linux']['delivery'] in ('paste_sent', 'pasted')
                    and data['rawResult'].strip() in WORDS
                    and data['result'].strip() in WORDS):
                return stamp
            return None
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    return None


class Rect(C.Structure):
    _fields_ = [(key, C.c_int) for key in ('top', 'bottom', 'left', 'right')]


class Screen:
    def __init__(self, rows, cols):
        lib = self.lib = C.CDLL('libvterm.so.0')
        ptr, num = C.c_void_p, C.c_int
        for name, result, args in [
            ('new', ptr, [num, num]), ('set_utf8', None, [ptr, num]),
            ('obtain_screen', ptr, [ptr]), ('obtain_state', ptr, [ptr]),
            ('screen_enable_altscreen', None, [ptr, num]),
            ('screen_reset', None, [ptr, num]), ('set_size', None, [ptr, num, num]),
            ('input_write', C.c_size_t, [ptr, C.c_char_p, C.c_size_t]),
            ('state_get_cursorpos', None, [ptr, ptr]),
            ('screen_get_text', C.c_size_t, [ptr, ptr, C.c_size_t, Rect])
        ]:
            fn = getattr(lib, 'vterm_' + name)
            fn.restype, fn.argtypes = result, args
        self.vt = lib.vterm_new(rows, cols)
        lib.vterm_set_utf8(self.vt, 1)
        self.screen = lib.vterm_obtain_screen(self.vt)
        self.state = lib.vterm_obtain_state(self.vt)
        lib.vterm_screen_enable_altscreen(self.screen, 1)
        lib.vterm_screen_reset(self.screen, 1)
        self.resize(rows, cols)

    def resize(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.lib.vterm_set_size(self.vt, rows, cols)

    def feed(self, data):
        self.lib.vterm_input_write(self.vt, data, len(data))

    def line(self, row):
        buf = C.create_string_buffer(self.cols * 32)
        n = self.lib.vterm_screen_get_text(self.screen, buf, len(buf),
                                            Rect(row, row+1, 0, self.cols))
        return buf.raw[:n].decode(errors='replace').rstrip()

    def prompt(self):
        pos = (C.c_int * 2)()
        self.lib.vterm_state_get_cursorpos(self.state, pos)
        row, col = pos
        if not 1 <= row < self.rows - 1:
            return None
        line = self.line(row)
        if not line.startswith('› ') or self.line(row-1) or self.line(row+1):
            return None
        return col, line[2:]


def write_all(fd, data):
    while data:
        data = data[os.write(fd, data):]


def relay(fd, screen, root):
    used = None
    deadline = 0
    pending = None
    while True:
        ready = select.select([0, fd], [], [], .04 if pending else None)[0]
        if fd in ready:
            try:
                chunk = os.read(fd, 65536)
            except OSError:
                return
            if not chunk:
                return
            write_all(1, chunk)
            screen.feed(chunk)
        if 0 in ready:
            chunk = os.read(0, 65536)
            if not chunk:
                return
            pending = None
            if chunk in PASTES and (screen.prompt() or (-1,))[0] == 2:
                pending = 'voice'
                deadline = time.monotonic() + .85
            write_all(fd, chunk)
        if not pending:
            continue
        if time.monotonic() > deadline:
            pending = None
            continue
        col, value = screen.prompt() or (-1, '')
        if pending == 'voice' and value in WORDS:
            stamp = spoken(root, time.time(), used)
            if stamp is not None:
                used = stamp
                write_all(fd, b'\x15')
                pending = 'empty'
        elif pending == 'empty' and col == 2:
            write_all(fd, b'/clear')
            pending = 'command'
            earliest = time.monotonic() + .16
        elif pending == 'command' and (col, value) == (8, '/clear') and time.monotonic() >= earliest:
            write_all(fd, b'\r')
            pending = None


def main(argv, root=RECORDINGS):
    size = termios.tcgetwinsize(0)
    try:
        if not all(size):
            raise OSError()
        screen = Screen(*size)
    except (OSError, AttributeError):
        os.execv(argv[0], argv)
    pid, fd = pty.fork()
    if not pid:
        termios.tcsetwinsize(0, size)
        os.execv(argv[0], argv)

    def resize(*_):
        size = termios.tcgetwinsize(0)
        if all(size):
            termios.tcsetwinsize(fd, size)
            screen.resize(*size)

    signal.signal(signal.SIGWINCH, resize)
    mode = termios.tcgetattr(0)
    try:
        tty.setraw(0)
        relay(fd, screen, root)
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, mode)
        os.close(fd)
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
