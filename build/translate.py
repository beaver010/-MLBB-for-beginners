#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Переводит английские тексты проф-режима на русский. Результат:
out/translations.json  {en: ru}.

Бэкенды по очереди:
 1) Google Translate (пакетно, быстро) — пока не словит 429;
 2) MyMemory (по одному тексту за запрос) — если Гугл доступен.

Поддерживает докачку: уже переведённые строки не трогает.
"""
import json
import os
import random
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
SITE_ROOT = os.path.join(BASE, "..")
DATA_JS = os.path.join(SITE_ROOT, "data", "heroes.js")
TRANS_JSON = os.path.join(OUT, "translations.json")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120"}

BATCH = 8           # текстов на один запрос к гуглу
WORKERS = 3

_lock = threading.Lock()
_next_at = time.monotonic()
_QPS = 2.5          # общий лимит запросов в секунду


def pace():
    global _next_at
    with _lock:
        now = time.monotonic()
        wait = _next_at - now
        if wait > 0:
            time.sleep(wait)
        _next_at = max(now, _next_at) + 1.0 / _QPS


# ---------- Google ----------
def g_extract(data):
    per = []
    for item in data[0]:
        if isinstance(item, list):
            parts = [seg[0] for seg in item if isinstance(seg, list) and seg and isinstance(seg[0], str)]
            per.append("".join(parts))
        else:
            per.append(None)
    return per


def g_translate(qs, tries=3):
    url = ("https://translate.googleapis.com/translate_a/single"
           "?client=gtx&sl=en&tl=ru&dt=t&" +
           urllib.parse.urlencode([("q", q) for q in qs]))
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return g_extract(json.load(r))


def translate_google(qs):
    for attempt in range(4):
        pace()
        try:
            res = g_translate(qs)
            if len(res) >= len(qs):
                out = []
                for r in res[:len(qs)]:
                    if r and r.strip():
                        out.append(r.strip())
                    else:
                        out.append(None)
                if all(out):
                    return out, "google"
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3 + attempt * 4)
                continue
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.8)
    return None, "google_fail"


# ---------- MyMemory ----------
def mm_translate(text, tries=3):
    """Один текст через MyMemory (для длинных — порционно по предложениям)."""
    if len(text) <= 440:
        return mm_one(text, tries)
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks, cur = [], ""
    for s in sentences:
        if len(cur) + len(s) + 1 <= 400:
            cur = (cur + " " + s).strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)
    out = []
    for c in chunks:
        r = mm_one(c, tries)
        if r is None:
            return None
        out.append(r)
    return " ".join(out)


def mm_one(text, tries):
    url = "https://api.mymemory.translated.net/get?q=" + urllib.parse.quote(text) + "&langpair=en|ru"
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(tries):
        pace()
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.load(r)
            st = d.get("responseStatus")
            if st != 200:
                time.sleep(2 + attempt * 3)
                continue
            res = d.get("responseData", {}).get("translatedText")
            if res:
                res = res.replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")
                return res.strip()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3 + attempt * 4)
                continue
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1.0 + attempt)
    return None


def translate_mymemory(text):
    return mm_translate(text)


# ---------- общее ----------
def load_data():
    raw = open(DATA_JS, encoding="utf-8").read()
    js = raw[raw.index("{"):raw.rindex(";")]
    return json.loads(js)


def collect(heroes):
    texts = set()
    for h in heroes:
        if h.get("desc_en"):
            texts.add(h["desc_en"])
        for s in h["skills"]:
            for field in ("desc_en", "formula"):
                v = s.get(field)
                if v:
                    texts.add(v)
            for field in ("notes", "extra"):
                for v in s.get(field) or []:
                    if v:
                        texts.add(v)
    out = [t for t in texts if re.search(r"[A-Za-z]{2}", t) and len(t) >= 2]
    out.sort(key=len, reverse=True)
    return out


def save(done):
    tmp = TRANS_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(done, f, ensure_ascii=False)
    os.replace(tmp, TRANS_JSON)


def main():
    data = load_data()
    texts = collect(data["heroes"])
    print(f"unique texts: {len(texts)}", flush=True)
    done = {}
    if os.path.exists(TRANS_JSON):
        try:
            done = json.load(open(TRANS_JSON, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            done = {}
        print(f"resume: already {len(done)}", flush=True)
    todo = [t for t in texts if t not in done]
    start = len(done)
    print(f"to translate: {len(todo)}", flush=True)
    if not todo:
        print("nothing to translate")
        save(done)
        return

    # 1) основной проход — MyMemory (стабилен, не банит)
    for i, q in enumerate(todo, 1):
        ru = translate_mymemory(q)
        if ru:
            done[q] = ru
        if i % 40 == 0:
            save(done)
            print(f"mymemory progress {i}/{len(todo)} (total ru: {len(done)})", flush=True)
    save(done)

    # 2) добиваем неудавшиеся через пакетный Google
    rest = [q for q in todo if q not in done or not (done[q] and done[q].strip())]
    print(f"mymemory done: {len(done) - start} new, rest via Google: {len(rest)}", flush=True)
    if rest:
        batches = [rest[i:i + BATCH] for i in range(0, len(rest), BATCH)]

        def gwork(batch):
            return translate_google(batch)

        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            for batch, (res, _src) in zip(batches, ex.map(gwork, batches)):
                if res:
                    for q, ru in zip(batch, res):
                        if ru:
                            done[q] = ru
        save(done)

    still = [q for q in todo if q not in done or not (done[q] and done[q].strip())]
    print(f"done: {len(done)} translations, failed: {len(still)}", flush=True)
    if still:
        print("failed sample:", [s[:60] for s in still[:10]], flush=True)


if __name__ == "__main__":
    main()
