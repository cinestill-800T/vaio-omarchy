# 実機から見直した再構築チェックリスト

[初期ホーム8,474件と実行時設定の追加監査](STATE.md) も参照する。
2026年12月17日、Omarchy 4.6.1-1。新規 OS に戻す前に第1節の非公開情報を確保し、[再構築手順](REBUILD.md) と [Mac 連携](MAC.md) を実施する。以下は配布テンプレート比較だけでは判断できない項目と、残存ファイルの扱い。

## 1. 消去する前に

| 項目 | 旧機で確認すること | 新しい環境での合格条件 |
|---|---|---|
| Mac のログイン | ホスト名、SSH の接続ポート、ユーザー、HostKeyAlias、ホスト鍵指紋を非公開で控える。鍵を作り直す場合は Mac へ別経路でログインできることを確認 | 対話なしで SSH が成功。Mac の音源と screen が利用できる |
| 個人辞書 | 必要なら `superwhisper vocab export ~/vocabulary.csv` を実行し、本人管理の非公開媒体に移す。古い CSV を順に重ねて入れない | `superwhisper vocab import ~/vocabulary.csv` 後に語数、読み、置換と代表語の認識を確認 |
| 認証とデータ | アプリの再ログイン方法、二要素認証、個人用スキル、音源・評価 DB、ゲームのセーブ、開発中のプロジェクトの所在を確認 | 再認証後、必要なアカウントや外部媒体を本人が選択できる |

このリポジトリから辞書の中身、SSH の秘密鍵、音源、個人の開発物は生成できない。外部媒体がなく、旧機にしかないデータは初期化で失われる。

## 2. 入力・音声・端末

- セッションの言語と別に、`~/.config/codex-flags.conf` に `--lang=ja-JP` を1行入れる。Fcitx5 は変換で有効、無変換で無効、全角半角で切替。Wayland のシステム配列上書きはオフ。Classic UI の明暗テーマは omarchy。
- 既定端末は `~/.config/xdg-terminals.list` の先頭の有効行を `com.mitchellh.ghostty.desktop` にする。Ghostty と Foot は JetBrainsMono Nerd Font の9、Alacritty も9。Omarchy の `shell.toml` は [font] セクションに `base-size = 12`。端末の文字サイズとシェルの文字サイズを分ける。
- メニューの Windows キー表記と Codex のラッパーを対話 Bash にも適用するため、次の1行を ~/.bashrc に一度だけ追加する。UWSM の設定と両方必要。

```bash
[[ ! -r ~/.config/uwsm/env.d/90-windows-keys ]] || source ~/.config/uwsm/env.d/90-windows-keys
```

### Superwhisper

本人がクラウドでの音声処理を選んだ場合の参照値。ローカル処理を選ぶ場合はモデルと精度を別途評価する。設定は CLI から行い、他の端末の認証ファイルや生成済み Lua をコピーしない。

```bash
superwhisper models select cloud
superwhisper general set language '"ja"'
superwhisper general set tone '"formal"'
superwhisper general set launchAtLogin true
superwhisper general set autoPasteEnabled true
superwhisper audio set enableSoundEffects true
superwhisper audio set showRecordingIndicator true
superwhisper audio set recordingIndicatorStyle '"edgeGlow"'
superwhisper shortcuts set toggle "Ctrl+Alt+Space"
superwhisper shortcuts set cancel "Escape"
superwhisper shortcuts set hold none
```

既定マイクを使用、無音除去オン、語彙の自動収集オフ。観測した音声モデルは sv-1、言語モデルは sl-1。モデルの提供状況が変わったらアプリで選び直す。右 Alt 長押しは Hyprland 側で処理する。アプリ独自の長押しは重ねない。通常入力、音楽画面、空の Codex 入力欄の「クリアして」を別々に試す。

- `superwhisper general show`、`audio show`、`models show`、`shortcuts show` で反映を確認。表示内容を公開ログに残さない。
- アプリが管理する environment.d/90-superwhisper-accessibility.conf は NO_AT_BRIDGE=0、QT_ACCESSIBILITY=1、QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1。マイクの復帰遅延対策は WirePlumber の superwhisper-keep-inputs-ready.conf。いずれもインストール後に存在とリンク先を確認。
- Bluetooth A2DP の自動接続と KEF LSX II LT の USB 出力のサスペンド抑止は、この版の配布テンプレートと一致。追加ルールの二重登録は不要。バーの MV7+ 項目も標準に含まれる。

## 3. デスクトップ、AI、音楽

- HTTPS の通常の関連付けは google-chrome.desktop。Hyprland 内は omarchy-browser.desktop を経由する。URL スキーム codex は chatgpt.desktop、superwhisper は superwhisper-url.desktop。
- ドックの Antigravity は antigravity-cli と omarchy-agent-agy.desktop を使用。起動コマンドは `omarchy-agent --agent agy --app-id=org.omarchy.agy`。Agent は `omarchy-agent --pick`。ChatGPT は起動したときに5番へ移動する。旧 chatgpt-six.service は static、inactive で、常駐起動を復旧しない。
- Codex のユーザー設定は更新確認オフ、TUI サイドバー幅49%、日本語応答。パッケージのラッパーを避ける条件は [起動スクリプト](parts/windows-keys/codex) を参照。Omarchy のアカウント選択を有効にした環境では、起動元が `omarchy-agent-account-exec codex` を経由することを確認する。旧端末の承認、信頼ハッシュ、書き込み権限を自動継承しない。
- 音楽操作を専用画面以外でも受けるには共通の AGENTS.md に「機器指定のない音楽操作と Seams、シームス、しーむすは Mac mini の cmus。共通 cmus スキルを参照し、操作後に状態を確認」と記す。[音楽操作の仕様](MUSIC.md) を共通スキルへ組み込む。新規セッションで「今の曲は？」が VAIO 内のプレイヤーを起動せずに応答することを確認する。

## 4. システムと残存物

[明示導入204件](explicit.txt) は pacman -Qqe の記録。依存を含め937件を確認した。ハードウェア依存のカーネル、ファームウェア、ブートパッケージを含むため一括インストールしない。バージョン差は [主要パッケージ](versions.txt) を参照する。

- 参照機は Intel の Vulkan と32ビット版を使用。Steam の language は japanese。thermald と Bluetooth は有効。電源接続時の logind は HandleLidSwitchExternalPower=ignore。ふたの処理は Hyprland 側も確認する。Mac の .local 名解決には mDNS を確認する。
- 端末内の CUPS に登録済み宛先は0件。Mac 側の印刷先を VAIO のローカルプリンターとして自動追加しない。
- cliamp はドックに識別子が残るが未導入。1Password の自動起動ファイルも実体がなく、Bitwarden は導入済み。Obsidian、fprintd、Herdr は削除履歴あり。古い起動項目や SessionStart フックは提供元の実体を確認し、残存物だけを根拠に再有効化しない。
- 指紋診断用のローカルライブラリ、ログ、旧テーマ、バックアップファイルは移植しない。独立した自作ツールは別途ソースが必要。Gemkin は元プロジェクトで GCC と libm でビルドし、検証後に ~/.local/bin/gemkin へ配置。ニュース表示は news-console/news.py --once で単発確認。OS 設定の復元に混ぜない。

## 5. どこまで検証したか

```bash
python3 compare.py | diff -u inventory.md -
python3 audit.py
```

前者は配布51件の変更区分、後者は変更8件の配布前後のハッシュ、追加部品、ユニット実体、起動リンク、主要な設定値、明示導入一覧を確認。Codex 使用枠のホームパスは公開用の可変パスと元の絶対パスを同等に扱う。参照と異なると後者は終了値1。意図して省いた機能も差異になる。表示された項目を確認してから判断する。

監査時はユーザーサービスの失敗0、Hyprland の設定エラーなし。週次タイマーは待機、更新本体は非稼働。両クリップボード受信、cmus 共有画面、輝度、アイドル監視2本、Codex 監視、Superwhisper は稼働。Mac の FIFO 2本、vclip の一致、screen 1セッション、専用画面1件を確認。配布パッケージは pacman -Qk omarchy で3322件中欠落0。

ファイルの一致と実動作は別に判定する。クリーンインストール、電源断、ふたの開閉、音声の外部送信、実際のコピーや再生操作は監査で実施していない。権限のない管理者専用領域、Mac 全体、アプリの内部 DB や非公開アカウントの差分までは保証しない。
