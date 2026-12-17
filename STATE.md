# 初期ホームと実行時の設定を復元する

Omarchy 4.6.1-1 で確認。新しい OS では [本体の配置](REBUILD.md) に加えて次の設定を行う。対象はユーザーの操作感や常駐処理。インストーラーの内部状態、端末識別子、古い作業履歴は移植しない。

## 1. 画面、入力、ワークスペース

| 項目 | 参照値 | 復元後の確認 |
|---|---|---|
| 内蔵画面 | eDP-1、1920×1080、60 Hz、回転なし、倍率2。論理サイズ960×540 | `hyprctl monitors -j` で実画面と照合。新機種は出力名と対応モードを優先 |
| シェル・GTK | シェル12、GTK文字倍率1.0、Adwaita Sans 11、固定幅 Adwaita Mono 11、暗色優先、カーソル24 | `gsettings get org.gnome.desktop.interface text-scaling-factor` で確認。ディスプレイ倍率とは別 |
| GTK操作 | 主選択の貼り付けオン、ボタン配置は `:` | GTKのタイトルバーに余分なボタンがないか確認 |
| キーボード | jp、Japanese、タッチパッドは自然スクロール | `hyprctl devices -j` と `hyprctl getoption input:touchpad:natural_scroll -j` の bool を確認 |
| 既定レイアウト | dwindle。4番だけ floating | 4番で新しい通常ウィンドウを開き、別の番号では通常のタイル配置になるか確認 |
| 専用画面 | ChatGPT は5、Steam は6、音楽は名前付き cmus | 4番の浮動設定、Alt+G の一時配置、音楽の全画面は独立している |

ログイン後、表示パネルから内蔵画面を選ぶ。同じ構成なら次のコマンドで倍率を保存できる。

```bash
omarchy hyprland monitor scaling --monitor eDP-1 2
```

保存先は ~/.local/state/omarchy/monitors/settings。物理モニターごとの指定が monitors.lua より優先される。旧機の設定行や変更ログをそのまま転記しない。

**F4 で4番へ移ってから** `hyprctl activeworkspace -j | jq .id` が4であることを確認し、その画面の端末で次を実行する。

```bash
omarchy-hyprland-workspace-layout-toggle floating
omarchy-hyprland-workspace-layout-current
```

保存先は ~/.local/state/omarchy/workspace-layouts/4.lua。再ログイン後も floating になることを確認。元に戻す場合も4番で同じコマンドの引数を dwindle にする。設定が効かない場合は `hyprctl plugin list -j` で hyprbars を確認する。

テーマは Tokyo Night。バーは glassy、ドックは auto。実機には両方のぼかし設定が生成されていた。生成されない場合はシェルの設定画面で背景を選び直し、~/.local/state/omarchy/toggles/hypr/ の bar-glassy.lua と dock-glassy.lua を確認する。

## 2. 電源と低メモリ機向け設定

**電源プロファイルは AC・バッテリーとも power-saver。** 4.6.1 の設定スクリプトは保存値がないと AC で利用可能なら performance、それ以外は balanced を選ぶ。省電力を両方に記録するには以下を使う。

```bash
omarchy powerprofiles list
omarchy powerprofiles set ac power-saver
omarchy powerprofiles set battery power-saver
powerprofilesctl get
```

各コマンドは現在のプロファイルにも作用する。切り替え後は ~/.local/state/omarchy/powerprofiles/ の ac と battery を確認する。画面輝度55%、Turbo の許可、アイドル監視は[電源管理の追加部品](REBUILD.md)で別途実現する。保存済みの輝度数値は移植しない。

| OS側の条件 | この端末での観測と方針 |
|---|---|
| メモリ | zram は RAM 相当の設定、圧縮は zstd、vm.swappiness は100。配布スクリプト install/hardware/low-memory.sh が MemTotal 9 GiB 以下で選択する。新機種で無条件に強制しない |
| ブラウザ | Chrome と Chromium の低メモリポリシーでは効率モードを有効化し MemorySaverModeSavings は1。テーマ色は #1a1b26、配色は device |
| 時刻・言語 | Asia/Tokyo、NTP 有効。en_US.UTF-8 と ja_JP.UTF-8 を生成。OS の LANG は英語、デスクトップは日本語。/etc/omarchy/input-method は mozc |
| ストレージ | 参照機は Btrfs、/boot は vfat。Snapper の root は番号管理、通常・重要とも上限5、タイムライン作成なし。fstrim と snapper-cleanup のタイマー有効。新しいディスクにはインストーラーの割当を使う |
| 周辺機器 | MV7+ はログイン中の利用者向け hidraw アクセス規則あり。監査時の既定入力は内蔵 ALC255。MV7+ を必須マイクとみなさない |
| Steam | multilib と Intel Vulkan の32/64ビット、ntsync のロード設定、Proton Experimental の導入を確認。各ゲームの互換指定やセーブは別管理 |

## 3. 初期ホームとの比較

[初期ホーム差分](skeleton.tsv) は /etc/skel の通常ファイルとリンクを同じ相対パスで比較した結果。新規ユーザーのひな型と初回ログイン完了後の状態は異なる。変更者や削除理由はこの比較だけでは特定できない。

| 判定 | 件数 | 扱い |
|---|---:|---|
| 一致 | 8,420 | コピー不要 |
| 内容変更 | 9 | 既存の8設定と [Bashの起動処理](AUDIT.md) |
| 未配置 | 21 | 全て .local/share/applications のランチャー。復元先で不要ならメニューから非表示にする。アプリ本体は削除しない |
| Git参照差異 | 24 | Neovim プラグインの .git/packed-refs のみ。旧 Git 内部ファイルは移植しない |

[追加パス一覧](known-paths.txt) は追加設定を見落とさないための分類記録で、インストール指示ではない。旧 ChatGPT 常駐、1Password 起動、ビルド中間ファイル、端末固有の輝度、古いソースは不要。Gemkin は独立プロジェクトで管理する。

共通の指示は ~/.agents/AGENTS.md。~/.config/AGENTS.md と ~/.codex/AGENTS.md は同じファイルへのリンク。~/.codex/skills/cmus は ~/.agents/skills/cmus にリンクする。新規環境に既存の指示があれば内容を統合してからリンクする。Omarchy と Superwhisper の付属スキルはそれぞれのインストールで用意する。

## 4. 自動照合と限界

一般ユーザーでグラフィカルセッションに入り、リポジトリのルートから実行する。

```bash
python3 compare.py | diff -u inventory.md -
python3 audit.py
python3 survey.py
python3 -B -m unittest test_survey
```

- compare.py は配布設定の変更区分、audit.py は主要設定の内容と追加部品を比較する。
- survey.py は初期ホーム差分の増減、保存倍率、4番の配置、テーマ、背景、電源、スリープロックのマスクと、有効な [システム26件](enabled-system.txt)・[ユーザー23件](enabled-user.txt) を照合する。cups.service が disabled でも cups.socket と cups.path が有効ならオンデマンド起動が可能。Docker も socket が有効。全件を一括で有効にしない。
- 追加ファイルの探索は ~/.config 下の hypr、uwsm、environment.d、wireplumber、autostart、systemd/user、omarchy と ~/.local/bin の8か所。バックアップやロックファイル等は除外。未分類の名前はローカルだけで確認する。自動的なアップロードや設定変更は行わない。
- 終了値1には意図した差異や systemd に接続できなかった場合も含む。倍率2の記録の存在だけでは実際の表示は保証できない。複数モニターでは個別に確認する。
- 未知のアプリの内部設定、個人DB、管理者限定領域、独立プロジェクト、Mac の全サービスを自動照合するものではない。

### 配布ファイルの例外

`pacman -Qkk omarchy` でインストール補助スクリプト install/helpers/pacman-keyring.sh の差異を検出。OMARCHY_KEYRING_MANAGED_BY_ISO を条件に早期終了する2行を比較用に除いた結果、パッケージの SHA-256 と一致した。実ファイルは変更していない。再インストール時にこの差異を手作業で再現しない。

omarchy-settings では Limine 用ファイル2件が未配置。参照機のブート構成は systemd 系で、欠落の因果関係は未確認。sudoers 関連9件は読み取り権限がなく未確認。どちらも自動修復対象にしない。
