#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сбор данных для вкладки «MLBB Эффекты»:
все скины со страниц Hero/Cosmetics (или Gallery героя как fallback).

Результат: out/skins_raw.json
"""
import html as htmlmod
import json
import os
import re
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120"}


def api(params, timeout=90):
    url = "https://mobile-legends.fandom.com/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def full_img(src):
    """Убираем тумбейл — берём оригинал."""
    if not src:
        return None
    return re.sub(r"/scale-to-width-down/\d+", "", src)


def parse_cosmetics(html):
    """Разбирает Hero/Cosmetics: список скинов (skin-box)."""
    skins = []
    for p in re.split(r'<div class="skin-box"', html)[1:]:
        price_m = re.search(r'<div class="skin-box-price[^>]*>(.*?)</div>', p, re.S)
        if not price_m:
            continue
        price = htmlmod.unescape(re.sub(r"<[^>]+>", "", price_m.group(1))).strip()
        # первый нетэговый скриншот-портрет в блоке (любое имя файла)
        portrait = None
        for fn, src in re.findall(r'data-image-name="([^"]+)"[^>]*data-src="([^"]+)"', p):
            low = fn.lower()
            if any(w in low for w in ("skin tag", "border", "separator", "icon")):
                continue
            portrait = full_img(src)
            break
        nm = re.search(r'<span class="skin-box-text-[^"]*">([^<]+)</span>', p)
        name = htmlmod.unescape(nm.group(1)).strip() if nm else ""
        tag = re.search(r'data-image-name="([^"]*[Ss]kin [Tt]ag[^"]*\.png)"', p)
        if name:
            skins.append({
                "name": name,
                "img": portrait,
                "price": price,
                "tag": tag.group(1) if tag else None,
            })
    return skins


def parse_gallery_fallback(html, hero):
    """Fallback: галерея на главной странице героя (File:Hero (Name).jpg + подпись)."""
    skins, seen = [], set()
    for m in re.finditer(r'data-caption="([^"]*)"[^>]*>(.*?)</div>', html, re.S):
        pass
    # ищем image + подпись рядом
    for m in re.finditer(r'data-image-name="([^"]*(?:jpg|png|webp))"[^>]*data-src="([^"]+)"[^>]*data-caption="([^"]*)"', html):
        fn, src, cap = m.group(1), m.group(2), htmlmod.unescape(m.group(3)).strip()
        if cap and cap not in seen:
            seen.add(cap)
            skins.append({"name": cap, "img": full_img(src), "price": "", "tag": None, "fallback": fn})
    return skins


def fetch_skins(heroes):
    result, problems = {}, []
    for i, h in enumerate(heroes):
        try:
            d = api({"action": "parse", "page": h + "/Cosmetics", "prop": "text", "format": "json", "formatversion": "2"})
            if "parse" not in d:
                problems.append(f"{h}: Cosmetics missing")
                d2 = api({"action": "parse", "page": h, "prop": "text", "format": "json", "formatversion": "2"})
                result[h] = parse_gallery_fallback(d2["parse"]["text"], h) if "parse" in d2 else []
                continue
            skins = parse_cosmetics(d["parse"]["text"])
            if not skins:
                d2 = api({"action": "parse", "page": h, "prop": "text", "format": "json", "formatversion": "2"})
                result[h] = gallery_to_skins(d2["parse"]["text"]) if "parse" in d2 else []
                problems.append(f"{h}: cosmetics empty -> gallery {len(result[h])}")
            else:
                # если у части скинов нет портрета — добрать сплэш-арты из галереи героя
                if any(not s.get("img") for s in skins):
                    try:
                        d2 = api({"action": "parse", "page": h, "prop": "text", "format": "json", "formatversion": "2"})
                        gmap = parse_gallery_map(d2["parse"]["text"]) if "parse" in d2 else {}
                        for s in skins:
                            if not s.get("img") and s["name"].lower() in gmap:
                                s["img"] = gmap[s["name"].lower()]
                        added = sum(1 for s in skins if s.get("img"))
                        if added:
                            problems.append(f"{h}: gallery fallback +{added} img")
                    except Exception:  # noqa: BLE001
                        pass
                result[h] = skins
        except Exception as e:  # noqa: BLE001
            problems.append(f"{h}: ERROR {e}")
        time.sleep(0.12)
    return result, problems


def parse_gallery_map(html):
    """Галерея на главной странице героя: {caption_lower: img_url} (сплэш-арты скинов)."""
    out = {}
    for m in re.finditer(r'<div class="wikia-gallery-item".*?</div></div>', html, re.S):
        block = m.group(0)
        cap = re.search(r'data-caption="([^"]*)"', block)
        src = re.search(r'data-src="([^"]+)"', block)
        name = re.search(r'data-image-name="([^"]+)"', block)
        if cap and src and name and not name.group(1).lower().endswith((".svg",)):
            c = htmlmod.unescape(cap.group(1)).strip().lower()
            if c:
                out[c] = full_img(src.group(1))
    return out


def gallery_to_skins(html):
    """Из галереи героя: [{name, img, price:'', tag:None}] (для героев без Cosmetics)."""
    g = parse_gallery_map(html)
    out, seen = [], set()
    for cap, src in g.items():
        name = cap.title()
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        out.append({"name": name, "img": src, "price": "", "tag": None})
    return out


def parse_rows(body):
    """Строки вики-таблицы: (name, icon, desc)."""
    lines = body.split("\n")
    out = []
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        m = re.match(r"^(!\s*scope=\"row\"\||\|)\s*(.+)$", ln)
        if m and not ln.startswith("|[[File:") and not ln.startswith("! scope=\"col\""):
            raw = ln[1:].strip()
            if raw.lower().startswith("scope=\"col\""):
                i += 1
                continue
            name = htmlmod.unescape(m.group(2).strip())
            icon, desc = None, ""
            for k in range(i + 1, min(i + 3, len(lines))):
                nxt = lines[k].strip()
                fm = re.match(r"^\|\s*\[\[File:([^\]|]+)(?:\|[^\]]*)?\]\](.*)$", nxt)
                if fm:
                    icon = htmlmod.unescape(fm.group(1).strip())
                    desc = htmlmod.unescape(re.sub(r"<[^>]+>", " ", fm.group(2))).replace("|", "").strip()
                    break
            if name:
                out.append({"name": name, "icon": icon, "desc": desc})
            i += 1
        else:
            i += 1
    return out


def _flush(typ, sub, buf, effects, tab):
    if not typ:
        return
    for r in parse_rows("\n".join(buf)):
        name = r["name"].strip()
        if not name or name.lower() in ("name", "-", "}", "|"):
            continue
        typ_full = f"{tab.strip()} › {typ}" if tab.strip().lower() != "mlbb" else typ
        effects.append({"tab": tab.strip(), "type": typ_full, "sub": sub, **r})


def parse_battle_effects(wt):
    """Разбирает 'Battle effects': [{type, sub, name, icon, desc}]."""
    wt = wt.replace("<tabber>", "").replace("</tabber>", "")
    parts = re.split(r"\|\-\|\s*([^=]+?)=", wt)
    effects = []
    for ji in range(1, len(parts), 2):
        tab = parts[ji].strip()
        body = parts[ji + 1]
        typ, sub, buf = "", "", []
        for ln in body.split("\n"):
            t2 = re.match(r"^==\s*(.*?)\s*==\s*$", ln.strip())
            t3 = re.match(r"^===+\s*(.*?)\s*===\s*$", ln.strip())
            t4 = re.match(r"^={4,}\s*(.*?)\s*={4,}\s*$", ln.strip())
            if t4:
                continue
            if t3:
                _flush(typ, sub, buf, effects, tab)
                buf = []
                sub = htmlmod.unescape(t3.group(1).strip())
            elif t2:
                _flush(typ, sub, buf, effects, tab)
                buf = []
                typ = htmlmod.unescape(t2.group(1).strip())
                sub = ""
            else:
                buf.append(ln)
        _flush(typ, sub, buf, effects, tab)
    seen, out = set(), []
    for e in effects:
        key = (e["type"], e["sub"], e["name"])
        if key in seen:
            continue
        seen.add(key)
        out.append(e)
    return out


def main():
    meta = json.load(open(os.path.join(OUT, "heroes_meta.json"), encoding="utf-8"))
    heroes = sorted(meta.keys())

    skins, problems = fetch_skins(heroes)
    with open(os.path.join(OUT, "skins_raw.json"), "w", encoding="utf-8") as f:
        json.dump({"heroes": {h: skins.get(h, []) for h in heroes}}, f, ensure_ascii=False, indent=1)
    total = sum(len(v) for v in skins.values())
    print(f"скинов собрано: {total}", flush=True)
    zero = [h for h, v in skins.items() if not v]
    print("герои без скинов (нужен ручной fallback):", zero, flush=True)
    print("проблемы:", problems[:20], flush=True)

    # эффекты в матче
    try:
        de = api({"action": "parse", "page": "Battle effects", "prop": "wikitext", "format": "json", "formatversion": "2"})
        effects = parse_battle_effects(de["parse"]["wikitext"]) if "parse" in de else []
        with open(os.path.join(OUT, "effects_raw.json"), "w", encoding="utf-8") as f:
            json.dump(effects, f, ensure_ascii=False, indent=1)
        from collections import Counter
        print("эффектов в матче:", len(effects), dict(Counter(e["type"] for e in effects)), flush=True)
    except Exception as e:  # noqa: BLE001
        print("battle effects ERROR", e, flush=True)


if __name__ == "__main__":
    main()
