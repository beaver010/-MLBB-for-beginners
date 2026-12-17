# -*- coding: utf-8 -*-
"""Отладка: Estes область способностей + иконки."""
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


wt = api({"action": "parse", "page": "Estes", "prop": "wikitext"})["parse"]["wikitext"]
heads = [(len(m.group(1)), m.group(2).strip(), m.end()) for m in re.finditer(r"^(={2,5})\s*(.*?)\s*\1\s*$", wt, re.M)]
ai = None
for i, (lv, t, _) in enumerate(heads):
    if lv == 2 and t in ("Abilities", "Skills"):
        ai = i
        break
print("Индекс секции:", ai)
if ai is not None:
    ae = next((h[2] for h in heads[ai + 1:] if h[0] == 2), len(wt))
    print("=== Estes abilities area ===")
    print(wt[heads[ai][2]:ae][:3000])

print("\n=== Иконки в heroes_icons.json ===")
with open(os.path.join(BASE, "out", "heroes_icons.json"), encoding="utf-8") as f:
    icons = json.load(f)
for h in ("Layla", "Miya", "Aamon", "Tigreal"):
    print(f"  {h}: {icons.get(h)}")

print("\n=== Файлы Miya (первые 30) + Abel? ===")
files = api({"action": "query", "titles": "Miya", "prop": "images", "imlimit": "500"})["query"]["pages"][0].get("images", [])
for f in files[:30]:
    print("  ", f["title"])
