#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка data/heroes.js из:
- out/heroes_meta.json       (мета героев из Module:Hero/data)
- out/heroes_abilities.json  (навыки из вики)
- out/heroes_portraits.json  (портреты)
- out/heroes_icons.json      (иконки навыков)
- ru/ru_part*.py             (русские названия героев и тексты для новичков)
"""
import json
import os
import re
import sys
import datetime
import hashlib
import posixpath
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
RU_DIR = os.path.join(BASE, "ru")
SITE_ROOT = os.path.join(BASE, "..")
SITE_DATA = os.path.join(SITE_ROOT, "data")
os.makedirs(SITE_DATA, exist_ok=True)

ASSET_FAILS = []

with open(os.path.join(OUT, "heroes_meta.json"), encoding="utf-8") as f:
    META = json.load(f)
with open(os.path.join(OUT, "heroes_abilities.json"), encoding="utf-8") as f:
    ABIL = json.load(f)
with open(os.path.join(OUT, "heroes_portraits.json"), encoding="utf-8") as f:
    PORT = json.load(f)
with open(os.path.join(OUT, "heroes_icons.json"), encoding="utf-8") as f:
    ICONS = json.load(f)

# русский перевод проф-текстов (en -> ru), если уже сгенерирован
TRANS = {}
trans_path = os.path.join(OUT, "translations.json")
if os.path.exists(trans_path):
    TRANS = json.load(open(trans_path, encoding="utf-8"))


# Выравнивание транслитераций в переведённом тексте под официальные русские имена
NAME_ALIAS = [
    ("Юй Чжун", "Чонг"), ("Ю Чжун", "Чонг"), ("Ючжун", "Чонг"),
    ("Чоу", "Чу"), ("Чанъэ", "Чан'Э"), ("И Сун-Син", "Ли Сун-Син"),
    ("Дюррот", "Дариус"), ("Джоухед", "Кусака"), ("Аамон", "Эймон"),
    ("Гуссион", "Госсен"), ("Гусион", "Госсен"), ("Хелкурт", "Хелкарт"),
    ("Лунос", "Люнокс"), ("Теризла", "Тэризла"), ("Балмонд", "Бальмонд"),
    ("Хайлос", "Хилос"), ("Эудора", "Эйдора"), ("Фовеус", "Фовиус"),
    ("Жаск", "Заск"), ("Цзылун", "Зилонг"), ("Наталья\u200b", "Наталья"),
]


# Английские термины, которые Гугл иногда оставляет в скобках (порядок: длинные → короткие)
TERM_REPLACE = [
    ("Total Magic Power", "маг. сила"), ("Total Physical Attack", "физ. атака"),
    ("(Magic Damage)", "(маг. урон)"), ("(Physical Damage)", "(физ. урон)"),
    ("(True Damage)", "(истинный урон)"), ("(magic damage)", "(маг. урон)"),
    ("(physical damage)", "(физ. урон)"), ("(true damage)", "(истинный урон)"),
    ("(heal)", "(лечение)"), ("(shield)", "(щит)"),
    ("Magic Damage", "маг. урон"), ("Physical Damage", "физ. урон"),
    ("True Damage", "истинный урон"), ("Max HP", "макс. HP"), ("Basic Attack", "обычная атака"),
]


def apply_alias(text):
    if not text:
        return text
    for a, b in TERM_REPLACE:
        text = text.replace(a, b)
    for a, b in NAME_ALIAS:
        text = text.replace(a, b)
    return text


def tr_ru(en):
    """Перевод строки EN -> RU (или оригинал, если перевода нет)."""
    if not en:
        return en
    ru = TRANS.get(en)
    if ru:
        return apply_alias(ru)
    return en

# ---------- русские данные ----------
RU_ALL = {}
sys.path.insert(0, RU_DIR)
for fn in sorted(os.listdir(RU_DIR)):
    if fn.startswith("ru_part") and fn.endswith(".py"):
        mod = __import__(fn[:-3])
        for k, v in getattr(mod, "PART").items():
            RU_ALL[k] = v

# ---------- утилиты ----------
from cleanlib import clean_wiki_text  # noqa: E402


def clean(text):
    """Чистка вики-разметки (обёртка над cleanlib)."""
    return clean_wiki_text(text)


SCALE_RE = re.compile(r"\{\{scale\|([^{}]*)\}\}")


def parse_scale(match_str):
    """Разбирает строку параметров шаблона {{scale|...}} в dict."""
    d = {}
    for pair in match_str.split("|"):
        pair = pair.strip()
        if "=" in pair:
            k, v = pair.split("=", 1)
            d[k.strip()] = v.strip()
        elif pair:
            d.setdefault("type", pair)  # позиционный тип: pd / md / td / hp / shield
    return d


ST_SCALE = re.compile(r"\{\{[Ss]?scale\|([^{}]*)\}\}", re.I)


def scale_to_en(d):
    parts = []
    if d.get("base"):
        parts.append(d["base"].replace("-", "–"))
    for key, suffix in (("total-pa", "Total Physical Attack"), ("total-mp", "Total Magic Power"),
                        ("total-hp", "Max HP")):
        if key in d:
            parts.append(f"+{d[key]}% {suffix}".strip())
    dmg = {"pd": "Physical Damage", "md": "Magic Damage", "td": "True Damage",
           "hp": "heal", "shield": "shield"}.get(d.get("type", ""))
    core = " ".join(parts)
    if dmg and core:
        return f"{core} ({dmg})"
    return core or dmg or ""


def describe_desc(text):
    """Возвращает (clean_en, scale_data) для описания навыка."""
    scale = None
    def repl(m):
        nonlocal scale
        d = parse_scale(m.group(1))
        if d.get("base") is not None or d.get("total-pa") or d.get("total-mp"):
            scale = d
        return scale_to_en(d)
    t = ST_SCALE.sub(repl, text)
    t = clean(t)
    return t, scale


def num_list(raw):
    """'6.0 / 5.6 / 5.2 ...' -> ['6.0','5.6',...] (только числа с уровней)."""
    if not raw:
        return []
    out = []
    for part in raw.split("/"):
        m = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", part)
        if m:
            out.append(m.group(1))
    return out


def bullet_lines(text):
    if not text:
        return []
    lines = [re.sub(r"^\s*[*•]\s*", "", ln).strip() for ln in text.split("\n")]
    return [ln for ln in lines if ln]


def clean_lines(text):
    """Пули с очисткой вики-разметки (для свойств и примечаний)."""
    out = []
    for ln in bullet_lines(text):
        c = clean(ln).strip()
        if c and c not in ("}}", "{{", "|", "}", "{"):
            out.append(c)
    return out


def parse_level_scaling(text):
    """Из level-scaling / ult-level-scaling: (label, values, остальные строки)."""
    label, values, extra = None, [], []
    text = clean(text or "")
    for ln in text.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        m = re.match(r"^([^:]+):\s*(.+)$", ln)
        if m:
            vals = num_list(m.group(2))
            if vals and label is None:
                label = m.group(1).strip()
                values = vals
                continue
            if vals:
                extra.append(f"{m.group(1).strip()}: {' / '.join(vals)}")
                continue
        extra.append(ln)
    return label, values, extra


DMG_RU = {"pd": "физ. урон", "md": "маг. урон", "td": "истинный урон", "ad": "физ. урон",
          "hp": "лечение", "heal": "лечение", "shield": "щит"}
TYPE_LABEL = {"pd": "Физический", "md": "Магический", "td": "Истинный"}


ASSET_EXTS = (".webp", ".png", ".jpg", ".jpeg", ".gif")


def sniff_ext(data):
    """Настоящий формат картинки (Fandom отдаёт WebP даже по .png-ссылке)."""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    return ".bin"


def asset_rel(url, kind, hero):
    """Базовый локальный путь картинки (без расширения — его определяем по содержимому)."""
    if not url:
        return None, None
    hslug = re.sub(r"[^A-Za-z0-9]+", "_", hero).strip("_") or "hero"
    if kind == "portraits":
        rel = f"assets/portraits/{hslug}"
    else:
        path = urllib.parse.unquote(urllib.parse.urlparse(url).path)
        stem = posixpath.splitext(posixpath.basename(path))[0]
        stem = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_") or "icon"
        tag = hashlib.md5(url.encode("utf-8")).hexdigest()[:8]
        rel = f"assets/skills/{hslug}/{stem}_{tag}"
    return rel, os.path.join(SITE_ROOT, *rel.split("/"))


def find_asset(base, dest_base):
    for ext in ASSET_EXTS:
        dest = dest_base + ext
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            return base + ext, dest
    return None, None


def download_asset(url, kind, hero):
    base, dest_base = asset_rel(url, kind, hero)
    if not base:
        return
    if find_asset(base, dest_base)[0]:
        return
    os.makedirs(os.path.dirname(dest_base), exist_ok=True)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"})
    tmp = dest_base + ".part"
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
            if data:
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, dest_base + sniff_ext(data))
                return
        except Exception:  # noqa: BLE001
            pass
    try:
        os.remove(tmp)
    except OSError:
        pass
    ASSET_FAILS.append(f"!! {hero}: не скачалась картинка {url}")


def prefetch_assets():
    jobs = {}
    for hero in META:
        url = PORT.get(hero)
        if url:
            jobs[(url, "portraits", hero)] = 1
        for data in (ICONS.get(hero) or {}).values():
            url = data.get("image")
            if url:
                jobs[(url, "skills", hero)] = 1
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(lambda job: download_asset(*job), jobs))
    print(f"Картинок обработано: {len(jobs)}")


def local_asset(url, kind, hero):
    base, dest_base = asset_rel(url, kind, hero)
    if not base:
        return None
    rel, _ = find_asset(base, dest_base)
    return rel


def build_skill(hero, s, ru_skill):
    heading = s["heading"]
    desc_en, scale = describe_desc(s.get("description", ""))
    cd = num_list(s.get("cooldown", ""))
    mana = num_list(s.get("mana", ""))
    duration = num_list(s.get("duration", ""))
    # if no duration param, try "duration" from level lines? skip.
    l_label, l_values, extra = None, [], []
    for key in ("level_scaling", "ult_level_scaling"):
        lab, vals, extra_lines = parse_level_scaling(s.get(key, ""))
        extra.extend(extra_lines)
        if l_label is None and vals:
            l_label, l_values = lab, vals
    extra.extend(clean_lines(s.get("properties", "")))
    notes = clean_lines(s.get("notes", ""))
    formula = ""
    if s.get("formula"):
        formula = clean(s["formula"])

    sk = {
        "heading": heading,
        "name": s.get("name", ""),
        "effects": s.get("effects", []),
        "terms": s.get("terms", []),
        "icon": local_asset((ICONS.get(hero) or {}).get(heading, {}).get("image"), "skills", hero),
        "cd": cd,
        "mana": mana,
        "duration": duration,
        "base": None, "pa": None, "ma": None, "hp": None, "td": None, "dmg": None,
    }
    if scale:
        sk["base"] = scale.get("base")
        sk["pa"] = scale.get("total-pa")
        sk["ma"] = scale.get("total-mp") or scale.get("total-ma")
        sk["hp"] = scale.get("total-hp")
        sk["td"] = scale.get("total-td") or scale.get("total")
        sk["dmg"] = DMG_RU.get(scale.get("type", ""))
    if l_values:
        sk["level"] = l_values
        sk["level_label"] = l_label
    if extra:
        sk["extra"] = extra
        sk["extra_ru"] = [tr_ru(x) for x in extra]
    if formula:
        sk["formula"] = formula
        sk["formula_ru"] = tr_ru(formula)
    if notes:
        sk["notes"] = notes
        sk["notes_ru"] = [tr_ru(n) for n in notes]
    if desc_en:
        sk["desc_en"] = desc_en
        ru_d = TRANS.get(desc_en)
        if ru_d and ru_d != desc_en:
            sk["desc_ru"] = ru_d

    # русский текст для новичков (по заголовку навыка)
    beginner = None
    if ru_skill and isinstance(ru_skill, dict):
        beginner = ru_skill.get(heading)
        if beginner is None:
            kind_map = {"Passive": "passive", "Skill 1": "skill1", "Skill 2": "skill2",
                        "Skill 3": "skill3", "Skill 4": "skill4", "Ultimate": "ultimate"}
            beginner = ru_skill.get(kind_map.get(heading, ""))
    if beginner:
        sk["beginner"] = beginner
    return sk


def build():
    prefetch_assets()
    heroes_out = []
    report = []
    for hero in sorted(META.keys()):
        m = META[hero]
        if (m.get("release_date") or "").strip().upper() == "TBA":
            report.append(f"-- {hero}: дата выхода неизвестна (TBA), пропущен")
            continue
        ru = RU_ALL.get(hero, {})
        if not ru:
            report.append(f"!! {hero}: нет русских данных")
        skills = []
        for s in ABIL.get(hero, []):
            ru_skill = ru.get("skills") if ru else None
            skills.append(build_skill(hero, s, ru_skill))
            if not skills[-1].get("beginner"):
                report.append(f"?? {hero} [{s['heading']}]: нет текста для новичков")
        if not skills:
            report.append(f"!! {hero}: нет навыков вообще")
        h = {
            "id": hero,
            "name_en": hero,
            "name_ru": ru.get("name") or hero,
            "title": m.get("title", ""),
            "year": m.get("release_year", "") or m.get("release_date", ""),
            "role": [m.get("role1", ""), m.get("role2", "")],
            "lane": [m.get("lane1", ""), m.get("lane2", "")],
            "specialty": [m.get("specialty1", ""), m.get("specialty2", "")],
            "resource": m.get("resource", ""),
            "dmg_type": m.get("dmg_type", ""),
            "atk_type": m.get("atk_type", ""),
            "rating": m.get("ratings", {}),
            "stats": m.get("stats", {}),
            "portrait": local_asset(PORT.get(hero), "portraits", hero),
            "desc_en": clean(m.get("description", "")),
            "desc_ru": tr_ru(clean(m.get("description", ""))),
            "skills": skills,
        }
        for f in ("role", "lane", "specialty"):
            h[f] = [v for v in h[f] if v]
        heroes_out.append(h)

    heroes_out.sort(key=lambda x: x["name_en"])
    payload = {
        "generated": datetime.date.today().isoformat(),
        "count": len(heroes_out),
        "source": "https://mobile-legends.fandom.com",
        "heroes": heroes_out,
    }
    js = "/* Auto-generated by build_site.py — do not edit manually. */\n"
    js += "window.MLBB_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    with open(os.path.join(SITE_DATA, "heroes.js"), "w", encoding="utf-8") as f:
        f.write(js)
    report.extend(ASSET_FAILS)
    with open(os.path.join(BASE, "report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) if report else "Все ок.\n")
    print(f"Героев собрано: {len(heroes_out)}")
    print(f"Файл: {os.path.join(SITE_DATA, 'heroes.js')} ({os.path.getsize(os.path.join(SITE_DATA, 'heroes.js')) / 1024:.0f} КБ)")
    print("Отчёт (проблемы):")
    print("\n".join(report[:60]) if report else "  нет проблем")


if __name__ == "__main__":
    build()
