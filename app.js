/* ============ MLBB Skills — логика приложения ============ */
"use strict";

/* ---------- Словари русских названий ---------- */
const RU = {
  role: {
    Tank: "Танк", Fighter: "Боец", Assassin: "Убийца", Mage: "Маг",
    Marksman: "Стрелок", Support: "Поддержка", "Ally/Tank": "Танк",
  },
  lane: {
    "EXP Lane": "Эксп-линия (EXP)", "Gold Lane": "Голд-линия (Gold)",
    "Mid Lane": "Мид", "Jungle": "Джунгли", "Roam": "Роумер", "Roaming": "Роумер",
    "EXP": "Эксп-линия", "Gold": "Голд-линия",
  },
  resource: {
    Mana: "Мана", Energy: "Энергия", Rage: "Ярость", None: "Без ресурса",
  },
  dmg: {
    Physical: "Физ. урон", Magic: "Маг. урон", True: "Истинный урон",
    Mixed: "Смешанный урон", Phyiscal: "Физ. урон",
    physical: "физ. урон", magic: "маг. урон", true: "истинный урон",
  },
  atk: { Melee: "Ближний бой", Ranged: "Дальний бой", Hybrid: "Гибридный" },
  specialty: {
    Finisher: "Финишер", Damage: "Урон", Mobility: "Мобильность",
    "Crowd Control": "Контроль", Heals: "Лечение", Support: "Поддержка",
    Burst: "Всплеск урона", Regen: "Регенерация", Tank: "Танк",
    Siege: "Осада", Chase: "Преследование", Guard: "Защита", Reap: "Добивание",
    Poke: "Пок", Charge: "Натиск", Initiator: "Инициатор", Control: "Контроль",
    "Magic Damage": "Маг. урон", Push: "Давление", "Mixed Damage": "Смешанный урон",
  },
  effect: {
    Burst: "Ударный урон", AoE: "По области", Buff: "Усиление",
    Slowed: "Замедление", Heal: "Лечение", Shield: "Щит",
    Mobility: "Мобильность", CC: "Контроль", Dash: "Рывок",
    Blink: "Телепорт", Stealth: "Невидимость", Sustain: "Выживаемость",
    Damage: "Урон", Debuff: "Ослабление", Dodge: "Уклонение",
    Revive: "Возрождение", Morph: "Превращение", Summon: "Призыв",
    "Team Buff": "Командное усиление", "Reduce Damage Taken": "Снижение входящего урона",
    "True Damage": "Истинный урон", "Crit Damage": "Крит. урон",
    Purify: "Очищение", Fear: "Страх", Taunt: "Провокация",
    "Suppressed": "Подавление", Flying: "Полёт", "Skill Effect": "Эффект навыка",
    Crowd: "Контроль", "Attack Speed": "Скорость атаки", Slow: "Замедление",
    "Multi-hit": "Несколько ударов", Split: "Разделение", Hook: "Захват",
    Trap: "Ловушка", Stun: "Оглушение", Knockup: "Подброс",
    "Pull/Push": "Тяга/Толчок", "Slow Vulnerability": "Уязвимость к замедлению",
  },
  term: {
    "Physical Damage Skill": "Физ. урон", "Magic Damage Skill": "Маг. урон",
    "True Damage Skill": "Истинный урон", "Crit Damage": "Крит. урон",
    "Movement Speed": "Скорость передвижения", "Physical Basic Attack": "Физ. авт. атака",
    "Magic Basic Attack": "Маг. авт. атака", "Heal": "Лечение", "Shield": "Щит",
    "Physical Lifesteal": "Физ. вампиризм", "Magic Lifesteal": "Маг. вампиризм",
    "Attack Speed": "Скорость атаки", "Basic Attack Enhance": "Усиление авт. атаки",
    "Physical Penetration": "Физ. пробитие", "Magic Penetration": "Маг. пробитие",
  },
  skillKind: {
    passive: "Пассивный навык", skill1: "Навык 1", skill2: "Навык 2",
    skill3: "Навык 3", skill4: "Навык 4", skill5: "Навык 5",
    ultimate: "Ультимейт", ultimate1: "Ультимейт I", ultimate2: "Ультимейт II",
    combo12: "Комбо 1 + 2", combo21: "Комбо 2 + 1",
    buff: "Командный бонус", special: "Особый навык", other: "Особый навык",
  },
  stat: {
    durability: "Выносливость", offense: "Атака", control_effect: "Контроль", difficulty: "Сложность",
  },
};

const norm = s => (s || "").toString().toLowerCase().trim();
const tr = (dict, key, fallback) => (dict && dict[key]) || fallback || key || "";

function trArr(arr, dict, fallback = "") {
  return (arr || []).map(v => v ? tr(dict, v, v) : null).filter(Boolean);
}

/* Единый словарь эффектов/терминов навыков (ключи в нижнем регистре) */
const FX = {
  burst: "Ударный урон", aoe: "По области", buff: "Усиление", slowed: "Замедление",
  slow: "Замедление", heal: "Лечение", "healing effect": "Лечение", shield: "Щит",
  mobility: "Мобильность", cc: "Контроль", dash: "Рывок", blink: "Телепорт",
  stealth: "Невидимость", sustain: "Выживаемость", damage: "Урон", debuff: "Ослабление",
  dodge: "Уклонение", revive: "Возрождение", morph: "Превращение", summon: "Призыв",
  "team buff": "Командное усиление", "reduce damage taken": "Снижение входящего урона",
  "true damage": "Истинный урон", "crit damage": "Крит. урон", purify: "Очищение",
  fear: "Страх", taunt: "Провокация", suppressed: "Подавление", suppression: "Подавление",
  flying: "Полёт", "skill effect": "Эффект навыка", crowd: "Контроль",
  "attack speed": "Скорость атаки", "atk speed": "Скорость атаки",
  "multi-hit": "Несколько ударов", split: "Разделение", hook: "Захват", trap: "Ловушка",
  stun: "Оглушение", stunn: "Оглушение", knockup: "Подброс", knockback: "Отброс",
  "pull/push": "Тяга/Толчок", "slow vulnerability": "Уязвимость к замедлению",
  conceal: "Скрытие", "speed up": "Ускорение", "damage reduction": "Снижение урона",
  "max hp": "По макс. HP", lifesteal: "Вампиризм", "spell vamp": "Маг. вампиризм",
  regen: "Регенерация", "slow immunity": "Иммунитет к замедлению",
  invincibility: "Неуязвимость", invulnerability: "Неуязвимость",
  "true damage skill": "Истинный урон", "physical damage skill": "Физ. урон",
  "magic damage skill": "Маг. урон", "physical skill": "Физ. урон",
  "magic skill": "Маг. урон", "physical basic attack": "Физ. авт. атака",
  "magic basic attack": "Маг. авт. атака", "movement speed": "Скорость передвижения",
  "lost hp": "Потерянное HP", restrain: "Удержание", displacement: "Смещение",
  "exceptional status": "Особый статус", damageincrease: "Усиление урона",
  "basic attack enhance": "Усиление авт. атаки", explosion: "Взрыв",
  "physical damage": "Физ. урон", "magic damage": "Маг. урон", penetrating: "Пробитие",
  "physical penetration": "Физ. пробитие", "magic penetration": "Маг. пробитие",
  impulse: "Импульс", "atk effects": "Эффекты атаки", crowdcontrol: "Контроль",
  stun_like: "Оглушение", morale: "Мораль", berserk: "Берсерк", counter: "Контрудар",
  chain: "Связь", piercing: "Пробитие", glide: "Парение", frenzy: "Ярость",
  "attack speed buff": "Ускорение атаки", incineration: "Сжигание", poison: "Яд",
  burn: "Горение", "hp regen": "Регенерация HP", "mana regen": "Регенерация маны",
  "true damage per second": "Истинный урон", summoner: "Призыв",
  "crit rate": "Шанс крита", heal_boost: "Усиление лечения", bait: "Приманка",
  camouflage: "Скрытие", "bonus damage": "Доп. урон", damage_taken: "Входящий урон",
  "damage over time": "Урон со временем", dot: "Урон со временем",
  "bleed": "Кровотечение", "attack speed reduction": "Замедление атаки",
  "movement speed reduction": "Замедление", recovers: "Восстановление",
  "recover hp": "Восстановление HP", hp: "Здоровье", mana: "Мана", energy: "Энергия",
  rage: "Ярость", "no effect": "Без эффекта", "slow effect": "Замедление",
  bump: "Столкновение", "morphing": "Превращение", "attack speed steal": "Кража скорости атаки",
  "extra damage": "Доп. урон", "magic power": "Маг. сила", "physical attack": "Физ. атака",
  "double hit": "Двойной удар", splash: "Всплеск",
  charge: "Заряд", "death immune": "Иммунитет к смерти", teleport: "Телепорт",
  "remove cc": "Снятие контроля", invincible: "Неуязвимость", attach: "Прикрепление",
  "reduce dmg": "Снижение урона", "cc immune": "Иммунитет к контролю",
};

function fxRu(v) { return FX[norm(v)] || (v ? v : ""); }
function fxRuArr(arr) { return trArr(arr, FX); }

/* Подписи строк «урон по уровням» */
const LEVEL_LABEL = {
  "Base Damage": "Базовый урон", "Base Damage (Passive)": "Базовый урон (пассивка)",
  "Base Damage, Extra Damage": "Базовый и доп. урон",
  "Base Shield": "Базовый щит", "Basic Shield": "Базовый щит",
  "Base Shield, | Magic Damage": "Базовый щит, маг. урон",
  "Basic Heal": "Базовое лечение", "Basic Attack Damage": "Урон обычной атаки",
  "Extra Damage": "Доп. урон", "Extra Defense": "Доп. защита", "Extra HP": "Доп. HP",
  "Extra Attack Speed": "Доп. скорость атаки",
  "Extra Hybrid Defense": "Доп. гибридная защита",
  "Extra Hybrid Defense Per Level": "Доп. гибридная защита за уровень",
  "Minimum Damage": "Минимальный урон", "First Damage": "Первый урон",
  "Duration": "Длительность", "Shield": "Щит",
  "Gain Shield": "Получаемый щит", "Shield Bonus": "Бонус к щиту",
  "Movement Speed Bonus": "Бонус к скорости",
  "Attack Speed Bonus": "Бонус к скорости атаки",
  "Attack Speed Boost": "Прибавка к скорости атаки",
  "Attack Bonus": "Бонус к атаке", "Physical Bonus": "Бонус к физ. атаке",
  "Damage Increase": "Прирост урона", "Defense Increase": "Прирост защиты",
  "Attribute Increase": "Прирост характеристик", "HP Increase": "Прирост HP",
  "EXP Increase": "Прирост опыта",
  "Attributes Inherit": "Наследуемые характеристики",
  "Attributes Inherited": "Наследуемые характеристики",
  "Crit Chance": "Шанс крита", "Critical Chance": "Шанс крита",
  "Damage by Tap": "Урон за нажатие",
  "Damage dealt based on enemy's Max HP": "Урон от макс. HP врага",
  "Decay Ratio": "Коэффициент затухания", "CD Rate": "Скорость перезарядки",
  "Cooldown Reduction": "Сокращение перезарядки",
  "Cooldown (Enhanced)": "Перезарядка (усиленная)",
  "Energy Regen": "Регенерация энергии", "HP Regen": "Регенерация HP",
  "Gun Energy Cost": "Затраты энергии пушки",
  "Cannon Energy Cost": "Затраты энергии пушки",
  "Cards": "Карты", "Oil Damage": "Урон маслом",
  "Path Damage": "Урон по пути",
  "Path Damage, Airborne Damage": "Урон по пути и в воздухе",
  "Physcial Attack": "Физ. атака", "Magic Damage": "Маг. урон",
  "True Damage": "Истинный урон", "Slow Effect": "Замедление",
  "Shadow Damage": "Урон тени", "Fissure Damage": "Урон трещины",
  "Elbow Damage": "Урон локтем", "Jab Damage": "Урон укола",
  "Smash Damage": "Урон удара", "Sustained Damage": "Урон в секунду",
  "Signal Arrow Damge": "Урон сигнальной стрелы",
  "Physical Defense Reduction": "Снижение физ. защиты",
  "Hybrid Defense Reduction (approx.)": "Снижение гибридной защиты (примерно)",
  "Skill Range (Patch Notes 1.9.32)": "Радиус навыка (патч 1.9.32)",
  "[Base] Basic Attack Damage": "Урон обычной атаки (базовый)",
  "[Base] Connection Damage": "Урон связи (базовый)",
  "Attached Regen": "Регенерация при прикреплении",
  "Slash Damage": "Урон рубящего удара",
};
function levelLabelRu(s) {
  const t = String(s || "").replace(/^[*'\s]+/, "").trim();
  return LEVEL_LABEL[t] || t;
}

function resRu(v) {
  const s = norm(v);
  if (!s) return "";
  if (/rage/.test(s)) return "Ярость";
  if (/mana/.test(s)) return "Мана";
  if (/energy/.test(s)) return "Энергия";
  if (/none/.test(s)) return "Без ресурса";
  return v;
}
function laneRu(v) {
  const s = norm(v);
  if (!s) return "";
  if (/roam/.test(s)) return "Роумер";
  if (/jung/.test(s)) return "Джунгли";
  if (/exp/.test(s)) return "Эксп-линия";
  if (/gold/.test(s)) return "Голд-линия";
  if (/mid/.test(s)) return "Мид";
  return v;
}

/* ---------- Состояние ---------- */
const state = {
  mode: localStorage.getItem("mlbb-mode") || "rookie",
  query: "",
  role: "",
  lane: "",
  diff: "",
  sort: "name",
};

const DATA = window.MLBB_DATA || { heroes: [] };
const byKey = {};
DATA.heroes.forEach(h => { byKey[h.id] = h; });

/* ---------- Дом ---------- */
const $ = id => document.getElementById(id);
const listView = $("viewList");
const heroView = $("viewHero");
const grid = $("heroGrid");
const gridStatus = $("gridStatus");
const effectsView = $("viewEffects");
const skinView = $("viewSkin");

/* ---------- Роутинг ---------- */
function parseHash() {
  const m = location.hash.match(/^#\/hero\/([^/]+)$/);
  return m ? m[1] : null;
}

/* ---------- Режим ---------- */
function setMode(mode, persist = true) {
  state.mode = mode;
  if (persist) { try { localStorage.setItem("mlbb-mode", mode); } catch (e) {} }
  document.querySelectorAll(".mode-btn").forEach(b => b.classList.toggle("active", b.dataset.mode === mode));
  if (parseHash()) { renderHero(); }
  updateHint();
}
function updateHint() {
  const isRookie = state.mode === "rookie";
  $("listHint").innerHTML = isRookie
    ? 'Режим <b id="hintModeName">Новичок</b>: навыки описаны простыми словами, без цифр.'
    : 'Режим <b id="hintModeName">Профи (цифры)</b>: точные цифры — урон по уровням, КД, мана, формулы, примечания.';
}

/* ---------- Список героев ---------- */
function buildFilters() {
  const roles = [...new Set(DATA.heroes.flatMap(h => h.role || []))].filter(Boolean).sort();
  const lanes = [...new Set(DATA.heroes.flatMap(h => h.lane || []))].filter(Boolean).sort();
  $("roleFilter").innerHTML = '<option value="">Все роли</option>' +
    roles.map(r => `<option value="${r}">${tr(RU.role, r, r)}</option>`).join("");
  $("laneFilter").innerHTML = '<option value="">Все линии</option>' +
    lanes.map(l => `<option value="${l}">${laneRu(l)}</option>`).join("");
}

function heroMatches(h) {
  const q = norm(state.query);
  if (q) {
    const hay = norm([h.name_ru, h.name_en, h.title, (h.role || []).join(" "), (h.lane || []).join(" "), (h.specialty || []).join(" ")].join(" "));
    if (!hay.includes(q)) return false;
  }
  if (state.role && !(h.role || []).includes(state.role)) return false;
  if (state.lane && !(h.lane || []).includes(state.lane)) return false;
  if (state.diff) {
    const d = +(h.rating?.difficulty || 0);
    if (state.diff === "1" && (d < 1 || d > 4)) return false;
    if (state.diff === "2" && (d < 5 || d > 7)) return false;
    if (state.diff === "3" && (d < 8 || d > 10)) return false;
  }
  return true;
}

function diffPct(d) { return Math.max(0, Math.min(100, (d / 10) * 100)); }

function cardHTML(h) {
  const roleEn = (h.role && h.role[0]) || "";
  const laneFirst = (h.lane && h.lane[0]) || "";
  const d = +(h.rating?.difficulty || 0);
  const img = h.portrait
    ? `<img class="portrait" src="${h.portrait}" alt="${h.name_ru}" loading="lazy" onerror="this.outerHTML=fallbackPortrait('${esc(h.name_ru)}')">`
    : fallbackPortrait(h.name_ru, "", true);
  return `
  <div class="hero-card" onclick="openHero('${jsArg(h.id)}')" title="${esc(h.name_en)} — ${esc(tr(RU.role, roleEn, roleEn))}">
    <div class="portrait-wrap">
      ${roleEn ? `<span class="role-badge">${esc(tr(RU.role, roleEn, roleEn))}</span>` : ""}
      ${img}
      <div class="diff-bar"><i style="width:${diffPct(d)}%"></i></div>
    </div>
    <div class="card-info">
      <h3>${esc(h.name_ru || h.name_en)}</h3>
      <div class="en">${esc(h.name_en)}${h.title ? " • " + esc(h.title) : ""}</div>
      <div class="lane">${laneFirst ? esc(laneRu(laneFirst)) : ""}</div>
    </div>
  </div>`;
}

function fallbackPortrait(name, cls = "", fullSize = false) {
  const initial = esc((name || "?").trim().charAt(0).toUpperCase());
  return `<span class="portrait-fallback${fullSize ? "" : ""}" style="${fullSize ? "width:100%;height:100%;" : ""}">${initial || "?"}</span>`;
}

function renderGrid() {
  const heroes = DATA.heroes.filter(heroMatches);
  const byName = (h) => norm(h.name_ru || h.name_en || "") + " " + norm(h.name_en);
  heroes.sort((a, b) => {
    if (state.sort === "year") {
      const d = ((a.year || 0) - (b.year || 0));
      return d !== 0 ? d : byName(a).localeCompare(byName(b));
    }
    if (state.sort === "diff") {
      const d = ((a.rating?.difficulty || 0) - (b.rating?.difficulty || 0));
      return d !== 0 ? d : byName(a).localeCompare(byName(b));
    }
    return byName(a).localeCompare(byName(b), "ru");
  });
  grid.innerHTML = heroes.map(cardHTML).join("");
  gridStatus.textContent = heroes.length
    ? `Показано героев: ${heroes.length}`
    : "Никого не найдено. Попробуйте изменить запрос или фильтры.";
}

/* ---------- Страница героя ---------- */
function openHero(id) {
  location.hash = "#/hero/" + encodeURIComponent(id);
}
function viewList() {
  setTabUI("skills");
  if (location.hash) { history.pushState(null, "", "#"); }
  listView.classList.remove("hidden");
  heroView.classList.add("hidden");
  effectsView.classList.add("hidden");
  skinView.classList.add("hidden");
  window.scrollTo({ top: 0 });
}

function setTabUI(tab) {
  document.querySelectorAll("#mainTabs .main-tab").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
  try { localStorage.setItem("mlbb-tab", tab); } catch (e) {}
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/* Безопасная строка для inline-обработчика в одинарных кавычках */
function jsArg(s) {
  return String(s ?? "").replace(/\\/g, "\\\\").replace(/'/g, "\\'");
}

const KIND_FROM_HEADING = {
  "Passive": "passive", "passive": "passive",
  "Skill 1": "skill1", "Skill 2": "skill2", "Skill 3": "skill3", "Skill 4": "skill4",
  "Ultimate": "ultimate", "Ultimate 1": "ultimate1", "Ultimate 2": "ultimate2",
  "1st + 2nd Combo Skill": "combo12", "2nd + 1st Combo Skill": "combo21",
  "BUFF": "buff", "Special": "special", "Other": "other",
};

function renderHero() {
  const id = decodeURIComponent(parseHash() || "");
  const h = byKey[id];
  if (!h) { viewList(); return; }
  listView.classList.add("hidden");
  heroView.classList.remove("hidden");
  $("heroDetail").innerHTML = heroHTML(h);
  window.scrollTo({ top: 0 });
}

function heroHTML(h) {
  const isRookie = state.mode === "rookie";
  const r = h.rating || {};
  const roleRu = trArr(h.role, RU.role).join(" / ");
  const laneRuStr = (h.lane || []).map(laneRu).filter(Boolean).join(" / ");
  const specRu = trArr(h.specialty, RU.specialty, RU.specialty).join(" • ");
  const resourceRu = resRu(h.resource) || "—";
  const dmgRu = trArr([h.dmg_type], RU.dmg).join("") || "—";
  const atkRu = tr(RU.atk, h.atk_type, h.atk_type) || "—";

  const stats = [
    ["durability", r.durability], ["offense", r.offense],
    ["control_effect", r.control_effect], ["difficulty", r.difficulty],
  ].map(([k, v]) => v == null
    ? ""
    : `<div class="stat-row"><span>${RU.stat[k]}</span><span class="bar"><i class="${k}" style="width:${(v / 10) * 100}%"></i></span><span>${v}/10</span></div>`
  ).join("");

  const portImg = h.portrait
    ? `<img src="${h.portrait}" alt="${esc(h.name_ru)}" onerror="this.style.display='none';this.nextElementSibling.style.display='grid'"><span class="portrait-fallback" style="display:none">${esc((h.name_ru || "?").charAt(0))}</span>`
    : `<span class="portrait-fallback">${esc((h.name_ru || "?").charAt(0))}</span>`;

  const skills = (h.skills || []).map((s, i) => ({
    ...s,
    kind: KIND_FROM_HEADING[s.heading] || "skill" + (i + 1),
  }));

  const infoLines = [
    ["Роль", roleRu],
    ["Линия", laneRuStr],
    ["Специализация", specRu],
    ["Ресурс", resourceRu],
    ["Тип урона", dmgRu],
    ["Дальность", atkRu],
    ["Год", h.year],
  ].filter(([k, v]) => v).map(([k, v]) =>
    `<div class="info-line"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`).join("");

  /* базовая статистика (уровень 1 → 15) */
  const st = h.stats || {};
  const stRows = [
    ["HP", st.hp1, st.hp15],
    ["Мана", st.mana1, st.mana15],
    ["Физ. атака", st.physical_atk1, st.physical_atk15],
    ["Физ. защита", st.physical_def1, st.physical_def15],
    ["Маг. защита", st.magic_def1, st.magic_def15],
    ["Скорость", st.movement_spd, null],
    ["Ск. атаки", st.atk_spd1, st.atk_spd15],
  ].filter(([k, a]) => a != null).map(([k, a, b]) =>
    `<tr><td>${esc(k)}</td><td>${esc(a)}</td><td>${b != null ? esc(b) : "—"}</td></tr>`).join("");
  const statsTable = stRows
    ? `<div class="pro-block"><h4>Базовые характеристики (1 → 15 уровень)</h4><table class="stats-table">${stRows}</table></div>`
    : "";

  return `
  <div class="hero-detail">
    <aside class="hero-side">
      <div class="big-portrait">${portImg}</div>
      <div class="side-body">
        <h2>${esc(h.name_ru || h.name_en)}</h2>
        <div class="en-name">${esc(h.name_en)}${h.year ? ` • ${h.year} год` : ""}</div>
        ${h.title ? `<div class="title-line">«${esc(h.title)}»</div>` : ""}
        <div class="meta-chips">
          ${h.role ? h.role.map(rl => `<span class="meta-chip gold">${esc(tr(RU.role, rl, rl))}</span>`).join("") : ""}
        </div>
        <div class="info-block">${infoLines}</div>
        <div class="stats-bars">${stats}</div>
        ${!isRookie && statsTable ? statsTable : ""}
        ${h.desc_ru || h.desc_en ? `<div class="hero-desc">${esc(h.desc_ru || h.desc_en)}</div>` : ""}
      </div>
    </aside>

    <div class="hero-main">
      <div class="skills-title">
        <h3>Навыки героя ${esc(h.name_ru || h.name_en)}</h3>
        <span class="mode-tag ${isRookie ? "rookie" : "pro"}">${isRookie ? "🎈 простыми словами" : "⚔️ точные цифры"}</span>
      </div>
      ${skills.map((s, i) => skillHTML(s, i, isRookie)).join("")}
    </div>
  </div>`;
}

/* ---------- Навык ---------- */
function lvlPills(values) {
  if (!values || !values.length) return "";
  const items = values.map((v, i) => `<span class="lvl-pill"><i>ур.${i + 1}</i>${v}</span>`).join("");
  return `<div class="levels-list">${items}</div>`;
}

function numArr(raw) {
  if (!raw) return [];
  const parts = raw.split("/").map(s => s.trim()).filter(Boolean);
  const out = [];
  for (const p of parts) {
    if (/^\d/.test(p)) { out.push(p.match(/^[\d.,%+\- ]+/)[0].trim()); }
  }
  return out.length ? out : [];
}

function scaleHTML(s) {
  const parts = [];
  if (s.base) parts.push(`<span>${esc(s.base)}</span>`);
  if (s.pa) parts.push(`<span class="per">+${esc(s.pa)}% физ. атаки</span>`);
  if (s.ma) parts.push(`<span class="per">+${esc(s.ma)}% маг. силы</span>`);
  if (s.hp) parts.push(`<span class="per">+${esc(s.hp)}% макс. HP</span>`);
  if (s.td) parts.push(`<span class="per">+${esc(s.td)}%</span>`);
  if (s.dmg) parts.push(`<span class="per">(${esc(s.dmg)})</span>`);
  return parts.join(" ");
}

function skillHTML(s, idx, isRookie) {
  const kind = s.kind;
  const kindRu = tr(RU.skillKind, kind, kind);
  const effects = fxRuArr(s.effects).join(" • ");
  const icon = s.icon
    ? `<img src="${s.icon}" alt="" loading="lazy" onerror="this.parentNode.textContent='${esc((s.name || "?").charAt(0))}'">`
    : esc((s.name || "?").charAt(0));

  if (isRookie) {
    const begin = s.beginner || "";
    return `
    <div class="skill open">
      <div class="skill-head" onclick="this.parentNode.classList.toggle('open')">
        <div class="skill-icon">${icon}</div>
        <div class="skill-info">
          <div class="skill-kind">${kindRu}</div>
          <div class="skill-name">${esc(s.name || "Без названия")}</div>
          ${effects ? `<div class="skill-effects"><span class="effect-chip">${effects}</span></div>` : ""}
        </div>
        <span class="skill-arrow">▾</span>
      </div>
      <div class="skill-body">
        <div class="beginner-box">
          <div class="b-label">Что делает навык</div>
          <p>${begin || '<span class="no-data">Описание для новичков ещё в работе.</span>'}</p>
        </div>
      </div>
    </div>`;
  }

  /* ---- Режим профи ---- */
  const rows = [];
  if (s.cd && s.cd.length) {
    rows.push(`<div class="num-row"><span class="n-label">КД (перезарядка)</span><span class="n-val">${lvlPills(s.cd)}</span></div>`);
  }
  if (s.mana && s.mana.length) {
    rows.push(`<div class="num-row"><span class="n-label">Мана / энергия</span><span class="n-val">${lvlPills(s.mana)}</span></div>`);
  }
  if (s.base || s.pa || s.ma || s.hp || s.td) {
    rows.push(`<div class="num-row"><span class="n-label">Урон / эффект навыка</span><span class="n-val">${scaleHTML(s)}</span></div>`);
  }
  if (s.level && s.level.length) {
    rows.push(`<div class="num-row"><span class="n-label">Урон по уровням${s.level_label ? ` · ${esc(levelLabelRu(s.level_label))}` : ""}</span><span class="n-val">${lvlPills(s.level)}</span></div>`);
  }
  if (s.duration && s.duration.length) {
    rows.push(`<div class="num-row"><span class="n-label">Длительность</span><span class="n-val">${lvlPills(s.duration)}</span></div>`);
  }
  if (s.extra && s.extra.length) {
    const extra = (s.extra_ru || s.extra) || [];
    rows.push(`<div class="num-row"><span class="n-label">Доп. показатели</span><span class="n-val">${extra.map(x => `<span class="lvl-pill">${esc(x)}</span>`).join("")}</span></div>`);
  }

  const notes = s.notes_ru || s.notes || [];
  const blocks = [];
  if (s.formula) {
    blocks.push(`<div class="pro-block"><h4>Формула расчёта</h4><div class="formula-box">${esc(s.formula_ru || s.formula)}</div></div>`);
  }
  if (notes.length) {
    blocks.push(`<div class="pro-block"><h4>Примечания</h4><ul>${notes.map(n => `<li>${esc(n)}</li>`).join("")}</ul></div>`);
  }
  if (s.desc_en) {
    const ruText = s.desc_ru || s.desc_en;
    const showOrig = s.desc_ru && s.desc_ru !== s.desc_en;
    blocks.push(`<div class="pro-block"><h4>Полное описание (офиц. данные)</h4><div class="en-desc-box">`
      + `<div class="en-label">${s.desc_ru ? "Русский · машинный перевод" : "English · с вики MLBB"}</div>`
      + `${esc(ruText)}`
      + `${showOrig ? `<details class="en-orig"><summary>Оригинал (EN)</summary><p>${esc(s.desc_en)}</p></details>` : ""}`
      + `</div></div>`);
  }

  const numBlock = rows.length
    ? `<div class="num-row" style="margin-bottom:6px"><span class="n-label">Ключевые цифры</span><span></span></div>` + rows.join("")
    : '<span class="no-data">Числовые данные по этому навыку отсутствуют.</span>';

  return `
  <div class="skill open">
    <div class="skill-head" onclick="this.parentNode.classList.toggle('open')">
      <div class="skill-icon">${icon}</div>
      <div class="skill-info">
        <div class="skill-kind">${kindRu}</div>
        <div class="skill-name">${esc(s.name || "Без названия")}</div>
        ${effects ? `<div class="skill-effects"><span class="effect-chip">${effects}</span></div>` : ""}
      </div>
      <span class="skill-arrow">▾</span>
    </div>
    <div class="skill-body">
      <div class="pro-numbers">${numBlock}</div>
      ${blocks.join("")}
    </div>
  </div>`;
}

/* ---------- События ---------- */
$("searchInput").addEventListener("input", e => { state.query = e.target.value; renderGrid(); });
$("roleFilter").addEventListener("change", e => { state.role = e.target.value; renderGrid(); });
$("laneFilter").addEventListener("change", e => { state.lane = e.target.value; renderGrid(); });
$("diffFilter").addEventListener("change", e => { state.diff = e.target.value; renderGrid(); });
$("sortSelect").addEventListener("change", e => { state.sort = e.target.value; renderGrid(); });

window.addEventListener("hashchange", () => {
  const hm = location.hash.match(/^#\/skin\/(\d+)$/);
  if (hm) { showSkinDetail(+hm[1]); return; }
  if (parseHash()) renderHero(); else viewList();
});

/* ---------- Запуск ---------- */
(function init() {
  document.title = `MLBB Skills — ${DATA.heroes.length} героев · Энциклопедия навыков Mobile Legends`;
  $("heroCount").innerHTML = `<b>${DATA.heroes.length}</b> героев`;
  $("genDate").textContent = DATA.generated || "";
  buildFilters();
  setMode(state.mode, false);
  if (parseHash()) renderHero(); else renderGrid();
})();

/* экспорт для inline-обработчиков */
window.setMode = setMode;
window.viewList = viewList;
window.openHero = openHero;
window.fallbackPortrait = fallbackPortrait;

/* ================ Вкладка «MLBB Эффекты» (скины) ================ */
const FDATA = window.MLBB_EFFECTS || { skins: [] };
const effState = { query: "", hero: "", type: "" };
const effGrid = $("fxGrid"), effStatus = $("fxStatus");

const SKIN_TYPE_RU = {
  Basic: "Базовый", Elite: "Элитный", Starlight: "Звёздный", Luckybox: "Лаки-бокс",
  Legend: "Легендарный", Special: "Особый", Epic: "Эпический", Collector: "Коллекторный",
  Limited: "Лимит.", Valentine: "Валентинка", Anniversary: "Юбилейный", Zodiac: "Зодиакальный",
  Squad: "Отрядный", Mythic: "Мифический", Champion: "Чемпионский", Atomic: "Атомный",
  Exorcists: "Экзорцисты", Aspirants: "Претенденты", KOF: "Король бойцов",
  Transformers: "Трансформеры", NARUTO: "Наруто", "Star Wars": "Звёздные войны",
};

function skinTypeRu(tag) {
  if (!tag) return "Скин";
  let t = String(tag).replace(/\.png$/i, "").replace(/\s*[Ss]kin [Tt]ag$/i, "")
    .replace(/[Ss]kin [Tt]ag/gi, "").replace(/\s*[Tt]ag$/i, "").replace(/MLBB × |MLBB x /gi, "").trim();
  if (!t) return "Скин";
  t = t.split(/[\s_-]+/).map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
  return SKIN_TYPE_RU[t] || t;
}

function heroRu(id) { const h = byKey[id]; return h ? h.name_ru : (id || ""); }

function fxImg(s, big) {
  const letter = esc((s.name_ru || s.name_en || "?").trim().charAt(0).toUpperCase());
  const img = s.img ? `<img class="${big ? "kb" : ""}" src="${s.img}" alt="${esc(s.name_ru || s.name_en)}" loading="lazy" onerror="this.remove()">` : "";
  return `<span class="skin-letter ${big ? "big" : ""}">${letter || "?"}</span>${img}`;
}

function skinCardHTML(s, idx) {
  const typeRu = skinTypeRu(s.type);
  return `<div class="skin-card" onclick="openSkin(${idx})" title="${esc(s.name_en)} — ${esc(heroRu(s.hero))}">
    <div class="skin-frame">
      ${typeRu ? `<span class="skin-tag">${esc(typeRu)}</span>` : ""}
      ${fxImg(s, false)}
    </div>
    <div class="skin-meta">
      <div class="skin-name">${esc(s.name_ru || s.name_en)}</div>
      <div class="skin-en">${esc(s.name_en)} · ${esc(heroRu(s.hero))}</div>
    </div>
  </div>`;
}

function fxMatches(s) {
  const q = norm(effState.query);
  const name = norm([s.name_ru, s.name_en, s.hero_ru || heroRu(s.hero)].join(" "));
  if (q && !name.includes(q)) return false;
  if (effState.hero && s.hero !== effState.hero) return false;
  if (effState.type && skinTypeRu(s.type) !== effState.type) return false;
  return true;
}

function renderEffects() {
  const list = FDATA.skins;
  const items = list.filter(fxMatches);
  items.sort((a, b) => (a.hero || "").localeCompare(b.hero || "") || norm(a.name_ru).localeCompare(norm(b.name_ru), "ru"));
  const fullIdx = new Map(list.map((x, i) => [x, i]));
  effGrid.innerHTML = items.map(x => skinCardHTML(x, fullIdx.get(x))).join("");
  effStatus.textContent = items.length ? `Найдено: ${items.length} из ${list.length}` : "Ничего не найдено. Измените запрос или фильтры.";
}

function buildFxFilters() {
  const heroes = [...new Set(FDATA.skins.map(s => s.hero).filter(Boolean))].sort();
  $("fxHeroFilter").innerHTML = '<option value="">Любой герой</option>' +
    heroes.map(h => `<option value="${h}">${esc(heroRu(h))}</option>`).join("");
  rebuildFxType();
}

function rebuildFxType() {
  const opts = ['<option value="">Любой тип</option>'];
  [...new Set(FDATA.skins.map(s => skinTypeRu(s.type)).filter(Boolean))].sort()
    .forEach(t => opts.push(`<option value="${esc(t)}">${esc(t)}</option>`));
  const sel = $("fxTypeFilter");
  sel.innerHTML = opts.join("");
  sel.value = effState.type;
}

function viewEffects() {
  setTabUI("effects");
  listView.classList.add("hidden");
  heroView.classList.add("hidden");
  skinView.classList.add("hidden");
  effectsView.classList.remove("hidden");
  buildFxFilters();
  if (location.hash.startsWith("#/eff")) { history.replaceState(null, "", "#"); }
  window.scrollTo({ top: 0 });
}

function setTab(tab) {
  if (tab === "effects") viewEffects(); else viewList();
}

function setEffTab() {
  rebuildFxType();
  renderEffects();
}

function openSkin(i) { location.hash = "#/skin/" + i; }

function showSkinDetail(idx) {
  const s = FDATA.skins[idx];
  if (!s) { viewEffects(); return; }
  setTabUI("effects");
  listView.classList.add("hidden");
  heroView.classList.add("hidden");
  effectsView.classList.add("hidden");
  skinView.classList.remove("hidden");
  const hero = heroRu(s.hero);
  const typeRu = skinTypeRu(s.type);
  const price = s.price && s.price !== "Basic Skin" ? esc(s.price) : "";
  $("skinDetail").innerHTML = `
  <div class="fx-detail">
    <div class="fx-preview"><div class="fx-canvas">
      ${s.img ? `<img class="kb" src="${s.img}" alt="${esc(s.name_ru || s.name_en)}" onerror="this.remove()">` : `<span class="skin-letter big">${esc((s.name_ru || s.name_en || "?").charAt(0))}</span>`}
      ${typeRu ? `<span class="skin-tag big-tag">${esc(typeRu)}</span>` : ""}
    </div>
    <div class="fx-side">
      <h2>${esc(s.name_ru || s.name_en)}</h2>
      <div class="en-name">${esc(s.name_en)}${hero ? ` · ${esc(hero)}` : ""}</div>
      <div class="meta-chips">
        ${hero ? `<span class="meta-chip gold">${esc(hero)}</span>` : ""}
        ${typeRu ? `<span class="meta-chip">${esc(typeRu)}</span>` : ""}
      </div>
      ${price ? `<div class="fx-price">${esc(price)}</div>` : ""}
      ${s.desc_ru ? `<div class="fx-desc">${esc(s.desc_ru)}</div>` : ""}
    </div>
  </div>`;
}

$("fxSearch").addEventListener("input", e => { effState.query = e.target.value; renderEffects(); });
$("fxHeroFilter").addEventListener("change", e => { effState.hero = e.target.value; renderEffects(); });
$("fxTypeFilter").addEventListener("change", e => { effState.type = e.target.value; renderEffects(); });

(function initFx() {
  $("skinCountTab").textContent = FDATA.skins.length;
  renderEffects();
  if ((function () { try { return localStorage.getItem("mlbb-tab"); } catch (e) { return null; } })() === "effects") viewEffects();
})();

window.setTab = setTab;
window.setEffTab = setEffTab;
window.viewEffects = viewEffects;
window.openSkin = openSkin;
window.showSkinDetail = showSkinDetail;
