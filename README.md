# ポケモンチャンピオンズ タイプ・種族値検索 Discord Bot

ポケモン名を送ると、タイプと種族値を返す Discord ボット。
対象は**ポケモンチャンピオンズに登場するポケモン**(メガシンカ・フォルム違い込み、全316匹)。
フォーマットは [906ns/mhr-bot](https://github.com/906ns/mhr-bot) を踏襲。

## 機能

- ポケモン名(カタカナ・ひらがな、部分一致対応)でタイプ・種族値を返信
- 候補が複数あるときはボタンで選択(60秒でタイムアウト)
- 返信に 📩 リアクションを付けると、ポケモン徹底攻略の該当ページ URL を DM に送信

### 出力例

```
ガブリアス
タイプ: ドラゴン / じめん

HP: 108
こうげき: 130
ぼうぎょ: 95
とくこう: 80
とくぼう: 85
すばやさ: 102
合計: 600
```

## セットアップ

1. 依存パッケージをインストール

   ```sh
   pip install -r requirements.txt
   ```

2. [Discord Developer Portal](https://discord.com/developers/applications) でボットを作成し、
   **MESSAGE CONTENT INTENT** を有効にしてトークンを取得

3. `.env.example` をコピーして `.env` を作り、トークンを設定

   ```sh
   cp .env.example .env
   ```

4. 起動

   ```sh
   python bot.py
   ```

## ラズパイでの常時稼働

Raspberry Pi OS 上で systemd により自動起動・自動再起動させる手順。

1. クローンして環境構築

   ```sh
   cd ~
   git clone https://github.com/906ns/pokemon-champions-bot.git
   cd pokemon-champions-bot
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   cp .env.example .env
   nano .env   # DISCORD_TOKEN=... を設定
   ```

2. 動作確認(Ctrl+C で終了)

   ```sh
   .venv/bin/python bot.py
   ```

3. systemd サービスを登録

   `pokemon-bot.service` の `User` と 2 箇所のパスを自分のユーザー名に合わせて編集してから:

   ```sh
   sudo cp pokemon-bot.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now pokemon-bot
   ```

4. 状態確認・ログ

   ```sh
   systemctl status pokemon-bot
   journalctl -u pokemon-bot -f
   ```

コード更新時は `git pull` 後に `sudo systemctl restart pokemon-bot`。

## ファイル構成

| ファイル | 役割 |
|---------|------|
| `bot.py` | ボット本体(検索・ボタンUI・リアクション・DM) |
| `pokemon_data.json` | ポケモンデータ(タイプ・種族値・ポケ徹URL) |
| `scrape_poketetsu.py` | ポケ徹からデータを再取得するスクリプト |
| `pokemon-bot.service` | ラズパイ常時稼働用の systemd ユニット |
| `.env` | Discordトークン(Git管理外) |

## データの更新

`pokemon_data.json` はポケモン徹底攻略(ポケ徹)から取得したデータです。
レギュレーション追加などで更新したいときは以下を実行します。

```sh
python scrape_poketetsu.py
```

**注意:** ポケ徹は Cloudflare で保護されているため、このスクリプトが
403 エラーになる場合があります。その場合は、ブラウザで
`https://yakkun.com/ch/zukan/search/?search=1&type=0` 〜 `type=17`(タイプ別の内定ポケモン)と
`https://yakkun.com/ch/stats_list.htm?mode=all`(種族値一覧)を開いて
データを取得し直してください(初回データはこの方法で作成)。
