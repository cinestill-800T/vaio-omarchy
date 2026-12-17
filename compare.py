"""Compare packaged Omarchy templates without printing configuration values."""
from pathlib import Path
from subprocess import check_output

base = Path("/usr/share/omarchy/config")
local = Path.home() / ".config"
if not base.is_dir():
    raise SystemExit("Omarchy templates missing")
print("# 配布テンプレートの比較結果\n")
print(check_output(["pacman", "-Q", "omarchy"], text=True))
counts = dict.fromkeys(["一致", "変更", "未配置"], 0)
rows = []
for source in sorted(base.rglob("*")):
    if not source.is_file():
        continue
    name = source.relative_to(base)
    target = local / name
    status = "未配置"
    if target.is_file():
        status = "一致" if source.read_bytes() == target.read_bytes() else "変更"
    counts[status] += 1
    rows.append(f"| `{name}` | {status} |")
print(" ／ ".join(f"{key} {value}件" for key, value in counts.items()))
print("\n| 相対パス | 判定 |\n|---|---|")
print(*rows, sep="\n")
