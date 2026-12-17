# -*- coding: utf-8 -*-
"""Отладка: Aulus, Estes, Silvanna + иконки."""
import json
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


for name in ("Aulus", "Estes", "Silvanna", "Noctis"):
    wt = api({"action": "parse", "page": name, "prop": "wikitext"})["parse"]["wikitext"]
    # все заголовки
    heads = [(len(m.group(1)), m.group(2).strip(), m.end()) for m in re.finditer(r"^(={2,5})\s*(.*?)\s*\1\s*$", wt, re.M)]
    print(f"\n===== {name} ===== ({len(wt)} chars)")
    for lv, t, _ in heads:
        print(f"  L{lv}: {t}")
    # найдём секции способностей и кусок вокруг Ability/Skill
    for m in re.finditer(r"\{\{\s*(Ability|Skill)\b", wt):
        print(f"  {{{{ {m.group(1)} на позиции {m.start()} }}")
        print("   ...", wt[max(0, m.start() - 150):m.start()].split("\n")[-1][:80])
        print("   >>>", wt[m.start():m.start() + 300].replace("\n", " | ")[:300])

# иконки: посмотрим имена файлов на странице Layla и пример иконок
files = api({"action": "query", "titles": "Layla", "prop": "images", "imlimit": "500"})["query"]["pages"][0].get("images", [])
print("\n===== Файлы страницы Layla (первые 40) =====")
for f in files[:40]:
    print("  ", f["title"])
