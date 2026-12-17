# -*- coding: utf-8 -*-
"""Отладка: Aulus + иконки."""
import json
import os
import re
import urllib.parse
import urllib.request

API = "https://mobile-legends.fandom.com/api.php"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) mlbb-fan-site/1.0"}
BASE = os.path.dirname(os.path.abspath(__file__))


def api(params):
    p = dict(params)
    p.update({"format": "json", "formatversion": "2"})
    url = API + "?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


# --- Aulus: что в секции ---
wt = api({"action": "parse", "page": "Aulus", "prop": "wikitext"})["parse"]["wikitext"]
i = wt.find("== Abilities ==")
j = wt.find("==", i + 20)
print("=== Aulus abilities area (первые 2600) ===")
print(wt[i:j][:2600])

# --- иконки ---
with open(os.path.join(BASE, "out", "heroes_icons.json"), encoding="utf-8") as f:
    icons = json.load(f)
tot = sum(1 for h in icons for v in icons[h].values() if v.get("image"))
print("\nИконок всего:", tot)
for h in ("Layla", "Miya", "Tigreal", "Chou"):
    print(" ", h, icons.get(h, {}))

# рефетч файлов Layla и лог матчинга
files = api({"action": "query", "titles": "Layla", "prop": "images", "imlimit": "500"})
print("\nКол-во страниц в ответе:", len(files["query"]["pages"]))
pg = files["query"]["pages"][0]
print("Кол-во файлов Layla:", len(pg.get("images", [])))
imgs = [f["title"] for f in pg.get("images", [])]
skill_names = ["Malefic Gun", "Malefic Bomb", "Void Projectile", "Destruction Rush"]
for sn in skill_names:
    matches = [f for f in imgs if re.sub(r"[^a-z0-9]", "", f.lower()).find(re.sub(r"[^a-z0-9]", "", sn.lower())) >= 0]
    print(f"  '{sn}': {matches[:8]}")
