"""ポケモンチャンピオンズ タイプ・種族値検索 Discord Bot

ポケモン名を含むメッセージに反応し、タイプと種族値を返信する。
返信に 📩 リアクションが付くと、リアクションした人の DM に
ポケモン徹底攻略の該当ページ URL を送る。
"""

import json
import os
from pathlib import Path

import discord
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")


def parse_allowed_channel_ids(raw: str | None) -> set[int]:
    """カンマ区切りのチャンネルID文字列をパースする。未設定・空なら空集合(=全チャンネル許可)。"""
    if not raw:
        return set()
    ids = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if not part.isdigit():
            raise SystemExit(
                f"ALLOWED_CHANNEL_IDS の値が不正です: {part!r} (数字のチャンネルIDをカンマ区切りで指定してください)"
            )
        ids.add(int(part))
    return ids


# 反応するチャンネルのID集合。空なら全チャンネルで反応する。
ALLOWED_CHANNEL_IDS = parse_allowed_channel_ids(os.getenv("ALLOWED_CHANNEL_IDS"))

DATA_FILE = Path(__file__).parent / "pokemon_data.json"
MAIL_EMOJI = "📩"
# 返信メッセージID -> ポケモンデータ(リアクションDM用)
sent_results: dict[int, dict] = {}
SENT_RESULTS_MAX = 1000

with open(DATA_FILE, encoding="utf-8") as f:
    POKEMONS: list[dict] = json.load(f)


def to_katakana(text: str) -> str:
    """ひらがなをカタカナに変換する。"""
    return "".join(
        chr(ord(ch) + 0x60) if "ぁ" <= ch <= "ゖ" else ch
        for ch in text
    )


def search_pokemons(query: str) -> list[dict]:
    """名前で検索する。完全一致があればそれを、なければ部分一致を返す。"""
    query = to_katakana(query.strip())
    if not query:
        return []
    exact = [p for p in POKEMONS if p["name"] == query]
    if exact:
        return exact
    return [p for p in POKEMONS if query in p["name"]]


def build_result_text(pokemon: dict) -> str:
    """チャンネル向け返信テキストを組み立てる。"""
    lines = [
        pokemon["name"],
        "タイプ: " + " / ".join(pokemon["types"]),
        "",
        f"HP: {pokemon['hp']}",
        f"こうげき: {pokemon['attack']}",
        f"ぼうぎょ: {pokemon['defense']}",
        f"とくこう: {pokemon['sp_attack']}",
        f"とくぼう: {pokemon['sp_defense']}",
        f"すばやさ: {pokemon['speed']}",
        f"合計: {pokemon['total']}",
    ]
    return "\n".join(lines)


def build_dm_text(pokemon: dict) -> str:
    """DM用のURLテキストを組み立てる。"""
    return f"{pokemon['name']} {pokemon['url']}"


def remember_result(message_id: int, pokemon: dict) -> None:
    """リアクションDM用に返信メッセージとポケモンの対応を記録する。"""
    if len(sent_results) >= SENT_RESULTS_MAX:
        oldest = next(iter(sent_results))
        del sent_results[oldest]
    sent_results[message_id] = pokemon


class PokemonButton(discord.ui.Button):
    def __init__(self, pokemon: dict):
        super().__init__(label=pokemon["name"], style=discord.ButtonStyle.primary)
        self.pokemon = pokemon

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_message(build_result_text(self.pokemon))
        reply = await interaction.original_response()
        remember_result(reply.id, self.pokemon)
        try:
            await reply.add_reaction(MAIL_EMOJI)
        except discord.HTTPException:
            pass


class PokemonSelectView(discord.ui.View):
    """複数候補から選択させるボタンUI(60秒でタイムアウト)。"""

    def __init__(self, pokemons: list[dict]):
        super().__init__(timeout=60)
        for pokemon in pokemons[:25]:  # ボタンは最大25個
            self.add_item(PokemonButton(pokemon))


intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True
client = discord.Client(intents=intents)


@client.event
async def on_ready():
    print(f"Logged in as {client.user}")


@client.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    # チャンネル制限が設定されていれば、対象外のチャンネルには反応しない
    if ALLOWED_CHANNEL_IDS and message.channel.id not in ALLOWED_CHANNEL_IDS:
        return

    hits = search_pokemons(message.content)
    if not hits:
        return

    if len(hits) == 1:
        pokemon = hits[0]
        reply = await message.channel.send(build_result_text(pokemon))
        remember_result(reply.id, pokemon)
        await reply.add_reaction(MAIL_EMOJI)
    else:
        view = PokemonSelectView(hits)
        text = f"{len(hits)}件見つかりました。ポケモンを選んでください。"
        if len(hits) > 25:
            text += "(表示は先頭25件まで)"
        await message.channel.send(text, view=view)


@client.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    if str(payload.emoji) != MAIL_EMOJI:
        return
    if payload.user_id == client.user.id:
        return
    pokemon = sent_results.get(payload.message_id)
    if pokemon is None:
        return

    user = await client.fetch_user(payload.user_id)
    try:
        await user.send(build_dm_text(pokemon))
    except discord.Forbidden:
        pass  # DMを受け取れない設定のユーザー


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("DISCORD_TOKEN が設定されていません。.env を確認してください。")
    client.run(TOKEN)
