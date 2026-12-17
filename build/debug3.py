# -*- coding: utf-8 -*-
"""Отладка: Estes секции, Silvanna Skill 2, иконки."""
import json
import os
import re
import urllib.parse
import urllib.request

API = "https://mobile-legends.fandom.com/api.php"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) mlbb-fan-site/1.0"}


def api(params):
    p = dict(params)
    p.update({"format": "json", "formatversion": "2"})
    url = API + "?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


# --- Estes: что внутри секций Abilities ---
wt = api({"action": "parse", "page": "Estes", "prop": "wikitext"})["parse"]["wikitext"]
i = wt.find("== Abilities ==")
print("===== Estes, область Abilities (первые 1600 симв.) =====")
print(wt[i:i + 1600])

# --- Silvanna Skill 2 ---
wt = api({"action": "parse", "page": "Silvanna", "prop": "wikitext"})["parse"]["wikitext"]
i = wt.find("===Skill 2===")
print("\n===== Silvanna Skill 2 (первые 1200 симв.) =====")
print(wt[i - 20:i + 1200])

# --- иконки: что попало в heroes_icons.json ---
with open(os.path.join("out", "heroes_icons.json"), encoding="utf-8") as f:
    icons = json.load(f)
count = 0
for h, d in icons.items():
    for k, v in d.items():
        if v.get("image"):
            count += 1
            print(f"  ICON: {h} [{k}] -> {v['image'][:90]}")
print(f"Всего иконок: {count}")
