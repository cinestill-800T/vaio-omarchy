"""Build a review tree in a new directory. Never install or enable services."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BASE = Path("/usr/share/omarchy/config")
XML = "/usr/share/wayland-protocols/staging/ext-idle-notify/ext-idle-notify-v1.xml"


def render():
    output = {}
    for name, (before, after) in json.loads((ROOT / "checks.json").read_text()).items():
        original = (BASE / name).read_bytes()
        if hashlib.sha256(original).hexdigest() != before:
            raise SystemExit(f"配布版の差異を確認してください: {name}")
        edit = (ROOT / "changes" / name).read_bytes()
        data = original + edit
        if name == "omarchy/shell.json":
            merged = json.loads(original) | json.loads(edit)
            data = (json.dumps(merged, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
        if hashlib.sha256(data).hexdigest() != after:
            raise SystemExit(f"再生成結果が不一致: {name}")
        output[name] = data
    return output


def build(folder):
    with tempfile.TemporaryDirectory() as tmp:
        for mode, file in [("client-header", "idle.h"), ("private-code", "protocol.c")]:
            subprocess.run(["wayland-scanner", mode, XML, file], cwd=tmp, check=True)
        for group, binary in [("vaio-power", "idle"), ("idle-six", "idle-six")]:
            subprocess.run(["gcc", "-O2", "-I.", str(folder / group / "idle.c"),
                            "protocol.c", "-lwayland-client", "-o", str(folder / group / binary)],
                           cwd=tmp, check=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python3 prepare.py NEW_DIRECTORY")
    files = render()
    target = Path(sys.argv[1]).absolute()
    target.mkdir(mode=0o700)
    shutil.copytree(ROOT / "parts", target / "omarchy", symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    for name, data in files.items():
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    build(target / "omarchy")
    print(f"生成完了: {target}")
