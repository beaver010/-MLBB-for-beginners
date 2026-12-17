# -*- coding: utf-8 -*-
"""Быстрая правка: Мия (галерея) + эффекты в матче (236)."""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
sys.path.insert(0, BASE)
import fetch_effects as FE

skins = json.load(open(os.path.join(OUT, "skins_raw.json"), encoding="utf-8"))["heroes"]

# Мия из галереи главной страницы
d = FE.api({"action": "parse", "page": "Miya", "prop": "text", "format": "json", "formatversion": "2"})
miya = FE.gallery_to_skins(d["parse"]["text"]) if "parse" in d else []
skins["Miya"] = miya
json.dump({"heroes": skins}, open(os.path.join(OUT, "skins_raw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tot = sum(len(v) for v in skins.values())
wimg = sum(1 for a in skins.values() for s in a if s.get("img"))
print(f"skins: {tot}, with img: {wimg}, Miya: {len(miya)}", flush=True)

# эффекты в матче
de = FE.api({"action": "parse", "page": "Battle effects", "prop": "wikitext", "format": "json", "formatversion": "2"})
effects = FE.parse_battle_effects(de["parse"]["wikitext"]) if "parse" in de else []
json.dump(effects, open(os.path.join(OUT, "effects_raw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print("effects:", len(effects), dict(Counter(e["type"] for e in effects)), flush=True)