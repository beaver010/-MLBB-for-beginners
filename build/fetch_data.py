#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрапер вики MLBB (mobile-legends.fandom.com):
- список всех героев
- мета-данные героев (роль, линия, сложность, характеристики) из Module:Hero/data
- навыки героев из шаблона {{Ability}} на страницах героев
- портреты героев и иконки навыков
Результат: build/out/*.json + build/out/summary.txt (для написания русских текстов)
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
os.makedirs(OUT, exist_ok=True)

API = "https://mobile-legends.fandom.com/api.php"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 mlbb-fan-site/1.0"}


def api(params, tries=5, delay=0.0):
    if delay:
        time.sleep(delay)
    p = dict(params)
    p.update({"format": "json", "formatversion": "2"})
    url = API + "?" + urllib.parse.urlencode(p)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.2 * (i + 1))
    raise RuntimeError(f"API failed for {url}: {last}")


SKIP = {
    "Cancelled heroes", "Heroes", "Hero roles", "List of heroes",
    "MLBB Wiki:Manual of Style/Hero format", "Lightborn", "Oriental Fighters",
    "The Exorcists/Member Introduction", "S.A.B.E.R.", "V.E.N.O.M.",
    "Heavenly Artifacts", "EXP Laner", "Gold Laner", "Mid Laner",
    "Side Laner", "Jungler", "Roamer", "Tank", "Fighter", "Assassin", "Mage",
    "Marksman", "Support",
}


def hero_list():
    members = api({"action": "query", "list": "categorymembers",
                   "cmtitle": "Category:Heroes", "cmlimit": "500"})["query"]["categorymembers"]
    heroes = [m["title"] for m in members
              if m["title"] not in SKIP
              and not m["title"].startswith(("Category:", "User ", "User:", "File:", "MediaWiki:", "Module:", "Template:"))]
    return sorted(set(heroes))


# ---------------- Lua->dict (только для Module:Hero/data) ----------------
LUA_STRING = re.compile(r'"(?:\\.|[^"\\])*"', re.S)


def lua_to_json(text):
    """Мини-парсер Lua таблиц вида ['key'] = 'value' / { ... } (все значения — строки)."""

    def parse_value(pos):
        # pos указывает на начало значения
        while pos < len(text) and text[pos] in " \t\r\n":
            pos += 1
        if text[pos] == "{":
            return parse_table(pos)
        if text[pos] == '"':
            m = LUA_STRING.match(text, pos)
            return json.loads(m.group(0)), m.end()
        raise ValueError(f"unexpected value at {pos}: {text[pos:pos+40]}")

    def parse_table(pos):
        # pos на '{'
        obj = {}
        pos += 1
        while True:
            while pos < len(text) and text[pos] in " \t\r\n":
                pos += 1
            if text[pos] == "}":
                return obj, pos + 1
            m = re.match(r'\[\s*("(?:\\.|[^"\\])*")\s*\]\s*=', text[pos:])
            if not m:
                raise ValueError(f"bad key at {pos}: {text[pos:pos+60]}")
            key = json.loads(m.group(1))
            pos += m.end()
            val, pos = parse_value(pos)
            obj[key] = val
            while pos < len(text) and text[pos] in " \t\r\n":
                pos += 1
            if text[pos] == ",":
                pos += 1
            elif text[pos] == "}":
                return obj, pos + 1
            else:
                raise ValueError(f"expected , or }} at {pos}: {text[pos:pos+60]}")

    pos = 0
    m = re.match(r"\s*return\s*", text)
    if m:
        pos = m.end()
    obj, _ = parse_value(pos)
    return obj


def fetch_hero_data_module():
    data = api({"action": "parse", "page": "Module:Hero/data", "prop": "wikitext", "disablelimitreport": "1"})
    wt = data["parse"]["wikitext"]
    return lua_to_json(wt)


# ---------------- Парсинг способностей ----------------
def parse_ability_block(body):
    """Из тела секции с одним {{Ability ...}} извлекает параметры."""
    params = {}
    cur = None
    for ln in body.split("\n"):
        m = re.match(r"^\s*(?:\|\s*){1,3}([a-zA-Z0-9_-]+)\s*=\s*(.*?)\s*$", ln)
        if m:
            cur = m.group(1)
            params[cur] = m.group(2)
        elif cur is not None and ln.strip():
            params[cur] += "\n" + ln
    return params


HEADING_RE = re.compile(r"^(={2,5})\s*(.*?)\s*\1\s*$", re.M)


def all_headings(text):
    """Возвращает список (level, title, content_start) всех заголовков подряд."""
    out = []
    for m in HEADING_RE.finditer(text):
        out.append((len(m.group(1)), m.group(2).strip(), m.end()))
    return out


def parse_abilities(wt):
    """Возвращает список навыков героя из вики-текста страницы. Может быть несколько секций Abilities."""
    heads = all_headings(wt)
    skills = []
    for idx, (level, title, area_start) in enumerate(heads):
        if level != 2 or title.strip() not in ("Abilities", "Skills"):
            continue
        area_end = len(wt)
        for j in range(idx + 1, len(heads)):
            if heads[j][0] == 2:
                area_end = heads[j][2]
                break
        area = wt[area_start:area_end]
        sub = all_headings(area)
        for i, (slevel, stitle, start) in enumerate(sub):
            if slevel != 3:
                continue
            end = sub[i + 1][2] if i + 1 < len(sub) and sub[i + 1][0] == 3 else len(area)
            content = area[start:end]
            m = re.search(r"\{\{\s*Ability\b", content, re.I)
            if not m:
                continue
            # маскируем <math>...</math> (LaTeX содержит {{ }} и ломает балансировку)
            masked = re.sub(r"<math>.*?</math>", lambda mm: "<math>" + "." * len(mm.group(0)[6:-7]) + "</math>", content, flags=re.S)
            depth = 0
            j = m.start()
            bend = None
            while j < len(masked):
                if masked.startswith("{{", j):
                    depth += 1
                    j += 2
                elif masked.startswith("}}", j):
                    depth -= 1
                    j += 2
                    if depth == 0:
                        bend = j
                        break
                else:
                    j += 1
            if bend is None:
                bend = content.rfind("}}")
                if bend == -1:
                    continue
            params = parse_ability_block(content[m.end():bend])
            JUNK = {"", "-", "}", "}}", "{{", "|", "none"}
            effects = [params.get(f"skill-effect-{k}", "").strip().lower() for k in (1, 2, 3)
                       if params.get(f"skill-effect-{k}", "").strip().lower() not in JUNK]
            terms = [params.get(f"term-{k}", "").strip().lower() for k in (1, 2, 3)
                     if params.get(f"term-{k}", "").strip().lower() not in JUNK]
            terms += [params.get(f"skill-type-{k}", "").strip().lower() for k in (1, 2, 3)
                      if params.get(f"skill-type-{k}", "").strip().lower() not in JUNK]
            seen_terms = set()
            terms = [t for t in terms if not (t in seen_terms or seen_terms.add(t))]
            skills.append({
                "heading": stitle,
                "name": params.get("name", "").strip(),
                "effects": [e.lower() for e in effects],
                "terms": [t.lower() for t in terms],
                "cooldown": params.get("cooldown", "").strip(),
                "mana": params.get("mana-cost", "").strip(),
                "duration": params.get("duration", "").strip(),
                "image": params.get("image", "").strip(),
                "description": params.get("description", "").strip(),
                "level_scaling": (params.get("level-scaling", "") or params.get("ls-1", "")).strip(),
                "ult_level_scaling": (params.get("ult-level-scaling", "") or params.get("ls-2", "")).strip(),
                "properties": params.get("properties", "").strip(),
                "formula": params.get("calc", "").strip(),
                "notes": params.get("notes", "").strip(),
            })
    return skills


from cleanlib import clean_wiki_text  # noqa: E402,F401


# ---------------- Иконки/портреты ----------------
def batch_query(params_list, batch_size=50):
    out = {}
    for i in range(0, len(params_list), batch_size):
        chunk = params_list[i:i + batch_size]
        data = api({"action": "query", "titles": "|".join(chunk)})
        for page in data["query"]["pages"]:
            out[page.get("title", "")] = page
    return out


def batch_images(titles, batch_size=45, width=96):
    """titles: список полных имён файлов. Возвращает {title: url}."""
    out = {}
    for i in range(0, len(titles), batch_size):
        chunk = titles[i:i + batch_size]
        data = api({"action": "query", "titles": "|".join(chunk),
                    "prop": "imageinfo", "iiprop": "url", "iiurlwidth": str(width)})
        for page in data["query"]["pages"]:
            ii = page.get("imageinfo") or []
            if ii:
                out[page["title"]] = ii[0].get("thumburl") or ii[0].get("url")
    return out


def clean_file(name):
    return name.replace(" ", "_")


# ---------------- Основной процесс ----------------
def main():
    heroes = hero_list()
    print(f"Героев (категория): {len(heroes)}")

    # мета-данные
    meta = fetch_hero_data_module()
    meta_out = {}
    missing_meta = []
    for h in heroes:
        if h in meta:
            meta_out[h] = meta[h]
        else:
            missing_meta.append(h)
    with open(os.path.join(OUT, "heroes_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta_out, f, ensure_ascii=False, indent=1)
    print(f"Мета получено: {len(meta_out)}, нет в модуле: {missing_meta}")

    # страницы героев и навыки
    abilities_out = {}
    problems = []
    for h in heroes:
        try:
            data = api({"action": "parse", "page": h, "prop": "wikitext"}, delay=0.12)
            wt = data["parse"]["wikitext"]
            skills = parse_abilities(wt)
            abilities_out[h] = skills
            if not skills:
                problems.append(f"{h}: навыки НЕ найдены")
        except Exception as e:  # noqa: BLE001
            problems.append(f"{h}: ОШИБКА {e}")
        print(f"  {h}: {len(abilities_out.get(h, []))} навыков")
    with open(os.path.join(OUT, "heroes_abilities.json"), "w", encoding="utf-8") as f:
        json.dump(abilities_out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "problems.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(problems))
    print("Проблемы:\n" + "\n".join(problems))

    # портреты
    portraits = {}
    pi_data = api({"action": "query", "titles": "|".join(heroes[:50]),
                   "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": "640"})
    for page in pi_data["query"]["pages"]:
        if page.get("thumbnail"):
            portraits[page["title"]] = page["thumbnail"]["source"]
    for i in range(50, len(heroes), 50):
        chunk = heroes[i:i + 50]
        d = api({"action": "query", "titles": "|".join(chunk),
                 "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": "640"})
        for page in d["query"]["pages"]:
            if page.get("thumbnail"):
                portraits[page["title"]] = page["thumbnail"]["source"]
    with open(os.path.join(OUT, "heroes_portraits.json"), "w", encoding="utf-8") as f:
        json.dump(portraits, f, ensure_ascii=False, indent=1)
    print(f"Портретов: {len(portraits)}")

    # иконки навыков: получаем список файлов каждой страницы героя и подбираем файл навыка
    def normf(s):
        return re.sub(r"[^a-z0-9]", "", s.lower())

    skip_words = ("skin", "icon", "avatar", "emote", "splash", "logo", "spell",
                  "tutorial", "comic", "video", "emote", "reveal", "concept", "banner")
    page_files = {}
    for h in heroes:
        d = api({"action": "query", "titles": h, "prop": "images", "imlimit": "500"})
        for page in d["query"]["pages"]:
            page_files[page["title"]] = [im["title"] for im in page.get("images", [])]

    icon_targets = {}
    for h, skills in abilities_out.items():
        files = [f for f in page_files.get(h, []) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        hn = normf(h)
        for s in skills:
            param = normf(s.get("image") or "")
            sname = normf(s.get("name") or "")
            best, best_score = None, -1
            for f in files:
                fn = normf(f)
                low = f.lower()
                if any(w in low for w in skip_words):
                    continue
                if re.search(r"\.[a-z]{3,4}$", f) and not f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                    continue
                score = 0
                if sname and sname in fn:
                    score += 35
                if param and param in fn:
                    score += 40
                if hn in fn:
                    score += 8
                if "(" in f:  # варианты скинов — не базовые иконки
                    score -= 25
                if sname and fn == sname:
                    score += 60  # точное совпадение {SkillName}.png
                if score > best_score:
                    best, best_score = f, score
            if best and best_score >= 30:
                icon_targets.setdefault((h, s["heading"]), best)
    found_icon_files = sorted(set(icon_targets.values()))
    icon_urls = batch_images([f.replace(" ", "_") for f in found_icon_files], 45, 96)
    icons = {}
    for (h, heading), fname in icon_targets.items():
        icons.setdefault(h, {})[heading] = {"image": icon_urls.get(fname.replace(" ", "_"))}
    with open(os.path.join(OUT, "heroes_icons.json"), "w", encoding="utf-8") as f:
        json.dump(icons, f, ensure_ascii=False, indent=1)
    found_icons = sum(1 for h in icons for v in icons[h].values() if v["image"])
    print(f"Иконок найдено: {found_icons}")

    # суммарный отчёт для авторинга русских текстов
    build_summary(heroes, meta_out, abilities_out, icons)


def build_summary(heroes, meta_out, abilities_out, icons):
    lines = []
    for h in heroes:
        m = meta_out.get(h, {})
        lines.append(f"===== {h} =====")
        lines.append(f"TITLE: {m.get('title', '')} | {m.get('int_name', '')}")
        lines.append(f"ROLE: {m.get('role1', '')} / {m.get('role2', '')} | LANE: {m.get('lane1', '')} / {m.get('lane2', '')}")
        lines.append(f"SPECIALTY: {m.get('specialty1', '')} / {m.get('specialty2', '')} | YEAR: {m.get('release_year', '')}")
        lines.append(f"RESOURCE: {m.get('resource', '')} | DMG: {m.get('dmg_type', '')} | ATK: {m.get('atk_type', '')}")
        r = m.get("ratings", {})
        lines.append(f"RATINGS: durability={r.get('durability', '')} offense={r.get('offense', '')} control={r.get('control_effect', '')} difficulty={r.get('difficulty', '')}/10")
        lines.append(f"DESC: {clean_wiki_text(m.get('description', ''))}")
        for s in abilities_out.get(h, []):
            lines.append(f"--- [{s['heading']}] {s['name']} | эффекты: {', '.join(s['effects']) or '-'} | terms: {', '.join(s['terms']) or '-'}")
            lines.append(f"    CD: {s['cooldown'] or '-'} | MANA: {s['mana'] or '-'} | duration: {s['duration'] or '-'} | icon: {icons.get(h, {}).get(s['heading'], {}).get('image') or 'НЕТ'}")
            lines.append(f"    DESC: {clean_wiki_text(s.get('description', ''))}")
            if s.get("level_scaling"):
                lines.append(f"    LEVEL: {clean_wiki_text(s['level_scaling'])}")
            if s.get("ult_level_scaling"):
                lines.append(f"    ULT-LEVEL: {clean_wiki_text(s['ult_level_scaling'])}")
            if s.get("properties"):
                lines.append(f"    PROPS: {clean_wiki_text(s['properties'])}")
            if s.get("formula"):
                lines.append(f"    CALC: {clean_wiki_text(s['formula'])}")
            if s.get("notes"):
                lines.append(f"    NOTES: {clean_wiki_text(s['notes'])}")
        lines.append("")
    with open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Сводка: {len(lines)} строк -> out/summary.txt")


def icons_from_html():
    """Достаёт иконки навыков из рендеренного HTML страниц героев и дополняет heroes_icons.json."""
    with open(os.path.join(OUT, "heroes_abilities.json"), encoding="utf-8") as f:
        abilities_out = json.load(f)
    with open(os.path.join(OUT, "heroes_icons.json"), encoding="utf-8") as f:
        icons = json.load(f)
    h3_re = re.compile(r'<h3><span class="mw-headline" id="([^"]+)"')
    img_re = re.compile(r'<img[^>]+src="(https:[^"]+)"')
    found = 0
    for h, skills in abilities_out.items():
        try:
            data = api({"action": "parse", "page": h, "prop": "text"}, delay=0.12)
            html = data["parse"]["text"]
        except Exception as e:  # noqa: BLE001
            print(f"  {h}: ошибка HTML {e}")
            continue
        heads = list(h3_re.finditer(html))
        for s in skills:
            heading = s["heading"]
            # id в HTML может отличаться от названия заголовка
            cands = [heading, heading.replace(" ", "_"), re.sub(r"\s+", "", heading)]
            seg_start = None
            for cand in cands:
                for hi, hm in enumerate(heads):
                    if hm.group(1) == cand:
                        seg_start = hi
                        break
                if seg_start is not None:
                    break
            if seg_start is None:
                continue
            seg_end = heads[seg_start + 1].start() if seg_start + 1 < len(heads) else len(html)
            seg = html[heads[seg_start].start():seg_end]
            im = img_re.search(seg)
            if im:
                url = im.group(1).split("?")[0]
                icons.setdefault(h, {})[heading] = {"image": url}
                found += 1
    with open(os.path.join(OUT, "heroes_icons.json"), "w", encoding="utf-8") as f:
        json.dump(icons, f, ensure_ascii=False, indent=1)
    print(f"Иконок из HTML: {found} (всего в файле: {sum(1 for h in icons for v in icons[h].values() if v.get('image'))})")


if __name__ == "__main__":
    if "--summary-only" in sys.argv:
        with open(os.path.join(OUT, "heroes_meta.json"), encoding="utf-8") as f:
            M = json.load(f)
        with open(os.path.join(OUT, "heroes_abilities.json"), encoding="utf-8") as f:
            A = json.load(f)
        with open(os.path.join(OUT, "heroes_icons.json"), encoding="utf-8") as f:
            I = json.load(f)
        build_summary(sorted(M.keys()) or sorted(A.keys()), M, A, I)
    elif "--icons-html" in sys.argv:
        icons_from_html()
    else:
        main()
