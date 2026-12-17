"""Read-only comparison of installed files, packages and user service links."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
CONFIG = HOME / ".config"
UNITS = CONFIG / "systemd/user"
issues = []


def check(label, ok):
    if not ok:
        issues.append(label)


def compare(source, dest):
    if not dest.is_file():
        issues.append(f"未配置 {source.relative_to(ROOT)}")
        return
    expected = source.read_bytes()
    actual = dest.read_bytes()
    if source.name == "BarWidget.qml" and source.parent.name == "vaio.codex-limit":
        # The original used an absolute home path. The published version is portable.
        old = ('"' + str(HOME) + '/.config/omarchy/').encode()
        if old in actual:
            actual = actual.replace(old, b'Quickshell.env("HOME") + "/.config/omarchy/')
            actual = actual.replace(b'import QtQuick\n', b'import QtQuick\nimport Quickshell\n', 1)
    check(str(source.relative_to(ROOT)), expected == actual)
    if source.stat().st_mode & 0o111:
        check("実行権限 " + source.name, os.access(dest, os.X_OK))


def main():
    for name, hashes in json.loads((ROOT / "checks.json").read_text()).items():
        for base, digest in zip([Path("/usr/share/omarchy/config"), CONFIG], hashes):
            path = base / name
            check(f"{base.name} {name} ({'配布' if base != CONFIG else '利用者'})",
                  path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest)
    for file in sorted((ROOT / "parts").rglob("*")):
        if not file.is_file() or "__pycache__" in file.parts:
            continue
        compare(file, CONFIG / "omarchy" / file.relative_to(ROOT / "parts"))
        if file.suffix in (".timer", ".service"):
            compare(file, UNITS / file.name)
        if file.suffix == ".rules":
            compare(file, Path("/etc/udev/rules.d") / file.name)
    for name, target in {
        "macclip": HOME / ".local/bin/macclip",
        "receive": HOME / ".local/bin/vaio-clip-receive",
        "vaio-clip.service": UNITS / "vaio-clip.service",
        "90-windows-keys": CONFIG / "uwsm/env.d/90-windows-keys",
    }.items():
        compare(ROOT / "tools" / name, target)
    for unit in ["vaio-clip", "codex-availability", "vaio-brightness", "vaio-idle",
                 "vaio-idle-six", "macmini-clipboard", "superwhisper", "vaio-weekly-update.timer"]:
        name = unit if "." in unit else unit + ".service"
        group = "default" if unit in ("vaio-clip", "codex-availability") else "graphical-session"
        check("起動リンク " + name, (UNITS / (group + ".target.wants") / name).is_file())
    for name in ["vaio-power/idle", "idle-six/idle-six"]:
        check(name, os.access(CONFIG / "omarchy" / name, os.X_OK))
    check("Superwhisper panel", (CONFIG / "omarchy/plugins/superwhisper-panel").is_dir())
    check("Bash", (HOME / ".bashrc").is_file() and "90-windows-keys" in (HOME / ".bashrc").read_text())
    for path, value in {"codex-flags.conf": "--lang=ja-JP", "omarchy/language": "ja",
                        "omarchy/defaults/agent": "codex", "omarchy/defaults/dictation": "superwhisper",
                        "xdg-terminals.list": "com.mitchellh.ghostty.desktop"}.items():
        file = CONFIG / path
        check(path, file.is_file() and value in file.read_text().splitlines())
    for name, expected in {"omarchy/shell.toml": "base-size = 12", "fcitx5/profile": "DefaultIM=mozc",
                           "ghostty/config": "font-size = 9", "mimeapps.list": "x-scheme-handler/https=google-chrome.desktop"}.items():
        file = CONFIG / name
        check(name, file.is_file() and expected in file.read_text().splitlines())
    for name in ["windows-keys/codex", "plugins/vaio.cmus/workspace", "cmus-voice/console"]:
        check(name, os.access(CONFIG / "omarchy" / name, os.X_OK))
    current = set(subprocess.check_output(["pacman", "-Qqe"], text=True).splitlines())
    reference = set((ROOT / "explicit.txt").read_text().splitlines())
    for package in sorted(reference - current):
        issues.append("明示導入一覧にない " + package)
    print(f"参照との差異 {len(issues)} 件、新たな明示導入 {len(current - reference)} 件")
    for item in issues:
        print(item)
    return int(bool(issues or current - reference))


if __name__ == "__main__":
    sys.exit(main())
