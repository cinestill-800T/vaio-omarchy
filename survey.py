"""Read-only report. Keep the output local, as it may include private file names."""
from collections import Counter
import filecmp
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
STATE = Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local/state") / "omarchy"


def compare_skeleton(base, home):
    counts = Counter()
    changes = []
    if not base.is_dir():
        raise FileNotFoundError(base)
    for file in sorted(base.rglob("*")):
        name = file.relative_to(base)
        target = home / name
        try:
            if file.is_symlink():
                status = "一致" if target.is_symlink() and file.readlink() == target.readlink() else "リンク差異"
            elif not file.is_file():
                continue
            elif target.is_symlink():
                status = "リンク差異"
            elif not target.is_file():
                status = "未配置"
            elif filecmp.cmp(file, target, shallow=False):
                status = "一致"
            elif name.parts[:3] == (".local", "share", "nvim") and name.parts[-2:] == (".git", "packed-refs"):
                status = "Git参照差異"
            else:
                status = "内容差異"
        except OSError:
            status = "未確認"
        counts[status] += 1
        if status != "一致":
            changes.append((status, str(name)))
    return counts, changes


def state_issues(state):
    expected = {
        "powerprofiles/ac": "power-saver",
        "powerprofiles/battery": "power-saver",
        "workspace-layouts/4.lua": 'o.workspace_mode({ workspace = "4", mode = "floating" })',
        "current/theme.name": "tokyo-night",
    }
    for name, value in expected.items():
        path = state / name
        if not path.is_file() or path.read_text().strip() != value:
            yield name
    settings = state / "monitors/settings"
    rows = settings.read_text().splitlines() if settings.is_file() else []
    if not any(row.split("\t")[2:3] in (["2"], ["2.0"]) for row in rows):
        yield "monitors/settings (倍率2の記録)"
    for area in ["bar", "dock"]:
        path = state / f"toggles/hypr/{area}-glassy.lua"
        if not path.is_file() or "blur = true" not in path.read_text():
            yield path.name
    background = state / "current/background"
    if not background.is_file() or background.resolve().name != "6-oma-cityscape.jpg":
        yield "current/background"
    for path in (state / "workspace-layouts").glob("*.lua"):
        if path.name != "4.lua":
            yield "追加レイアウト " + path.name


def enabled(user):
    cmd = ["systemctl"] + (["--user"] if user else [])
    result = subprocess.run(cmd + ["list-unit-files", "--state=enabled", "--no-legend", "--no-pager"],
                            capture_output=True, text=True, check=True)
    return {line.split()[0] for line in result.stdout.splitlines() if line.strip()}


def discover(home, skeleton, parts):
    folders = [".config/hypr", ".config/uwsm", ".config/environment.d", ".config/wireplumber",
               ".config/autostart", ".local/bin", ".config/systemd/user", ".config/omarchy"]
    for folder in folders:
        directory = home / folder
        if directory.is_symlink():
            yield folder
            continue
        for file in sorted(directory.rglob("*")):
            if not (file.is_symlink() or file.is_file()):
                continue
            name = file.relative_to(home)
            if any(p.startswith("themes-backup-") or p == "__pycache__" for p in name.parts):
                continue
            if ".bak" in file.name or file.name.endswith((".lock", ".sample", ".pyc")):
                continue
            if any(p.endswith(".wants") for p in name.parts):
                continue
            if (skeleton / name).exists():
                continue
            if folder == ".config/omarchy" and (parts / file.relative_to(directory)).exists():
                continue
            yield str(name)


def main():
    counts, changes = compare_skeleton(Path("/etc/skel"), HOME)
    print("初期ホーム", dict(counts))
    actual = {f"{key}\t{name}" for key, name in changes if key != "Git参照差異"}
    baseline = set((ROOT / "skeleton.tsv").read_text().splitlines())
    issues = ["初期ホーム差分の増減 " + line for line in sorted(actual ^ baseline)]
    issues.extend(state_issues(STATE))
    known = set((ROOT / "known-paths.txt").read_text().splitlines())
    for name in discover(HOME, Path("/etc/skel"), ROOT / "parts"):
        if name not in known:
            issues.append("未分類 " + name)
    mask = HOME / ".config/systemd/user/omarchy-sleep-lock.service"
    if not mask.is_symlink() or mask.resolve() != Path("/dev/null"):
        issues.append("標準スリープロックの状態が参照と異なる（維持する選択も可）")
    for user in [False, True]:
        label = "user" if user else "system"
        try:
            current = enabled(user)
        except (OSError, subprocess.CalledProcessError):
            issues.append(f"{label} systemd 未確認")
            continue
        known = set((ROOT / f"enabled-{label}.txt").read_text().splitlines())
        for name in sorted(current ^ known):
            issues.append(f"{label} {'追加' if name in current else '未有効'} {name}")
    for item in issues:
        print(item)
    print("要確認", len(issues))
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
