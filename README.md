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

4. (任意) 反応するチャンネルを制限する場合は、`.env` の `ALLOWED_CHANNEL_IDS` に
   チャンネルIDをカンマ区切りで設定(空 or 未設定なら全チャンネルで反応)

   ```
   ALLOWED_CHANNEL_IDS=123456789012345678,234567890123456789
   ```

   チャンネルIDは、Discord の設定で「開発者モード」を ON にし、
   チャンネルを右クリック →「チャンネルIDをコピー」で取得できます。

5. 起動

   ```sh
   python bot.py
   ```

## ファイル構成

| ファイル | 役割 |
|---------|------|
| `bot.py` | ボット本体(検索・ボタンUI・リアクション・DM) |
| `pokemon_data.json` | ポケモンデータ(タイプ・種族値・ポケ徹URL) |
| `scrape_poketetsu.py` | ポケ徹からデータを再取得するスクリプト |
| `.env` | Discordトークン・チャンネル設定(Git管理外) |
| `.env.example` | `.env` のテンプレート |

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
