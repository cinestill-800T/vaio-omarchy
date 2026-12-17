import os, pty, select, tempfile, termios, time, json
from pathlib import Path
import voice_clear as v

def check():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        pid, fd = pty.fork()
        if not pid:
            termios.tcsetwinsize(0, (30,100))
            os.environ['TERM'] = 'xterm-256color'
            os._exit(v.main(['/usr/lib/openai-codex/bin/codex','--approve-for-me'], root))
        screen = v.Screen(30,100)
        def pump(seconds):
            end = time.monotonic()+seconds
            seen = set()
            while time.monotonic()<end:
                if select.select([fd],[],[],.05)[0]:
                    data = os.read(fd,65536)
                    if b'\033[6n' in data:
                        os.write(fd,b'\033[1;1R')
                    if b'\033[5n' in data:
                        os.write(fd,b'\033[0n')
                    screen.feed(data)
                    seen.add(screen.prompt())
            print('prompts',seen,flush=True)
            return seen
        try:
            pump(2)
            print([(i,screen.line(i)) for i in range(24,30)],flush=True)
            assert screen.prompt()[0]==2
            word = 'クリアして。'
            paste = b'\033[200~'+word.encode()+b'\033[201~'
            os.write(fd,paste)
            pump(.95)
            assert screen.prompt()[1]==word
            os.write(fd,b'\x15')
            pump(.3)
            path=root/str(int(time.time()))
            path.mkdir()
            (path/'meta.json').write_text(json.dumps(dict(linux=dict(delivery='paste_sent'),result=word,rawResult=word)))
            os.write(fd,paste)
            seen=pump(1.5)
            print([(i,screen.line(i)) for i in range(23,30)],flush=True)
            assert (8,'/clear') in seen and screen.prompt()[0]==2
        finally:
            os.close(fd)
            os.waitpid(pid,0)

if __name__=='__main__':
    check()
