# -*- coding: utf-8 -*-
"""Отладка: точный код-путь по Aulus и иконкам."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402

# ---- Aulus ----
wt = F.api({"action": "parse", "page": "Aulus", "prop": "wikitext"})["parse"]["wikitext"]
heads = F.all_headings(wt)
print("Заголовки Aulus:", [(lv, t) for lv, t, _ in heads])
sk = F.parse_abilities(wt)
print("Навыков Aulus:", len(sk))
for s in sk:
    print("  ", s["heading"], "|", s["name"], "| CD:", s["cooldown"][:20])

# ---- иконки: повторяем код-путь ----
heroes = ["Layla", "Miya", "Tigreal", "Chou"]
page_files = {}
for i in range(0, len(heroes), 50):
    chunk = heroes[i:i + 50]
    d = F.api({"action": "query", "titles": "|".join(chunk), "prop": "images", "imlimit": "500"})
    for page in d["query"]["pages"]:
        page_files[page["title"]] = [im["title"] for im in page.get("images", [])]
for h in heroes:
    print(f"\n{len(page_files.get(h, []))} файлов у {h}")
    if h == "Layla":
        print("   пример:", page_files[h][:3])

skip_words = ("skin", "icon", "avatar", "emote", "splash", "logo", "spell",
              "tutorial", "comic", "video", "reveal", "concept", "banner")

def normf(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

for h in ("Layla",):
    files = [f for f in page_files.get(h, []) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    hn = normf(h)
    abilities = {s["heading"]: s for s in F.ABIL.get(h, [])} if hasattr(F, "ABIL") else {}
    for hh, s in abilities.items():
        sname = normf(s.get("name") or "")
        best, best_score = None, -1
        for f in files:
            fn = normf(f)
            low = f.lower()
            if any(w in low for w in skip_words):
                continue
            score = 0
            if sname and sname in fn:
                score += 35
            if hn in fn:
                score += 8
            if "(" in f:
                score -= 25
            if sname and fn == sname:
                score += 60
            if score > best_score:
                best, best_score = f, score
        print(f"  [{hh}] '{s.get('name')}' -> best={best} score={best_score}")
