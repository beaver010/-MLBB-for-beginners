# -*- coding: utf-8 -*-
"""Отладка парсера навыков."""
import json
import re
import sys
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


def split_heads(text):
    parts = re.split(r"\n(={2,4})\s*(.+?)\s*\1\n", text)
    out = []
    for i in range(1, len(parts), 3):
        out.append((len(parts[i]), parts[i + 1].strip(), parts[i + 2] if i + 2 < len(parts) else ""))
    return out


wt = api({"action": "parse", "page": "Layla", "prop": "wikitext"})["parse"]["wikitext"]
heads = split_heads(wt)
print("Заголовков:", len(heads))
for lv, t, c in heads:
    if re.search(r"[Ss]kill", t) or t in ("Abilities", "Passive"):
        print(f"  L{lv}: '{t}' len={len(c)} start={c[:60]!r}")

area = None
for lv, t, c in heads:
    if lv == 2 and t.strip() == "Abilities":
        area = c
        break
print("Abilities area len:", len(area) if area else None)
if area:
    m = re.search(r"\{\{\s*Ability\b", area)
    print("Ability template found at:", m.start() if m else None)
    sub = split_heads(area)
    print("Подсекций в Abilities:", [(t, len(c)) for lv, t, c in sub])
