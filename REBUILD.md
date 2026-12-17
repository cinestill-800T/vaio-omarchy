# 新しい Omarchy から VAIO 環境を再構築する

[追加設定と監査結果](AUDIT.md) を先に確認し、作業後は python3 audit.py で照合する。
目標はデスクトップ操作と連携機能の再現。OS のインストールと初回ログインを済ませ、一般ユーザーでリポジトリのルートから作業する。Mac 側は既存の環境を使う想定。個人用プロジェクト、指紋登録、アカウントの中身は復元しない。

## 1. 基準を合わせる

1. `pacman -Q omarchy hyprland` と [参照環境の主要パッケージ](versions.txt) を比較。これは依存関係の手掛かりであり、全パッケージ一覧ではない。新しい OS を部分的にダウングレードしない。
2. `pacman -Qq` と照合して不足分を導入する。公式リポジトリなら `sudo pacman -S --needed パッケージ名` を使う。配布元が異なるアプリは Omarchy のインストーラや提供元を確認。ビルドには Python 3、GCC、wayland、wayland-protocols が必要。Kitty と Obsidian は設定だけが存在し、導入必須ではない。
3. セッション言語を Omarchy の言語設定で日本語にし、`locale -a` で日本語 UTF-8 を確認。参照環境はシステムが en_US.UTF-8、UWSM セッションが ja_JP.UTF-8、Omarchy の言語は ja。日本語配列ならコンソールは jp106、XKB は jp・モデル jp106。Fcitx5 に keyboard-jp、mozc の順で登録し既定を mozc にする。
4. テーマは Tokyo Night、背景は同テーマの `6-oma-cityscape.jpg`。既定ブラウザは Google Chrome。Steam はクライアントの表示言語を日本語にする。Activity Monitor の起動項目がなければ、同名の desktop ファイルに `Exec=omarchy-launch-tui btop`、`Icon=btop`、`Terminal=false` を設定する。

## 2. 実環境を変更せず候補を作る

```bash
work=$(mktemp -d)
python3 prepare.py "$work/config"
```

成功時にだけ先へ進む。作業先は毎回新しいディレクトリにする。配布元と生成後の SHA-256 を [checks.json](checks.json) と照合し、独自のアイドル監視プログラム2本をビルドする。自動インストールやサービス起動は行わない。

- [changes](changes) の Lua と flags、Kitty は配布ファイル末尾への追記。既存の設定がある場合は同じ処理を二重に登録しない。
- shell.json は最上位の bar、dock、idle を置き換える。別バージョンでは新しい項目を残し、[README](README.md) の表示順と機能を移植する。
- ハッシュ不一致時は停止が正常。配布元と現行ファイルを比較し、変更した機能だけ手で統合する。Lua API や標準パスも照合する。チェック値の書き換えだけで通さない。C のビルドは prepare.py の build 関数に手順がある。
- [parts](parts) はユーザーが追加した部品。ソースやサービス内の外部コマンド、参照パスを確認してから選ぶ。

## 3. デスクトップと入力を組み立てる

変更前に、対象ファイルだけ退避して新規作成分と以前のサービス状態を記録する。配布元の /usr/share/omarchy は編集しない。以下は個別に適用し、ディレクトリ全体を上書きしない。

| 候補 | 配置・条件 |
|---|---|
| `$work/config/omarchy/{windows-keys,codex-voice,cmus-voice,plugins}` | 同じ相対配置で `~/.config/omarchy/` へ。実行権限と codex-voice 内の相対リンクを保持。接続設定前は vaio.cmus をバーから外す |
| `tools/90-windows-keys` | `~/.config/uwsm/env.d/90-windows-keys` へ。ログインし直してメニューで Super が Windows キー表記になることを確認 |
| `$work/config/hypr/*.lua` | 対応する `~/.config/hypr/` に統合。bindings.lua 末尾の dofile は cmus-voice/bindings.lua の配置後に有効化。音声操作を省くならその行も省く |
| 残りの設定4件 | Chromium、Obsidian、Kitty、Omarchy の各候補を同じ相対パスで `~/.config/` に統合。shell.json のロック時間は次節で選択 |
| 既定のエージェントと音声入力 | Omarchy の設定で Codex と Superwhisper を選択。defaults/agent、defaults/dictation の値は codex、superwhisper。本人がログインし、既定マイク、日本語、クラウド処理を設定（音声の外部送信は本人の選択に従う） |
| Superwhisper パネル | `~/.config/omarchy/plugins/superwhisper-panel` が `/opt/superwhisper/assets/omarchy-plugin/superwhisper-panel` を指すことを確認。実体がない場合はトレイ項目を保留 |

Codex の音声「クリアして」は libvterm.so.0 と Superwhisper の録音メタデータを使う。空の入力欄への直近の音声貼り付けだけを /clear に変換する設計。実際の会話を消さないよう確認には新規セッションを使う。使用枠ウィジェットはローカルの token_count イベントを参照する。初回はイベント発生まで待機表示でも正常。

### 画面と保存された状態

[初期ホームと実行時の設定](STATE.md) の第1〜2節を適用。特に画面倍率、4番のフローティング、両電源のプロファイルは prepare.py の生成範囲外。Mac 側も再設定する場合は [共有画面の設定](MAC.md) も確認する。

## 4. 電源・常駐処理を選択する

候補内の該当する部品を同じ配置で `~/.config/omarchy/` に置く。ユニットは `~/.config/systemd/user/` に同名でリンクする。例は輝度制御だけを登録する場合。

```bash
mkdir -p ~/.config/systemd/user
ln -s ~/.config/omarchy/vaio-power/vaio-brightness.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now vaio-brightness.service
```

| 部品 / ユニット | 判定と動作 |
|---|---|
| vaio-power / vaio-brightness.service | UPower と intel_backlight が前提。AC を抜くと55%、戻すと以前の輝度 |
| vaio-power / vaio-idle.service | Wayland のアイドル通知を監視。3分で消灯、15分でバッテリー時のみサスペンド。ACAD がない機種は判定を移植してから使う |
| vaio-power / 90-vaio-turbo.rules | ACAD と intel_pstate/no_turbo がある場合のみ、管理者が /etc/udev/rules.d/ に配置しルールを再読込。AC 接続時0、バッテリー時1を確認 |
| idle-six / vaio-idle-six.service | サスペンドを含む経過時間でロック。下記の選択に従う |
| weekly-update / vaio-weekly-update.timer | service と timer の両方をリンクし timer だけ有効化。日曜10時、取り逃し時は次回起動後に実行され得る。foot で認証を求められる場合あり |
| vaio-power / codex-availability.service | 遠隔操作を本人が設定済みの場合だけ使用。1分ごとに有効設定と稼働状態を確認。認証やリモート権限の付与は別途必要 |

**ロック方針は明示的に選ぶ。** 参照構成は idle.lock が21600秒、補助サービスを有効化、omarchy-sleep-lock.service はユーザー単位でマスクし、ふたを閉じる操作もモニター処理だけに変更。消灯やスリープではロックされない可能性がある。本人がこの挙動を選ばない場合は標準の300秒を維持し、補助サービスと Lid Switch の再割り当てを省き、標準ロックを維持する。どちらも手動ロックと解除を実機で試す。

## 5. Mac と連携する

[SSH 設定例・クリップボード3経路・cmus 専用画面の設計と検証](MAC.md)

SSH は本人の鍵で新規設定し、ローカルの別名を macmini にする。ホスト鍵を確認してから `ssh -o BatchMode=yes -o ConnectTimeout=6 macmini true` が成功すること。接続できなければ連携だけ保留する。

- 音楽は Mac 上の Homebrew 版 cmus を screen セッション cmus の窓0で起動する。既存セッションがない場合の例は `screen -S cmus /opt/homebrew/bin/cmus`。同じユーザーの `/opt/homebrew/bin/cmus-remote -Q` が応答したら vaio.cmus を有効化。再生時は専用ワークスペース、停止時は閲覧用の接続だけ閉じる。
- 音声用に `~/Work/cmus-voice/` を作り、AGENTS.md に「日本語で Mac mini の cmus を操作。SSH で上記 cmus-remote を使い操作後は -Q で確認。曖昧な選曲は確認し、既存リストを無断で上書きしない」と実行パスを含めて記す。右 Alt で pw-record → Superwhisper → tmux の music セッションに貼り付け。送信前に認識結果を確認する。
- 手動取得は tools/macclip を ~/.local/bin/macclip に配置。Mac から手動で送る場合は Mac 側で所有者限定の ~/.vaio-clip を作り、中に mkfifo で data2 と ack を作成。tools/vclip を Mac の PATH に置く。VAIO 側は tools/receive を ~/.local/bin/vaio-clip-receive として実行可能にし、tools/vaio-clip.service をユーザーユニットに登録する。
- 自動同期は macmini-clipboard 一式と macmini-clipboard.service を使う。Mac の新しいテキストを VAIO のクリップボードへ反映する一方向同期。秘密の文字列も転送対象になるため、本人が選んだ場合のみ有効化しテスト用の文字列で確認する。

## 6. 完了判定と切り戻し

ログイン後に `python3 survey.py` も実行し、[照合の範囲](STATE.md) に従って未分類項目を点検する。

再ログイン後、項目ごとに成功・未確認・意図的な差異を記録する。

1. `hyprctl configerrors` が空。F1〜F6、Alt 移動、Alt + G、3本指、変換・無変換、ChatGPT の5番と Steam の6番への配置を確認する。アプリは手動で起動して試す。
2. バーとドックの並びを照合。通常の音声入力と音楽画面の入力が混ざらず、ネットワーク切断時にも通常のデスクトップ操作ができる。
3. `systemctl --user --failed` と `systemctl --user list-timers --all` を確認。電源を切り替えて輝度と Turbo を確認。作業を保存し、消灯、復帰、選んだロック方針を試す。
4. `python3 compare.py` で一覧を比較。同一版で完全再現を選んだ場合は以下で8件の内容も判定する。追加部品やサービスの動作は別途確認する。

```bash
python3 - <<'PY'
from pathlib import Path
import hashlib, json
for name, (_, expected) in json.loads(Path("checks.json").read_text()).items():
    path = Path.home() / ".config" / name
    ok = path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected
    print("一致" if ok else "要確認", name)
PY
```

不具合時は今回有効化したユニットだけを `systemctl --user disable --now ユニット名` で止め、追加リンクを外して daemon-reload。変更したマスク状態を元に戻し、退避したファイルを復帰する。表示不能なら別の仮想端末から Hyprland の設定を先に戻す。新設した udev ルールも外し、再起動後に動作を確認する。
