# -*- coding: utf-8 -*-
"""Проверка: иконки навыков из рендеренного HTML."""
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


h = api({"action": "parse", "page": "Layla", "prop": "text"})["parse"]["text"]
# найдём секцию Abilities в HTML
i = h.find('id="Abilities"')
if i == -1:
    i = h.find("Abilities")
print("Abilities в HTML на позиции", i)
seg = h[i:i + 600]
print(seg[:600])
# поищем img внутри сегмента с heading Skill 1
for head in ("Passive", "Skill_1", "Skill 1"):
    m = re.search(r'id="([^"]*Skill[^"]*)"|>Skill [12]<', h)
print("\nimgs в начале секции Abilities:")
for m in re.finditer(r'<img[^>]+src="([^"]+)"[^>]*>', h[i:i + 3000])[:0] or re.finditer(r'<img[^>]+src="([^"]+)"[^>]*>', h[i:i + 3000]):
    print("  ", m.group(1)[:110])
