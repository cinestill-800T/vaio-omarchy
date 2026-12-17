# VAIO の Omarchy 設定差分

2026年12月17日現在、Omarchy 4.6.1-1 の配布設定51件のうち **8件を変更**。残る43件は一致。主な変更はウィンドウ操作、日本語と音声入力、Mac mini 連携、電源管理。

この資料では、VAIO で日本語入力と音声操作を使い、Mac と行き来しながら作業するための設定を紹介する。配布ファイルの変更と、後から追加したサービスを分けて記録した。個別の認証・接続・ロック設定は公開範囲から除いた。

## 配布設定からの変更

パスは `~/.config/` からの相対表記。[全51件の判定を見る](inventory.md)

| ファイル | この端末での変更 |
|---|---|
| `hypr/autostart.lua` | ChatGPT をワークスペース5、Steam を6に配置。別の場所に移しても元に戻す。cmus 表示は専用の名前付きスペースで全画面にする |
| `hypr/bindings.lua` | 日本語入力、AI 端末、タイル配置、音声入力を追加。内側の余白1、外側0、枠幅2。ふたを閉じたときはモニター処理を呼び出す |
| `hypr/input.lua` | ナチュラルスクロールを有効化。3本指で左へ払うと次のスペース、右へ払うと前のスペース |
| `hypr/looknfeel.lua` | アクティブ枠を青緑・青・紫・ピンクの回転グラデーションに変更。AI 端末は非アクティブ時も不透明 |
| `omarchy/shell.json` | バー、ドック、アイドル設定を変更。詳細は下記 |
| `kitty/kitty.conf` | フォントサイズを 9.0 に指定 |
| `chromium-flags.conf` | アクセシビリティ機能を強制的に有効化する `--force-renderer-accessibility` を追加 |
| `obsidian/user-flags.conf` | Chromium と同じフラグを追加 |

### よく使う操作

| キー | 動作 |
|---|---|
| 変換 / 無変換 | Fcitx5 の日本語入力をオン / オフ |
| F1〜F6 / Alt + F1〜F6 | スペースを切り替える / ウィンドウを移して追従する |
| Alt + F / Alt + G | 全画面 / ウィンドウ数に応じてタイル配置を巡回 |
| Alt + キーコード 19 / 20 / 21 | 均等化 / 100単位縮小 / 100単位拡大 |
| Super + D または Super + Shift + Ctrl + A | アカウント選択を維持して AI 端末を開く |
| 右 Alt 長押し | 通常は音声入力。cmus と音楽プロンプトでは音楽操作用の音声入力に切り替える |

### バーとドック

- 上部バーの背景を `none` から `glassy` に変更。左に cmus、中央に Codex の使用枠、トレイに Superwhisper を追加。バッテリー残量を数値で表示。
- 時計は中央から天気・更新表示の並びへ移動し、曜日付きから24時間表記の時分だけに変更。Elsewhen を外した。
- 下部ドックは Folio、cliamp、Activity Monitor、Ghostty、AI エージェント、Steam の順。標準のブラウザー、端末、電卓、Omawrite、Game Vibes の固定を解除。

## 配布テンプレート以外の追加設定

以下は端末上のファイルや自動起動リンクから確認した構成。サービスの稼働や接続先での動作は未検証。

### 電源管理

| 条件 | 設定上の動作 | 確認先 |
|---|---|---|
| 無操作150秒 | 標準どおりスクリーンセーバーを開始 | `omarchy/shell.json` |
| 無操作3分 | 消灯。入力が戻ると再点灯 | `vaio-idle.service` |
| 無操作15分 | AC 接続中は維持、バッテリー時はサスペンド | `vaio-idle.service` |
| AC を外す / 戻す | 輝度を55%に変更 / 保存した値へ復帰 | `vaio-brightness.service` |
| バッテリー / AC | Intel Turbo を禁止 / 許可 | `/etc/udev/rules.d/90-vaio-turbo.rules` |

消灯とサスペンドはアイドル管理が有効で、スリープ抑止がない場合に動作する。電源判定は本機の ACAD、Turbo 制御は intel_pstate に依存する。

### アプリと端末間連携

- セッション言語は `ja_JP.UTF-8`。スクリプト検索パスの先頭に `omarchy/windows-keys/` を追加。設定元は `uwsm/env.d/`。
- 既定の AI は Codex、音声入力は Superwhisper。`omarchy/codex-voice/` と `omarchy/cmus-voice/` が起動や音声操作を補助する。
- Mac mini でコピーしたテキストを Wayland 側で受け取れるようにした。クリップボードの共有範囲には注意が必要。
- Mac mini の cmus とバーを連携。独自ウィジェットは `omarchy/plugins/` に配置。
- `vaio-weekly-update.timer` は毎週日曜10時に端末で `omarchy update -y` を実行。未実行分はタイマー再開時に補う。認証が必要な場合がある。

## 自分の環境で比較する

Omarchy と Python 3 が入った端末で、このリポジトリのルートから実行する。

```sh
python3 compare.py
```

出力は配布ファイルの相対パスと判定、件数、パッケージの版だけ。設定値は表示しない。「未配置」は対応するファイルがユーザー側に見つからないことを指す。アプリが標準値を使う場合もある。

### 記録を更新する

このディレクトリで次のコマンドを実行すると、前回から判定が変わったファイルを確認できる。

```sh
python3 compare.py | diff -u inventory.md -
```

配布元は実行時点の `/usr/share/omarchy/config/`。同じ相対パスのユーザー設定とバイト単位で比較する。変更済みファイルの再編集は判定が「変更」のままなので、内容は手元で個別に確認する。

```sh
diff -u /usr/share/omarchy/config/hypr/input.lua ~/.config/hypr/input.lua
```

確認後は `python3 compare.py > inventory.md` で一覧を更新し、本文も見直す。追加サービスは比較対象外。インストール直後の全ディスクとの差分や復元用バックアップは含まない。設定原本、接続情報、音声記録、辞書、クリップボード内容も保存しない。
