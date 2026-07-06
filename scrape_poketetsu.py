"""ポケモン徹底攻略(ポケ徹)からチャンピオンズのポケモンデータを一括取得する。

タイプ別検索ページ(チャンピオンズ登場ポケモンのみが返る)を18タイプ分巡回して
名前・タイプを集め、種族値リスト(mode=all)と結合して pokemon_data.json に保存する。

注意: ポケ徹は Cloudflare で保護されており、通常の HTTP クライアントからの
アクセスは 403 になることがある。その場合はブラウザでの手動取得が必要
(README.md の「データの更新」を参照)。
"""

import json
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE = "https://yakkun.com"
OUT_FILE = Path(__file__).parent / "pokemon_data.json"
TYPE_NAMES = [
    "ノーマル", "かくとう", "ひこう", "どく", "じめん", "いわ",
    "むし", "ゴースト", "はがね", "ほのお", "みず", "くさ",
    "でんき", "エスパー", "こおり", "ドラゴン", "あく", "フェアリー",
]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}
ID_RE = re.compile(r"/ch/zukan/(n[\w-]+)")

session = requests.Session()
session.headers.update(HEADERS)


def get_soup(path: str) -> BeautifulSoup:
    res = session.get(BASE + path, timeout=30)
    res.raise_for_status()
    res.encoding = "euc_jp"
    return BeautifulSoup(res.text, "html.parser")


def scrape_types() -> dict[str, dict]:
    """タイプ別検索ページからチャンピオンズ登場ポケモンの名前とタイプを集める。"""
    pokemons: dict[str, dict] = {}
    for type_no in range(18):
        soup = get_soup(f"/ch/zukan/search/?search=1&type={type_no}")
        for dl in soup.select("div.pokemon dl.pokemon"):
            link = dl.select_one("dt a")
            match = ID_RE.search(link["href"])
            if not match:
                continue
            poke_id = match.group(1)
            if poke_id in pokemons:
                continue
            types = []
            for a in dl.select("dd.type a"):
                m = re.search(r"type=(\d+)", a.get("href", ""))
                if m:
                    types.append(TYPE_NAMES[int(m.group(1))])
            pokemons[poke_id] = {
                "id": poke_id,
                "name": link.get_text(strip=True),
                "types": types,
            }
        print(f"タイプ {TYPE_NAMES[type_no]}: 累計 {len(pokemons)} 匹")
        time.sleep(1)  # サイトに負荷をかけない
    return pokemons


def scrape_stats() -> dict[str, dict]:
    """種族値リスト(全ポケモン表示)から種族値を集める。"""
    soup = get_soup("/ch/stats_list.htm?mode=all")
    stats: dict[str, dict] = {}
    for tr in soup.select("table tr"):
        link = tr.select_one('a[href*="/ch/zukan/n"]')
        if not link:
            continue
        cells = [td.get_text(strip=True) for td in tr.find_all("td")]
        poke_id = ID_RE.search(link["href"]).group(1)
        stats[poke_id] = {
            "no": cells[0],
            "hp": int(cells[2]),
            "attack": int(cells[3]),
            "defense": int(cells[4]),
            "sp_attack": int(cells[5]),
            "sp_defense": int(cells[6]),
            "speed": int(cells[7]),
            "total": int(cells[8]),
        }
    return stats


def main():
    pokemons = scrape_types()
    stats = scrape_stats()

    merged = []
    for poke_id, p in pokemons.items():
        stat = stats.get(poke_id)
        if stat is None:
            # フォルム違い(ポワルン各フォルムなど)は基本フォルムの種族値を使う
            base_id = re.match(r"n\d+", poke_id).group(0)
            stat = stats.get(base_id)
        if stat is None:
            print(f"警告: {p['name']} の種族値が見つかりません。スキップします。")
            continue
        merged.append({**p, **stat, "url": f"{BASE}/ch/zukan/{poke_id}"})

    merged.sort(key=lambda p: (p["no"], p["id"]))
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print(f"{len(merged)} 匹分を {OUT_FILE.name} に保存しました。")


if __name__ == "__main__":
    main()
