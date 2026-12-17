#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка data/effects.js для вкладки «MLBB Эффекты»:
- out/skins_raw.json  (скины героев)
- перевод названий (MyMemory), кэш: out/fx_translations.json
- скачивание картинок в assets/fx/ (WebP-детект)
"""
import hashlib
import html as htmlmod
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
SITE_ROOT = os.path.join(BASE, "..")
ASSETS = os.path.join(SITE_ROOT, "assets", "fx")
os.makedirs(ASSETS, exist_ok=True)

sys.path.insert(0, BASE)
import translate as TR  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120"}
TRANSL_JSON = os.path.join(OUT, "fx_translations.json")

TERM_REPLACE = [
    ("Ultimate", "Ультимейт"), ("Skin", "Скин"), ("Hero", "Герой"), ("Cost", "Цена"),
    ("Limited-Time Event", "Лимитированное событие"), ("Starlight Membership", "Старлайт-подписка"),
    ("The Same as Before", "Как раньше"), ("Basic", "Базовый"),
]
NAME_ALIAS = [
    ("Chou", "Чу"), ("Yu Zhong", "Чонг"), ("Dyrroth", "Дариус"), ("Jawhead", "Кусака"),
    ("Aamon", "Эймон"), ("Gusion", "Госсен"), ("Helcurt", "Хелкарт"), ("Lunox", "Люнокс"),
    ("Terizla", "Тэризла"), ("Balmond", "Бальмонд"), ("Hylos", "Хилос"), ("Eudora", "Эйдора"),
    ("Phoveus", "Фовиус"), ("Zhask", "Заск"), ("Zilong", "Зилонг"), ("Pharsa", "Фаша"),
    ("Kaja", "Кайя"), ("Cici", "Чичи"), ("Saber", "Сабер"), ("Rafaela", "Рафаэль"),
    ("Suyou", "Су Ё"), ("Yi Sun-shin", "Ли Сун-Син"), ("X.Borg", "Икс.Борг"),
]


def apply_alias(text):
    if not text:
        return text
    for a, b in TERM_REPLACE + NAME_ALIAS:
        text = text.replace(a, b)
    return text


def load_trans():
    if os.path.exists(TRANSL_JSON):
        try:
            return json.load(open(TRANSL_JSON, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {}
    return {}


def save_trans(d):
    tmp = TRANSL_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, TRANSL_JSON)


def clean_name(s):
    """Убирает вики-разметку ({{hi|X}}, {{...}}, скобки) из имени/описания."""
    s = re.sub(r"\{\{\s*hi\s*\|[^{}]*?(?:name=)?([^|}{]+)[^{}]*\}\}", r"\1", s)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"[{}|#]", " ", s)
    return re.sub(r"\s{2,}", " ", htmlmod.unescape(s)).strip()


def g_one(text):
    """Одиночный запрос к Google Translate (работает стабильно)."""
    import time as _t
    url = ("https://translate.googleapis.com/translate_a/single"
           "?client=gtx&sl=en&tl=ru&dt=t&q=" + urllib.parse.quote(text))
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(4):
        TR.pace()
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            out = "".join(seg[0] for seg in data[0] if seg and isinstance(seg, list) and seg[0])
            return out.strip() or None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                _t.sleep(2 + attempt * 3)
            else:
                return None
        except Exception:  # noqa: BLE001
            return None
    return None


def fill_translations(texts, done):
    """Добирает переводы: Google по одному, остаток — MyMemory."""
    todo = [t for t in texts if t not in done or done.get(t) == t]
    if not todo:
        return done
    consec = 0
    for i, t in enumerate(todo, 1):
        try:
            ru = g_one(t)
        except Exception:  # noqa: BLE001
            ru = None
        if ru and ru.strip() and ru.strip() != t:
            done[t] = apply_alias(ru)
            consec = 0
        else:
            # «эхо» непереводимого имени — не сбой; сбой — только None
            consec = consec + 1 if ru is None else 0
        if i % 30 == 0:
            save_trans(done)
        if consec > 25:  # гугл банит — переходим на MyMemory
            break
    save_trans(done)
    rest = [q for q in todo if q not in done or done.get(q) == q]
    for m, q in enumerate(rest, 1):
        try:
            ru = TR.translate_mymemory(q)
        except Exception:  # noqa: BLE001
            ru = None
        if ru:
            done[q] = apply_alias(ru)
        if m % 40 == 0:
            save_trans(done)
    save_trans(done)
    return done


def translate_names(texts, done):
    todo = [t for t in texts if t not in done]
    for i, t in enumerate(todo, 1):
        ru = TR.translate_mymemory(t)
        if ru:
            done[t] = apply_alias(ru)
        if i % 40 == 0:
            save_trans(done)
            print(f"transl {i}/{len(todo)}", flush=True)
    save_trans(done)
    return done


def api(params, timeout=90):
    url = "https://mobile-legends.fandom.com/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def sniff_ext(data):
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    return ".jpg"


def download(url, dest_base, tag):
    for ext in (".webp", ".png", ".jpg", ".jpeg"):
        if os.path.exists(dest_base + ext) and os.path.getsize(dest_base + ext) > 0:
            return dest_base + ext, True
    os.makedirs(os.path.dirname(dest_base), exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    tmp = dest_base + ".part"
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                data = r.read()
            if data:
                with open(tmp, "wb") as f:
                    f.write(data)
                final = dest_base + sniff_ext(data)
                os.replace(tmp, final)
                return final, True
        except Exception:  # noqa: BLE001
            pass
    try:
        os.remove(tmp)
    except OSError:
        pass
    return None, False


def loc(url, subdir, key):
    """Скачивает url в assets/fx/<subdir>/<key>_<md5>.<ext>, возвращает относительный путь."""
    if not url:
        return None
    h = hashlib.md5(url.encode("utf-8")).hexdigest()[:10]
    slug = re.sub(r"[^A-Za-z0-9]+", "_", key).strip("_")[:40] or "img"
    dest_base = os.path.join(ASSETS, subdir, f"{slug}_{h}")
    rel = f"assets/fx/{subdir}/{os.path.basename(dest_base)}"
    final, ok = download(url, dest_base, h)
    if not ok:
        return None
    base, ext = os.path.splitext(final)
    return rel + ext


def main():
    skins_raw = json.load(open(os.path.join(OUT, "skins_raw.json"), encoding="utf-8"))["heroes"]
    heroes = json.loads(open(os.path.join(SITE_ROOT, "data", "heroes.js"), encoding="utf-8").read().split("= ", 1)[1].rstrip(";\n"))
    hero_ru = {h["id"]: h["name_ru"] for h in heroes["heroes"]}

    # ---- нормализация скинов, дедуп ----
    skins = []
    seen = set()
    for hero in sorted(skins_raw):
        for s in skins_raw[hero]:
            name = clean_name(s.get("name") or "")
            if not name:
                continue
            key = (hero, name.lower())
            if key in seen:
                continue
            seen.add(key)
            skins.append({
                "hero": hero,
                "hero_ru": hero_ru.get(hero, hero),
                "name_en": name,
                "type": s.get("tag"),
                "price": htmlmod.unescape(s.get("price") or "").strip(),
                "img": s.get("img"),
            })
    skins.sort(key=lambda x: (x["hero"], x["name_en"].lower()))

    print(f"skins: {len(skins)}", flush=True)

    # ---- перевод названий ----
    all_names = sorted(set(s["name_en"] for s in skins))
    trans = fill_translations(all_names, load_trans())
    for s in skins:
        s["name_ru"] = trans.get(s["name_en"]) or s["name_en"]

    # ---- скачивание картинок ----
    jobs = []
    for i, s in enumerate(skins):
        if s["img"]:
            jobs.append((s["img"], f"skins/{s['hero']}", s["name_en"]))

    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(lambda j: (j, loc(j[0], j[1], j[2])), jobs))
    url_to_rel = {jobs[i][0]: results[i][1] for i in range(len(jobs))}
    for s in skins:
        if s.get("img") and s["img"] in url_to_rel and url_to_rel[s["img"]]:
            s["img"] = url_to_rel[s["img"]]
        else:
            s["img"] = None

    # ---- эффекты в матче ----
    effects_raw = json.load(open(os.path.join(OUT, "effects_raw.json"), encoding="utf-8"))
    fxs = []
    seenfx = set()
    for e in effects_raw:
        name = clean_name(e.get("name") or "")
        if not name:
            continue
        key = (e.get("type", ""), name.lower())
        if key in seenfx:
            continue
        seenfx.add(key)
        fxs.append({
            "type": e.get("type", ""),
            "sub": clean_name(e.get("sub") or ""),
            "name_en": name,
            "icon_file": e.get("icon"),
            "desc": clean_name(e.get("desc") or ""),
            "img": None,
        })
    fx_names = sorted(set(f["name_en"] for f in fxs))
    trans2 = fill_translations(fx_names, trans)
    for f in fxs:
        f["name_ru"] = trans2.get(f["name_en"]) or f["name_en"]
    fx_descs = sorted(set(f["desc"] for f in fxs if f["desc"] and len(f["desc"]) > 2))
    trans3 = fill_translations(fx_descs, trans2)
    for f in fxs:
        f["desc_ru"] = trans3.get(f["desc"]) if f["desc"] else ""
    icon_files = [f["icon_file"] for f in fxs if f["icon_file"]]
    icon_urls = {}
    if icon_files:
        for i in range(0, len(icon_files), 45):
            chunk = icon_files[i:i + 45]
            titles = "|".join((c if c.startswith("File:") else "File:" + c).replace(" ", "_") for c in chunk)
            d = api({"action": "query", "titles": titles,
                     "prop": "imageinfo", "iiprop": "url", "iiurlwidth": "240", "format": "json", "formatversion": "2"})
            for pg in d["query"]["pages"]:
                ii = pg.get("imageinfo") or []
                if ii:
                    key = pg["title"]
                    key = key if key.startswith("File:") else "File:" + key
                    icon_urls[key] = ii[0].get("thumburl") or ii[0].get("url")
    fx_jobs = []
    for f in fxs:
        if f["icon_file"]:
            c = f["icon_file"]
            c = c if c.startswith("File:") else "File:" + c
            u = icon_urls.get(c) or icon_urls.get(c.replace(" ", "_"))
            if u:
                f["img"] = u
                fx_jobs.append((u, "icons", f["name_en"]))
    with ThreadPoolExecutor(max_workers=6) as ex:
        fx_results = list(ex.map(lambda j: (j, loc(j[0], j[1], j[2])), fx_jobs))
    fx_url_map = {fx_jobs[i][0]: fx_results[i][1] for i in range(len(fx_jobs))}
    for f in fxs:
        if f.get("img") and f["img"] in fx_url_map and fx_url_map[f["img"]]:
            f["img"] = fx_url_map[f["img"]]
        else:
            f["img"] = None
    print(f"effects: {len(fxs)}", flush=True)

    payload = {
        "generated": __import__("datetime").date.today().isoformat(),
        "skins": skins,
        "effects": fxs,
    }
    js = "/* Auto-generated by build_effects.py - do not edit manually. */\n"
    js += "window.MLBB_EFFECTS = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    with open(os.path.join(SITE_ROOT, "data", "effects.js"), "w", encoding="utf-8") as f:
        f.write(js)
    print(f"OK: {len(skins)} skins, {len(fxs)} effects -> data/effects.js", flush=True)


if __name__ == "__main__":
    main()
