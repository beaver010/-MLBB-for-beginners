# -*- coding: utf-8 -*-
"""Общий модуль очистки вики-текста MLBB для скрапера и сборщика."""
import html
import re

_SCALE_RE = re.compile(r"\{\{[Ss]?scale\|([^{}]*)\}\}", re.I)
_SL_RE = re.compile(r"\{\{[Ss][Ll]\|([^{}]*)\}\}")


def _fmt_num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s or "0"


def _sl_one(spec):
    """'325 to 500 6' -> '325 / 360 / 395 / 430 / 465 / 500' (как Module:SL)."""
    m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s+to\s+([0-9]+(?:\.[0-9]+)?)\s+([0-9]+)\s*$", spec)
    if not m:
        return None
    a, b, n = float(m.group(1)), float(m.group(2)), int(m.group(3))
    if n <= 1:
        return _fmt_num(a)
    step = (b - a) / (n - 1)
    return " / ".join(_fmt_num(a + step * i) for i in range(n))


def _sl_repl(m):
    vals = []
    for part in m.group(1).split("|"):
        part = part.strip()
        if not part or "=" in part:
            continue
        one = _sl_one(part)
        vals.append(one if one is not None else part)
    return " / ".join(v for v in vals if v)


def _math_clean(inner):
    s = inner.replace("\\rm{", "{").replace("\\operatorname{", "{")
    s = re.sub(r"\\bigl\[|\\bigr\]|\\bigl|\\bigr", "", s)
    s = re.sub(r"\\times", "×", s)
    s = s.replace("\\ ", " ")
    return s.strip()


def _scale_repl(m):
    d = {}
    for pair in m.group(1).split("|"):
        pair = pair.strip()
        if "=" in pair:
            k, v = pair.split("=", 1)
            d[k.strip().lower()] = v.strip()
        elif pair:
            d.setdefault("type", pair)
    parts = []
    if d.get("base"):
        parts.append(d["base"].replace("-", "–"))
    for key, label in (("total-pa", "физ. атаки"), ("total-mp", "маг. силы"), ("total-hp", "макс. HP")):
        if key in d:
            parts.append(f"+{d[key]}% {label}")
    t = d.get("type", "")
    dmg = {"pd": "физ. урон", "md": "маг. урон", "td": "истинный урон",
           "hp": "лечение", "shield": "щит"}.get(t)
    if parts:
        s = " ".join(parts)
        return f"({s}{', ' + dmg if dmg else ''})"
    return ""


def _tpl_repl(m):
    args = [a.strip() for a in m.group(1).split("|") if a.strip()]
    if len(args) <= 1:
        return ""
    rest = args[1:]
    if len(rest) == 1:
        return rest[0]
    return max(rest, key=len)  # самый длинный аргумент — обычно текст


def clean_wiki_text(text):
    """Убирает шаблоны/ссылки/ref из текста для чтения человеком."""
    if not text:
        return ""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<nowiki>.*?</nowiki>", "", text, flags=re.S)
    text = re.sub(r"<sup>.*?</sup>", "", text, flags=re.S)
    text = re.sub(r"<sub>.*?</sub>", "", text, flags=re.S)
    text = re.sub(r"<br\s*/?>", " | ", text, flags=re.I)
    text = re.sub(r"<math[^>]*>.*?</math>", lambda mm: "[" + _math_clean(mm.group(0)[6:-7]) + "]", text, flags=re.S)
    text = re.sub(r"</?(?:span|font|small|big|b|i|u|s|center|div)[^>]*>", "", text, flags=re.I)
    text = _SCALE_RE.sub(_scale_repl, text)
    text = re.sub(r"\{\{[Ss]?scale\|([^{}]*)\}\}", "", text, flags=re.I)  # страховка
    text = _SL_RE.sub(_sl_repl, text)
    text = re.sub(r"\{\{AVC1\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", text)
    text = re.sub(r"\{\{ai\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", text)
    text = re.sub(r"\{\{Ability\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", text)
    text = re.sub(r"\{\{([^{}]*)\}\}", _tpl_repl, text)
    text = re.sub(r"\[\[([^|\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^|\]]+)\|([^\]]+)\]\]", r"\2", text)
    text = re.sub(r"\[(https?://[^\]\s]+)\s*([^\]]*)\]", r"\2", text)
    text = re.sub(r"'''(.*?)'''", r"\1", text)
    text = re.sub(r"''(.*?)''", r"\1", text)
    text = text.replace("&ndash;", "–").replace("&mdash;", "—").replace("&times;", "×")
    text = text.replace("&nash;", "–").replace("&#8230;", "…").replace("&amp;", "&").replace("&#39;", "'")
    text = html.unescape(text)
    text = re.sub(r"&(?=[\s.,;:!?)])", "", text)
    text = text.replace("{{", "").replace("}}", "")
    text = re.sub(r"[{}]", "", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"(\s*\|\s*){2,}", " | ", text)
    text = re.sub(r"^\s*\|\s*|\s*\|\s*$", "", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()
