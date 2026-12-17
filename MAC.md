# Mac mini 連携の再構築と動作確認

[再構築手順の第5節](REBUILD.md#5-mac-と連携する) の詳細。新しい VAIO から既存の Mac を使う構成。音源、再生プロセス、出力先は Mac 側に残す。VAIO で共有するものは端末画面、キー操作、曲情報とテキスト。

## 1. 共通の通信経路

これらの機能は OpenSSH を利用する。SSL/TLS 証明書の発行は不要。Mac のリモートログインが対象ユーザーに許可されていること、LAN でホスト名を解決できることを確認する。参照構成は **標準外の SSH ポート** を使用する。接続先・ポート・ユーザー・ホスト鍵の確認名は旧端末の設定か Mac 管理者から別途取得する。番号を推測してサービス設定を変更しない。

VAIO の ~/.ssh/config に次の形式で記述する。山括弧はすべて置き換える。鍵は再発行または本人の鍵管理から復旧し、対応する公開鍵を Mac に登録する。自動接続にはログインセッションから利用できる鍵またはエージェントが必要。

```sshconfig
Host macmini
    HostName <Macのホスト名>
    Port <接続先ポート>
    HostKeyAlias <ホスト鍵を識別する固定名>
    User <Macのユーザー名>
    IdentityFile ~/.ssh/<専用鍵>
    IdentitiesOnly yes
    AddressFamily inet
    ConnectionAttempts 3
    ConnectTimeout 6
    ServerAliveInterval 30
    ServerAliveCountMax 3
```

初回は対話接続し、Mac 側で確認したホスト鍵の指紋と照合する。次の確認を順に行う。出力には個人情報が含まれ得るので公開しない。

```bash
ssh -F ~/.ssh/config -o BatchMode=yes -o ConnectTimeout=6 macmini true
ssh -o BatchMode=yes macmini 'screen -ls'
ssh -o BatchMode=yes macmini '/opt/homebrew/bin/cmus-remote -Q' | grep '^status '
```

1つ目が失敗したら名前解決、ポート、鍵、ユーザーの順に確認。1つ目だけ成功する場合は Mac の screen と cmus を確認する。SSH の設定を初期化しない。

## 2. クリップボードの3経路

すべて Mac → VAIO。画像やファイル本体の転送、逆方向の同期は対象外。手動送信も通信は VAIO から Mac へ開始する。VAIO 側に受信用 SSH サーバーを立てる必要はない。

| 操作 | 経路 | 確認 |
|---|---|---|
| VAIO で [macclip](tools/macclip) | SSH で pbpaste または指定した Mac 上のファイルを読み、UTF-8 を検査して wl-copy | wl-paste の値と照合して終了 |
| Mac で [vclip](tools/vclip) | pbpaste、ファイル、標準入力のいずれかを Base64 化。data2 から [VAIO の受信プロセス](tools/receive) へ送り、ack で結果を返す | 受信側が wl-paste と照合してから成功通知 |
| Mac で通常のコピー | [receive.py](parts/macmini-clipboard/receive.py) が SSH 経由で [watch.js](parts/macmini-clipboard/watch.js) を osascript に渡す。約350ミリ秒ごとに pasteboard の変更番号を確認し、新しいテキストだけを送る | 起動時の既存内容は送らない。切断後は systemd が再起動 |

Mac の手動送信を新設する場合だけ、Mac ユーザーで次を実行する。既存の通常ファイルをパイプで上書きしない。

```bash
(
    set -eu
    umask 077
    mkdir -p "$HOME/.vaio-clip" "$HOME/.local/bin"
    for name in data2 ack; do
        path="$HOME/.vaio-clip/$name"
        if [ ! -e "$path" ]; then mkfifo "$path"; fi
        test -p "$path"
    done
)
```

Mac の ~/.local/bin/vclip に tools/vclip をモード700で配置。非対話シェルでは絶対パスを使う。VAIO 側は [第5節](REBUILD.md) の配置後、手動送信用 vaio-clip.service と自動同期用 macmini-clipboard.service を別々に登録する。自動同期を選ぶと秘密の文字列も履歴に残り得る。

確認時はテスト文字列でクリップボードが置き換わる。自動同期を止めた状態で Mac のコピー → VAIO の macclip、次に Mac の `printf '日本語 test' | ~/.local/bin/vclip -` を試す。最後に自動同期を有効にして別の文字列をコピーする。各回 VAIO のエディタで貼り付けて確認。手動送信だけ失敗するなら FIFO と vaio-clip.service、自動だけ失敗するなら osascript と macmini-clipboard.service を調べる。

## 3. cmus の操作と専用仮想デスクトップ

Mac 側では同一ユーザーの GNU screen セッション cmus のウィンドウ0で cmus を動かす。既存のセッションを優先し、重複起動を避ける。音声ストリーミングや画面転送サーバーは使わない。

1. [バー](parts/plugins/vaio.cmus/BarWidget.qml) を左に登録。[title](parts/plugins/vaio.cmus/title) が約3秒ごとに SSH で cmus-remote -Q を照会し、曲名がなければファイル名を使う。右クリックの前曲・次曲・一時停止／再開は [control](parts/plugins/vaio.cmus/control) を通る。
2. [workspace](parts/plugins/vaio.cmus/workspace) は playing の間だけ systemd-run --user で一時ユニット vaio-cmus-view.service を起動。既に稼働中なら増やさない。このユニットの永続登録は不要。
3. Ghostty のクラスは org.vaio.cmus。[Hyprland 規則](changes/hypr/autostart.lua) が名前付きスペース name:cmus に silent かつ全画面で置く。通常の1〜6とは別枠で、起動時に作業中の画面を奪わない。バーの cmus を左クリックすると移動する。
4. 端末内の SSH は疑似端末を割り当て、Mac で UTF-8 と TERM=xterm-256color を指定し、`screen -A -U -p 0 -x cmus` で同じ画面に参加。上下、Tab、検索キー / は Mac 側にも反映される。切り離しを伴う -d や -D は使わない。
5. paused、stopped、offline では専用画面から以前のスペースへ戻り、必要なら1番へ移動。VAIO の閲覧用ユニットだけ停止。再生中に閲覧用接続だけ切れると次の照会で再接続する。手動で抜けるには Ctrl+A の後に d。q は Mac の cmus 本体を終了するため使わない。

右 Alt の音声操作は別系統。org.vaio.cmus または org.vaio.musicprompt でのみ [音楽用バインド](parts/cmus-voice/bindings.lua) が作動する。VAIO 上の tmux サーバー vaio-cmus、セッション music に Codex を開き、音声の認識結果を貼り付ける。Mac 上の screen と混同しない。

### 確認方法

```bash
systemctl --user is-active vaio-clip macmini-clipboard vaio-cmus-view
hyprctl clients -j | jq '[.[] | select(.class=="org.vaio.cmus") | {workspace:.workspace.name,fullscreen}]'
```

再生中は cmus に全画面のウィンドウが1件。停止中に閲覧用ユニットが inactive なのは正常。表示が見切れる場合は共有画面で Ctrl+A の後に Shift+F。Mac 側の表示サイズにも影響する。曲操作の確認は本人が再生変更を希望したときだけ行い、操作後は -Q を再取得する。
