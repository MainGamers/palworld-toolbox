const ICONS = {
  overview: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>',
  breeding: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M9 3h6M10 3v5.2L5.6 18A3 3 0 0 0 8.3 22h7.4a3 3 0 0 0 2.7-4L14 8.2V3"/><path d="M8.5 14h7"/></svg>',
  paldex: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="8.2"/><circle cx="12" cy="12" r="2.4"/><path d="M12 3.8v3.2M12 17v3.2"/></svg>',
  items: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4.5 8.2 12 4.5l7.5 3.7v7.6L12 19.5 4.5 15.8V8.2Z"/><path d="M12 12.2 19.5 8.2M12 12.2 4.5 8.2M12 12.2V19.5"/></svg>',
  technology: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3v3M12 18v3M4.9 6.5l2.1 2.1M17 15.4l2.1 2.1M3 12h3M18 12h3M4.9 17.5 7 15.4M17 8.6l2.1-2.1"/><circle cx="12" cy="12" r="3.2"/></svg>',
  map: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M9 4.5 3.8 6.4A1 1 0 0 0 3 7.4v11.1a1 1 0 0 0 1.4.9L9 17.5l6 2 5.2-1.9a1 1 0 0 0 .8-1V5.5a1 1 0 0 0-1.4-.9L15 6.5 9 4.5Z"/><path d="M9 4.5v13M15 6.5v13"/></svg>',
  settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9c.3.6.9 1 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/></svg>',
};

const NAV_PAGES = ["overview", "paldex", "map", "breeding", "technology", "items", "settings"];
const ELEMENTS = ["Normal", "Fire", "Water", "Leaf", "Electricity", "Ice", "Earth", "Dark", "Dragon"];
const DEFAULT_MAP_LAYERS = { spawn: false, boss: true, travel: false, tower: true, minigame: false, relic: false, bounty: false };

const state = {
  page: "overview",
  strings: {},
  locale: "zh-CN",
  preference: "system",
  version: "0.0.2",
  logo: "",
  mapBackground: "",
  uiIcons: { elements: {}, work: {} },
  status: {},
  pals: [],
  palById: {},
  techs: [],
  items: [],
  paldex: { query: "", element: "", selected: "" },
  itemDex: { query: "", selected: "" },
  breeding: {
    generation: 1,
    parentA: null,
    parentB: null,
    target: null,
    includeSpecial: false,
    browseAll: false,
    page: 1,
    records: [],
    total: 0,
    loading: false,
  },
  map: {
    id: "palpagos",
    payload: null,
    layers: { ...DEFAULT_MAP_LAYERS },
    palId: "",
    palQuery: "",
    relicId: "",
    relicQuery: "",
    time: "day",
    spawnPoints: [],
    relicPoints: [],
  },
  picker: { open: false, field: "", query: "", active: 0 },
  techQuery: "",
  techSelected: "",
};

const $ = (id) => document.getElementById(id);
const t = (key, vars = {}) => {
  let text = state.strings[key] || key;
  Object.entries(vars).forEach(([k, v]) => { text = text.replace(`{${k}}`, String(v)); });
  return text;
};
const palName = (pal) => (pal && pal.names && (pal.names[state.locale] || pal.names.en || pal.id)) || "";
const palOf = (id) => state.palById[id] || { id, names: { en: id }, paldeck: "", icon: "" };
const api = () => window.pywebview && window.pywebview.api;
const escapeHtml = (value) => String(value || "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
const cleanText = (value) => String(value || "").replace(/<[^>]+>/g, "").replace(/\{[^}]+\}/g, "").trim();
const catalogReady = () => Boolean(state.status && state.status.hasCatalog && state.status.state !== "extracting");

function pageMeta(page) {
  return {
    overview: ["nav.overview", "app.subtitle"],
    breeding: ["breeding.title", "breeding.subtitle"],
    paldex: ["paldex.title", "paldex.subtitle"],
    items: ["items.title", "items.subtitle"],
    technology: ["tech.title", "tech.subtitle"],
    map: ["map.title", "map.subtitle"],
    settings: ["settings.title", "settings.subtitle"],
  }[page];
}

async function showPage(page) {
  state.page = page;
  closePicker();
  closeTechDetail();
  closeDexDetail();
  document.querySelectorAll(".page").forEach((el) => el.classList.add("hidden"));
  $(`page-${page}`).classList.remove("hidden");
  document.querySelector(".page-header").classList.toggle("hidden", page === "overview");
  document.querySelectorAll(".nav button").forEach((btn) => btn.classList.toggle("active", btn.dataset.page === page));
  const [titleKey, subKey] = pageMeta(page);
  $("page-title").textContent = t(titleKey);
  $("page-subtitle").textContent = page === "map" ? mapSummary() : t(subKey);
  $("page-icon").innerHTML = ICONS[page] || "";
  $("page-actions").innerHTML = pageActions(page);
  bindPageActions();
  if (page === "overview") renderOverview();
  if (page === "breeding") renderBreeding();
  if (page === "paldex") renderPaldex();
  if (page === "items") renderItems();
  if (page === "technology") renderTechnology();
  if (page === "map") {
    if (!state.map.payload || state.map.payload.map?.id !== state.map.id) await loadMap();
    else renderMap();
  }
  if (page === "settings") renderSettings();
}

function pageActions(page) {
  if (page === "overview") return "";
  if (page === "map") {
    return `<div class="seg" style="width:220px">
      <button data-map="palpagos" class="${state.map.id === "palpagos" ? "active" : ""}">${t("map.palpagos")}</button>
      <button data-map="world-tree" class="${state.map.id === "world-tree" ? "active" : ""}">${t("map.worldTree")}</button>
    </div>`;
  }
  return "";
}

function refreshPageActions() {
  $("page-actions").innerHTML = pageActions(state.page);
  bindPageActions();
}

function bindPageActions() {
  document.querySelectorAll("[data-map]").forEach((btn) => {
    btn.onclick = async () => {
      if (state.map.id === btn.dataset.map) return;
      state.map.id = btn.dataset.map;
      state.map.palId = "";
      state.map.relicId = "";
      state.map.layers.spawn = false;
      state.map.layers.relic = false;
      state.map.spawnPoints = [];
      state.map.relicPoints = [];
      refreshPageActions();
      await loadMap();
    };
  });
}

function renderNav() {
  $("brand-title").textContent = t("app.title");
  $("brand-sub").textContent = t("app.subtitle");
  $("brand-version").textContent = `v${state.version}`;
  $("lang-label").textContent = t("settings.language");
  mountLanguageSelect($("lang-select"), state.preference);
  if (state.logo) $("brand-logo").src = state.logo;
  $("nav").innerHTML = NAV_PAGES.map((page) =>
    `<button data-page="${page}" class="${state.page === page ? "active" : ""}">${ICONS[page]}<span>${t(`nav.${page}`)}</span></button>`
  ).join("");
  $("nav").onclick = (ev) => {
    const btn = ev.target.closest("button");
    if (btn) showPage(btn.dataset.page);
  };
  updateSidebarStatus();
}

function statusText(status) {
  if (!status.installed && status.hasCatalog && !status.error) return t("overview.cached");
  if (status.reason === "pak_missing") return t("overview.pakMissing");
  if (!status.installed) return t("overview.notInstalled");
  if (status.state === "extracting") return t("overview.extracting");
  if (status.error) return t(`error.${status.error}`) !== `error.${status.error}` ? t(`error.${status.error}`) : status.error;
  if (!status.hasCatalog) return t("overview.needsExtract");
  if (status.stale) return t("overview.stale");
  if (status.hasCatalog) return t("overview.ready");
  return t("common.loading");
}

function updateSidebarStatus() {
  const el = $("sidebar-status");
  const s = state.status || {};
  el.textContent = statusText(s);
  el.className = `status-chip ${s.error ? "err" : s.stale || s.state === "extracting" || !s.hasCatalog ? "warn" : s.hasCatalog ? "ok" : ""}`;
}

async function startExtract() {
  if (!api() || state.status?.state === "extracting") return;
  if (!window.confirm(t("overview.extractHint"))) return;
  await api().refresh_catalog();
  await pollStatus();
}

function extractBanner() {
  const s = state.status || {};
  if (s.state === "extracting") {
    return `<div class="extract-banner"><div><strong>${t("overview.extracting")}</strong><div class="progress home-progress"><span style="width:${s.percent || 0}%"></span></div></div></div>`;
  }
  if (!s.hasCatalog) {
    return `<div class="extract-banner"><div><strong>${escapeHtml(statusText(s))}</strong><p class="muted">${t("overview.extractHint")}</p></div><button class="btn" data-extract>${t("overview.extract")}</button></div>`;
  }
  return "";
}

function bindExtractButtons(root = document) {
  root.querySelectorAll("[data-extract]").forEach((btn) => { btn.onclick = startExtract; });
}

function emptyCatalogState() {
  return `<div class="panel empty-state">${extractBanner() || `<h3>${t("overview.needsExtract")}</h3>`}</div>`;
}

function renderOverview() {
  const s = state.status || {};
  const counts = s.counts || {};
  const features = [
    ["paldex", "overview.feature.paldex"],
    ["map", "overview.feature.map"],
    ["breeding", "overview.feature.breeding"],
    ["technology", "overview.feature.technology"],
    ["items", "overview.feature.items"],
    ["settings", "overview.feature.settings"],
  ];
  const statusClass = s.error ? "err" : s.stale || s.state === "extracting" || !s.hasCatalog ? "warn" : "ok";
  $("page-overview").innerHTML = `
    <div class="home" style="${state.mapBackground ? `--home-map:url('${state.mapBackground}')` : ""}">
      <section class="home-hero">
        <div class="home-hero-copy">
          <p class="home-kicker">${escapeHtml(t("app.title"))}</p>
          <h2>${t("overview.homeTitle")}</h2>
          <p>${t("overview.homeLead")}</p>
          <div class="home-status ${statusClass}">${escapeHtml(statusText(s))}</div>
          ${s.state === "extracting" ? `<div class="progress home-progress"><span style="width:${s.percent || 0}%"></span></div>` : ""}
          <div class="home-hero-actions">
            <button class="btn" data-extract>${s.hasCatalog ? t("overview.refresh") : t("overview.extract")}</button>
            <button class="btn secondary" data-go="breeding">${t("nav.breeding")}</button>
            <button class="btn secondary" data-go="map">${t("nav.map")}</button>
          </div>
        </div>
      </section>
      ${s.stale ? `<div class="extract-banner"><div>${t("overview.staleHint")}</div><button class="btn" data-extract>${t("overview.refresh")}</button></div>` : ""}
      ${!s.hasCatalog && s.state !== "extracting" ? extractBanner() : ""}
      <h3 class="home-section-title">${t("overview.features")}</h3>
      <div class="feature-grid">
        ${features.map(([page, desc]) => `
          <button type="button" class="feature-card" data-go="${page}">
            <div class="feature-card-top"><span class="feature-icon">${ICONS[page]}</span><h3>${t(`nav.${page}`)}</h3></div>
            <p>${t(desc)}</p>
            <span>${t("overview.open")}</span>
          </button>`).join("")}
      </div>
      <div class="stat-grid">
        ${[
          ["overview.counts.pals", counts.pals, "paldex"],
          ["overview.counts.relations", counts.relations, "breeding"],
          ["overview.counts.items", counts.items, "items"],
          ["overview.counts.tech", counts.technologies, "technology"],
          ["overview.counts.spawns", counts.spawns, "map"],
          ["overview.counts.bosses", counts.bosses, "map"],
          ["overview.counts.travel", counts.fastTravel, "map"],
        ].map(([key, value, page]) => `<button type="button" class="panel stat-card" data-go="${page}"><div class="label">${t(key)}</div><div class="value">${value ?? "-"}</div></button>`).join("")}
      </div>
      <div class="panel home-meta">
        <div>${t("overview.game")}：${escapeHtml(s.installDir || "-")}</div>
        <div>${t("overview.build")}：${escapeHtml(s.buildId || "-")}</div>
        <div>${t("overview.extracted")}：${escapeHtml(s.extractedAt || "-")}</div>
      </div>
    </div>`;
  $("page-overview").onclick = (ev) => {
    const go = ev.target.closest("[data-go]");
    if (go) showPage(go.dataset.go);
  };
  bindExtractButtons($("page-overview"));
}

function selectablePals() {
  const seen = new Set();
  const rows = [];
  state.pals.forEach((pal) => {
    if (pal.suspended) return;
    if (!state.breeding.includeSpecial && pal.sourceOnly) return;
    if (!pal.paldeck && !state.breeding.includeSpecial) return;
    const key = pal.paldeck || pal.id;
    if (seen.has(key)) return;
    seen.add(key);
    rows.push(pal);
  });
  return rows;
}

function palDeck(pal) {
  return pal?.paldeck ? `#${pal.paldeck}` : t("breeding.specialLabel");
}

function palFace(pal, sizeClass = "") {
  if (pal?.icon) return `<img class="${sizeClass}" src="${pal.icon}" alt="${escapeHtml(palName(pal))}" />`;
  return `<span class="picker-fallback ${sizeClass}">?</span>`;
}

function pickerButton(field, palId) {
  const pal = palId ? palOf(palId) : null;
  return `<div class="field">
    <label>${t(field === "parentA" && state.breeding.generation === 2 ? "breeding.initial" : `breeding.${field}`)}</label>
    <button type="button" class="picker-btn ${pal ? "filled" : ""}" data-open-picker="${field}">
      ${palFace(pal)}
      <span class="picker-copy">
        <strong>${pal ? escapeHtml(palName(pal)) : t("breeding.placeholder")}</strong>
        ${pal ? `<span>${palDeck(pal)}</span>` : ""}
      </span>
      ${pal ? `<span class="picker-clear" data-clear-picker="${field}">×</span>` : ""}
    </button>
  </div>`;
}

function palChip(pal, highlight = false, small = false) {
  return `<div class="pal-chip ${highlight ? "highlight" : ""} ${small ? "sm" : ""}" title="${escapeHtml(palName(pal))}">
    ${palFace(pal)}
    <p>${escapeHtml(palName(pal))}</p>
    <span>${palDeck(pal)}</span>
  </div>`;
}

function closePicker() {
  state.picker.open = false;
  $("overlay-root").innerHTML = "";
}

function openPicker(field, anchor) {
  state.picker = { open: true, field, query: "", active: 0 };
  renderPicker(anchor);
}

function filteredPickerPals() {
  const q = state.picker.query.trim().toLowerCase();
  return selectablePals().filter((pal) => !q || palName(pal).toLowerCase().includes(q) || pal.id.includes(q) || (pal.paldeck || "").toLowerCase().includes(q));
}

function renderPicker(anchor) {
  const pals = filteredPickerPals();
  const selected = state.breeding[state.picker.field];
  const rect = anchor.getBoundingClientRect();
  const width = Math.min(576, window.innerWidth - 32);
  let left = rect.left;
  if (left + width > window.innerWidth - 16) left = Math.max(16, window.innerWidth - width - 16);
  $("overlay-root").innerHTML = `
    <div class="picker-float" style="top:${rect.bottom + 6}px;left:${left}px">
      <div class="search-wrap"><input class="search-input" id="picker-search" placeholder="${t("breeding.search")}" value="${escapeHtml(state.picker.query)}" /></div>
      <div class="picker-grid" id="picker-grid">
        ${pals.length ? pals.map((pal, index) => `
          <button type="button" class="picker-card ${selected === pal.id ? "selected" : ""} ${state.picker.active === index ? "active" : ""}" data-pick="${pal.id}">
            ${palFace(pal)}
            <p>${escapeHtml(palName(pal))}</p>
            <span>${palDeck(pal)}</span>
          </button>`).join("") : `<p class="muted" style="grid-column:1/-1;text-align:center;padding:24px">${t("breeding.noMatch")}</p>`}
      </div>
    </div>`;
  const input = $("picker-search");
  input.focus();
  input.oninput = () => { state.picker.query = input.value; state.picker.active = 0; renderPicker(anchor); $("picker-search").focus(); $("picker-search").setSelectionRange(input.value.length, input.value.length); };
  $("picker-grid").onclick = (ev) => {
    const btn = ev.target.closest("[data-pick]");
    if (!btn) return;
    state.breeding[state.picker.field] = btn.dataset.pick;
    state.breeding.page = 1;
    state.breeding.records = [];
    closePicker();
    runBreedingQuery(true);
  };
}

function needsInitialSelection() {
  const b = state.breeding;
  return b.generation === 1 && !b.parentA && !b.parentB && !b.target && !b.browseAll;
}

function needsSecondSelection() {
  const b = state.breeding;
  return b.generation === 2 && (!b.parentA || !b.target);
}

async function runBreedingQuery(reset) {
  const b = state.breeding;
  if (!catalogReady()) {
    renderBreeding();
    return;
  }
  if (needsInitialSelection() || needsSecondSelection()) {
    b.records = [];
    b.total = 0;
    renderBreeding();
    return;
  }
  if (!reset && (b.loading || b.records.length >= b.total)) return;
  b.loading = true;
  if (reset) {
    b.page = 1;
    b.records = [];
    b.total = 0;
  }
  renderBreeding();
  const result = await api().query_breeding({
    generation: b.generation,
    parentA: b.parentA,
    parentB: b.generation === 1 ? b.parentB : null,
    target: b.target,
    includeSpecial: b.includeSpecial,
    page: b.page,
    pageSize: 24,
  });
  b.total = result.total || 0;
  b.records = reset ? (result.records || []) : b.records.concat(result.records || []);
  b.page = (result.page || 1) + 1;
  b.loading = false;
  renderBreeding();
}

function comboHtml(path) {
  if ((path.steps || []).length > 1) return pathTreeHtml(path);
  const step = path.steps[0];
  return `<article class="combo-card"><div class="combo-line">
    ${palChip(palOf(step.parentA))}
    <span class="combo-op">+</span>
    ${palChip(palOf(step.parentB))}
    <span class="combo-op eq">=</span>
    ${palChip(palOf(step.child), true)}
  </div></article>`;
}

function pathTreeHtml(path) {
  const steps = path.steps;
  const nodes = [
    { pal: palOf(steps[0].parentA), x: 22, y: 28 },
    { pal: palOf(steps[0].parentB), x: 62, y: 28 },
    { pal: palOf(steps[0].child), x: 38, y: 108 },
    { pal: palOf(steps[1].parentB), x: 78, y: 108 },
    { pal: palOf(steps[1].child), x: 58, y: 188, highlight: true },
  ];
  return `<article class="combo-card"><div class="path-tree">
    <svg viewBox="0 0 100 220" preserveAspectRatio="none">
      <path d="M22 52 L38 92 M62 52 L38 92 M38 132 L58 172 M78 132 L58 172" fill="none" stroke="rgb(56 189 248)" stroke-width="1.4" stroke-dasharray="4 3" opacity="0.45"/>
    </svg>
    ${nodes.map((node) => `<div class="path-node" style="left:${node.x}%;top:${node.y}px">${palChip(node.pal, node.highlight, true)}</div>`).join("")}
  </div></article>`;
}

function renderBreeding() {
  if (!catalogReady()) {
    $("page-breeding").innerHTML = emptyCatalogState();
    bindExtractButtons($("page-breeding"));
    return;
  }
  const b = state.breeding;
  $("page-breeding").innerHTML = `
    <div class="panel filter-panel">
      <div class="filter-row">
        ${b.generation === 1 ? pickerButton("parentA", b.parentA) + pickerButton("parentB", b.parentB) : pickerButton("parentA", b.parentA)}
        ${pickerButton("target", b.target)}
        <div class="field">
          <div class="legend">${t("breeding.generation")}</div>
          <div class="seg">
            <button data-gen="1" class="${b.generation === 1 ? "active" : ""}">${t("breeding.generation1")}</button>
            <button data-gen="2" class="${b.generation === 2 ? "active" : ""}">${t("breeding.generation2")}</button>
          </div>
        </div>
        <label class="check"><input type="checkbox" id="breed-special" ${b.includeSpecial ? "checked" : ""}/> ${t("breeding.special")}</label>
        <button class="btn secondary" id="breed-reset">${t("breeding.reset")}</button>
      </div>
    </div>
    <div class="panel results-panel">
      <div class="results-head">
        <div>
          <h2>${t("breeding.results")}</h2>
          <p class="muted">${breedingSummary()}</p>
        </div>
        <span class="badge">${b.generation === 1 ? t("breeding.generation1") : t("breeding.generation2")}</span>
      </div>
      <div class="results-body" id="breed-results">${breedingBody()}</div>
    </div>`;
  document.querySelectorAll("[data-open-picker]").forEach((btn) => {
    btn.onclick = (ev) => {
      if (ev.target.closest("[data-clear-picker]")) return;
      openPicker(btn.dataset.openPicker, btn);
    };
  });
  document.querySelectorAll("[data-clear-picker]").forEach((btn) => {
    btn.onclick = (ev) => {
      ev.stopPropagation();
      b[btn.dataset.clearPicker] = null;
      b.records = [];
      runBreedingQuery(true);
    };
  });
  document.querySelectorAll("[data-gen]").forEach((btn) => btn.onclick = () => {
    b.generation = Number(btn.dataset.gen);
    if (b.generation === 2) b.parentB = null;
    b.browseAll = false;
    b.records = [];
    runBreedingQuery(true);
  });
  $("breed-special").onchange = (ev) => { b.includeSpecial = ev.target.checked; b.records = []; runBreedingQuery(true); };
  $("breed-reset").onclick = () => {
    Object.assign(b, { generation: 1, parentA: null, parentB: null, target: null, includeSpecial: false, browseAll: false, page: 1, records: [], total: 0 });
    renderBreeding();
  };
  if ($("browse-all")) $("browse-all").onclick = () => { b.browseAll = true; runBreedingQuery(true); };
  if ($("load-more")) $("load-more").onclick = () => runBreedingQuery(false);
  const body = $("breed-results");
  body.onscroll = () => {
    if (body.scrollTop + body.clientHeight >= body.scrollHeight - 80) runBreedingQuery(false);
  };
}

function breedingSummary() {
  if (needsSecondSelection()) return t("breeding.needSecond");
  if (needsInitialSelection()) return t("breeding.empty");
  if (state.breeding.loading && !state.breeding.records.length) return t("common.loading");
  return t("breeding.resultsCount", { total: state.breeding.total, shown: state.breeding.records.length });
}

function breedingBody() {
  if (needsSecondSelection()) {
    return `<div class="empty-state">${ICONS.breeding}<h3>${t("breeding.needSecond")}</h3><p>${t("breeding.needSecondHint")}</p></div>`;
  }
  if (needsInitialSelection()) {
    return `<div class="empty-state">${ICONS.breeding}<h3>${t("breeding.empty")}</h3><p>${t("breeding.emptyHint")}</p><button class="btn secondary" id="browse-all">${t("breeding.browseAll")}</button></div>`;
  }
  if (state.breeding.loading && !state.breeding.records.length) {
    return `<div class="combo-grid">${Array.from({ length: 6 }).map(() => `<div class="combo-card" style="height:92px"></div>`).join("")}</div>`;
  }
  if (!state.breeding.records.length) {
    return `<div class="empty-state">${ICONS.breeding}<h3>${t("breeding.noMatch")}</h3><p>${t("breeding.noMatchHint")}</p></div>`;
  }
  return `<div class="combo-grid ${state.breeding.generation === 2 ? "gen2" : ""}">${state.breeding.records.map(comboHtml).join("")}</div>
    ${state.breeding.records.length < state.breeding.total ? `<div style="text-align:center;margin-top:12px"><button class="btn secondary" id="load-more">${t("breeding.loadMore")}</button></div>` : ""}`;
}

function paldexRows() {
  const seen = new Set();
  return state.pals.filter((pal) => {
    if (!pal.paldeck || pal.sourceOnly) return false;
    if (seen.has(pal.paldeck)) return false;
    seen.add(pal.paldeck);
    const q = state.paldex.query.trim().toLowerCase();
    const matchQuery = !q || palName(pal).toLowerCase().includes(q) || pal.id.includes(q) || pal.paldeck.toLowerCase().includes(q);
    const matchElement = !state.paldex.element || (pal.elements || []).includes(state.paldex.element);
    return matchQuery && matchElement;
  });
}

function rarityTier(rarity) {
  const value = Number(rarity);
  if (!Number.isFinite(value) || value <= 4) return "common";
  if (value <= 8) return "rare";
  return "epic";
}

function elementIcon(element, size = 16) {
  const src = state.uiIcons?.elements?.[element];
  const label = t(`element.${element}`) !== `element.${element}` ? t(`element.${element}`) : element;
  if (!src) return `<span class="element-tag">${escapeHtml(label)}</span>`;
  return `<img class="element-icon" src="${src}" width="${size}" height="${size}" alt="${escapeHtml(label)}" title="${escapeHtml(label)}" />`;
}

function elementStack(pal) {
  const icons = (pal.elements || []).map((element) => elementIcon(element)).join("");
  return icons ? `<span class="element-stack">${icons}</span>` : "";
}

function elementRow(pal, size = 18) {
  const icons = (pal.elements || []).map((element) => elementIcon(element, size)).join("");
  return icons ? `<span class="element-row">${icons}</span>` : "";
}

function workEntries(pal) {
  return Object.entries(pal.work || {}).filter(([, level]) => Number(level) > 0);
}

function workIcons(pal, limit = 0) {
  const rows = workEntries(pal);
  const shown = limit ? rows.slice(0, limit) : rows;
  return shown.map(([key, level]) => {
    const src = state.uiIcons?.work?.[key];
    const label = t(`work.${key}`) !== `work.${key}` ? t(`work.${key}`) : key;
    return `<span class="work-icon" title="${escapeHtml(label)} Lv.${level}">${src ? `<img src="${src}" alt="" />` : ""}<b>${level}</b></span>`;
  }).join("");
}

function palRarityChip(pal) {
  const tier = rarityTier(pal.rarity);
  const label = pal.sourceOnly ? t("breeding.specialLabel") : t(`paldex.rarity.${tier}`);
  return `<span class="rarity-chip ${tier}">${escapeHtml(label)}</span>`;
}

function closeDexDetail() {
  state.paldex.selected = "";
  state.itemDex.selected = "";
  const panel = $("dex-detail");
  if (panel) panel.remove();
}

function renderPaldexDetail(pal) {
  if (!pal) {
    closeDexDetail();
    return;
  }
  const desc = cleanText(pal.descriptions?.[state.locale] || pal.descriptions?.en || "");
  const work = workEntries(pal);
  const stats = [
    ["hp", pal.hp],
    ["melee", pal.melee],
    ["shot", pal.shot],
    ["defense", pal.defense],
    ["craft", pal.craftSpeed],
    ["food", pal.food],
  ].filter(([, value]) => value != null && value !== "");
  $("overlay-root").insertAdjacentHTML("beforeend", `
    <aside class="dex-detail panel pal-detail" id="dex-detail">
      <header class="pal-detail-head">
        <div class="pal-portrait">${palFace(pal)}</div>
        <div class="min-w-0">
          <p class="pal-kicker">${palDeck(pal)}</p>
          <div class="pal-title-row"><h2>${escapeHtml(palName(pal))}</h2>${elementRow(pal)}${palRarityChip(pal)}</div>
          ${pal.nocturnal ? `<span class="rarity-chip rare">${t("paldex.nocturnal")}</span>` : ""}
        </div>
        <button class="btn ghost" id="dex-detail-close">${t("paldex.close")}</button>
      </header>
      <div class="pal-detail-grid">
        <section>
          ${desc ? `<p class="tech-detail-desc">${escapeHtml(desc)}</p>` : ""}
        </section>
        <section>
          <h3>${t("paldex.stats")}</h3>
          <dl class="stat-board">${stats.map(([key, value]) => `<div data-stat="${key}"><dt>${t(`paldex.${key}`)}</dt><dd>${escapeHtml(value)}</dd></div>`).join("")}</dl>
          <h3>${t("paldex.work")}</h3>
          <div class="work-row">${work.length ? work.map(([key, level]) => {
            const label = t(`work.${key}`) !== `work.${key}` ? t(`work.${key}`) : key;
            const src = state.uiIcons?.work?.[key];
            return `<span class="work-pill">${src ? `<img src="${src}" alt="" />` : ""}<span>${escapeHtml(label)}</span><b>Lv.${level}</b></span>`;
          }).join("") : `<span class="muted">${t("common.none")}</span>`}</div>
        </section>
      </div>
      <div class="pal-detail-actions">
        <button class="btn" id="dex-breed">${t("paldex.breed")}</button>
      </div>
    </aside>`);
  $("dex-detail-close").onclick = () => { closeDexDetail(); renderPaldex(); };
  $("dex-breed").onclick = () => openBreedingForPal(pal.id);
}

async function openBreedingForPal(palId) {
  const pal = palOf(palId);
  closeDexDetail();
  Object.assign(state.breeding, {
    generation: 1,
    parentA: null,
    parentB: null,
    target: palId,
    includeSpecial: Boolean(pal.sourceOnly || !pal.paldeck),
    browseAll: false,
    page: 1,
    records: [],
    total: 0,
    loading: false,
  });
  await showPage("breeding");
  await runBreedingQuery(true);
}

function renderPaldex() {
  if (!catalogReady()) {
    $("page-paldex").innerHTML = emptyCatalogState();
    bindExtractButtons($("page-paldex"));
    return;
  }
  $("page-paldex").innerHTML = `
    <div class="dex-toolbar">
      <input class="search-input" id="paldex-search" placeholder="${t("paldex.search")}" value="${escapeHtml(state.paldex.query)}" />
      <div class="chip-row">
        <button class="chip ${state.paldex.element ? "" : "active"}" data-element="">${t("paldex.all")}</button>
        ${ELEMENTS.map((el) => `<button class="chip icon-chip ${state.paldex.element === el ? "active" : ""}" data-element="${el}">${elementIcon(el, 14)}<span>${t(`element.${el}`)}</span></button>`).join("")}
      </div>
    </div>
    <div id="paldex-list"></div>`;
  const draw = () => {
    const rows = paldexRows();
    $("paldex-list").innerHTML = rows.length ? `<div class="paldex-grid">${rows.map((pal) => `
      <button type="button" class="paldex-card ${state.paldex.selected === pal.id ? "selected" : ""}" data-paldex="${pal.id}">
        ${elementStack(pal)}
        <span class="pal-face">${palFace(pal)}</span>
        <p>${escapeHtml(palName(pal))}</p>
        <span class="pal-meta">${palDeck(pal)}${palRarityChip(pal)}</span>
        <span class="work-row compact">${workIcons(pal, 6)}</span>
      </button>`).join("")}</div>` : `<div class="panel empty-state"><h3>${t("paldex.empty")}</h3></div>`;
  };
  $("paldex-search").oninput = (ev) => { state.paldex.query = ev.target.value; draw(); };
  $("page-paldex").onclick = (ev) => {
    const chip = ev.target.closest("[data-element]");
    if (chip) {
      state.paldex.element = chip.dataset.element;
      renderPaldex();
      return;
    }
    const card = ev.target.closest("[data-paldex]");
    if (!card) return;
    const panel = $("dex-detail");
    if (panel) panel.remove();
    if (state.paldex.selected === card.dataset.paldex) {
      state.paldex.selected = "";
      draw();
      return;
    }
    state.paldex.selected = card.dataset.paldex;
    renderPaldexDetail(palOf(state.paldex.selected));
    draw();
  };
  draw();
  if (state.paldex.selected) renderPaldexDetail(palOf(state.paldex.selected));
}

function itemName(item) {
  return item?.names?.[state.locale] || item?.names?.en || item?.id || "";
}

function itemIcon(item) {
  if (item?.icon) return `<img src="${item.icon}" alt="${escapeHtml(itemName(item))}" />`;
  return `<span class="picker-fallback">${escapeHtml((itemName(item) || "?").slice(0, 1))}</span>`;
}

function renderItemDetail(item) {
  if (!item) {
    closeDexDetail();
    return;
  }
  const desc = cleanText(item.descriptions?.[state.locale] || item.descriptions?.en || "");
  $("overlay-root").insertAdjacentHTML("beforeend", `
    <aside class="dex-detail panel" id="dex-detail">
      <div class="tech-detail-head">
        <div class="tech-detail-icon">${itemIcon(item)}</div>
        <div>
          <h2>${escapeHtml(itemName(item))}</h2>
          <p class="muted">${escapeHtml(item.id)}</p>
        </div>
        <button class="btn ghost" id="dex-detail-close">${t("items.close")}</button>
      </div>
      ${desc ? `<p class="tech-detail-desc">${escapeHtml(desc)}</p>` : ""}
      <div class="tech-detail-meta">
        <div><span>${t("items.type")}</span><strong>${escapeHtml([item.typeA, item.typeB].filter(Boolean).join(" / ") || t("common.none"))}</strong></div>
        <div><span>${t("items.rarity")}</span><strong>${item.rarity ?? "-"}</strong></div>
        <div><span>${t("items.rank")}</span><strong>${item.rank ?? "-"}</strong></div>
        <div><span>${t("items.weight")}</span><strong>${item.weight ?? "-"}</strong></div>
        <div><span>${t("items.price")}</span><strong>${item.price ?? "-"}</strong></div>
        <div><span>${t("items.stack")}</span><strong>${item.maxStack ?? "-"}</strong></div>
      </div>
    </aside>`);
  $("dex-detail-close").onclick = () => { closeDexDetail(); renderItems(); };
}

function renderItems() {
  if (!catalogReady()) {
    $("page-items").innerHTML = emptyCatalogState();
    bindExtractButtons($("page-items"));
    return;
  }
  $("page-items").innerHTML = `
    <div class="dex-toolbar">
      <input class="search-input" id="item-search" placeholder="${t("items.search")}" value="${escapeHtml(state.itemDex.query)}" />
    </div>
    <div id="item-list"></div>`;
  const draw = () => {
    const q = state.itemDex.query.trim().toLowerCase();
    const rows = state.items.filter((item) => !q || itemName(item).toLowerCase().includes(q) || String(item.id).toLowerCase().includes(q));
    $("item-list").innerHTML = rows.length ? `<div class="item-grid">${rows.map((item) => `
      <button type="button" class="item-card ${state.itemDex.selected === item.id ? "selected" : ""}" data-item="${escapeHtml(item.id)}">
        ${itemIcon(item)}
        <p>${escapeHtml(itemName(item))}</p>
        <span>${escapeHtml(item.id)}</span>
      </button>`).join("")}</div>` : `<div class="panel empty-state"><h3>${t("items.empty")}</h3></div>`;
  };
  $("item-search").oninput = (ev) => { state.itemDex.query = ev.target.value; draw(); };
  $("item-list").onclick = (ev) => {
    const card = ev.target.closest("[data-item]");
    if (!card) return;
    const panel = $("dex-detail");
    if (panel) panel.remove();
    if (state.itemDex.selected === card.dataset.item) {
      state.itemDex.selected = "";
      draw();
      return;
    }
    state.itemDex.selected = card.dataset.item;
    renderItemDetail(state.items.find((item) => item.id === state.itemDex.selected));
    draw();
  };
  draw();
  if (state.itemDex.selected) renderItemDetail(state.items.find((item) => item.id === state.itemDex.selected));
}

function techName(item) {
  return item?.names?.[state.locale] || item?.names?.en || item?.id || "";
}

function techById(id) {
  return state.techs.find((item) => item.id === id) || null;
}

function techIcon(item) {
  if (item?.icon) return `<img src="${item.icon}" alt="${escapeHtml(techName(item))}" />`;
  return `<span>${escapeHtml((techName(item) || "?").slice(0, 1))}</span>`;
}

function techCostLabel(item) {
  return `${item.isBoss ? t("tech.ancientCost") : t("tech.cost")} ${item.cost}`;
}

function closeTechDetail() {
  state.techSelected = "";
  const panel = $("tech-detail");
  if (panel) panel.remove();
  document.querySelectorAll(".tech-card.selected").forEach((el) => el.classList.remove("selected"));
}

function renderTechDetail(item) {
  if (!item) {
    closeTechDetail();
    return;
  }
  const requireTech = item.requireTechnology ? techById(item.requireTechnology) : null;
  const unlocks = (item.unlocks || []).map((row) => row.names?.[state.locale] || row.names?.en || row.id).filter(Boolean);
  const research = item.requireResearchNames?.[state.locale] || item.requireResearchNames?.en || item.requireResearchId || "";
  const boss = item.requireBossNames?.[state.locale] || item.requireBossNames?.en || item.requireBoss || "";
  const desc = cleanText(item.descriptions?.[state.locale] || item.descriptions?.en || "");
  $("overlay-root").insertAdjacentHTML("beforeend", `
    <aside class="tech-detail panel" id="tech-detail">
      <div class="tech-detail-head">
        <div class="tech-detail-icon">${techIcon(item)}</div>
        <div>
          <h2>${escapeHtml(techName(item))}</h2>
          <p class="muted">${escapeHtml(item.isBoss ? t("tech.ancient") : t("tech.normal"))}</p>
        </div>
        <button class="btn ghost" id="tech-detail-close">${t("tech.close")}</button>
      </div>
      <p class="tech-detail-desc">${escapeHtml(desc) || t("common.none")}</p>
      <div class="tech-detail-meta">
        <div><span>${t("tech.level")}</span><strong>${item.level}</strong></div>
        <div><span>${item.isBoss ? t("tech.ancientCost") : t("tech.cost")}</span><strong>${item.cost}</strong></div>
        ${item.tier ? `<div><span>${t("tech.tier")}</span><strong>${item.tier}</strong></div>` : ""}
        <div><span>${t("tech.require")}</span><strong>${escapeHtml(requireTech ? techName(requireTech) : (item.requireTechnology || t("common.none")))}</strong></div>
        <div><span>${t("tech.research")}</span><strong>${escapeHtml(research || t("common.none"))}</strong></div>
        <div><span>${t("tech.boss")}</span><strong>${escapeHtml(boss || t("common.none"))}</strong></div>
      </div>
      <div class="tech-detail-unlocks">
        <h3>${t("tech.unlocks")}</h3>
        ${unlocks.length ? `<ul>${unlocks.map((name) => `<li>${escapeHtml(name)}</li>`).join("")}</ul>` : `<p>${t("common.none")}</p>`}
      </div>
    </aside>`);
  $("tech-detail-close").onclick = closeTechDetail;
}

function renderTechnology() {
  if (!catalogReady()) {
    $("page-technology").innerHTML = emptyCatalogState();
    bindExtractButtons($("page-technology"));
    return;
  }
  const existing = $("tech-detail");
  if (existing) existing.remove();
  $("page-technology").innerHTML = `
    <div class="tech-toolbar">
      <input class="search-input" id="tech-search" placeholder="${t("tech.search")}" value="${escapeHtml(state.techQuery)}" />
    </div>
    <div id="tech-list"></div>`;
  const draw = () => {
    const q = ($("tech-search").value || "").trim().toLowerCase();
    state.techQuery = $("tech-search").value;
    const rows = state.techs.filter((item) => {
      const blob = [item.id, techName(item), item.requireTechnology, ...(item.unlocks || []).map((u) => u.names?.[state.locale] || u.id)].join(" ").toLowerCase();
      return !q || blob.includes(q);
    });
    if (!rows.length) {
      $("tech-list").innerHTML = `<div class="panel empty-state"><h3>${t("tech.empty")}</h3></div>`;
      return;
    }
    const groups = {};
    rows.forEach((item) => { (groups[item.level] ||= []).push(item); });
    $("tech-list").innerHTML = Object.keys(groups).sort((a, b) => Number(a) - Number(b)).map((level) => {
      const items = groups[level].slice().sort((a, b) => techName(a).localeCompare(techName(b), state.locale));
      return `<section class="tech-group">
        <header class="tech-group-head">
          <h3>${t("tech.levelGroup", { level })}</h3>
          <p>${t("tech.sectionCount", { count: items.length })}</p>
        </header>
        <div class="tech-grid">
          ${items.map((item) => `
            <button type="button" class="tech-card ${state.techSelected === item.id ? "selected" : ""} ${item.isBoss ? "ancient" : ""}" data-tech="${escapeHtml(item.id)}">
              <span class="tech-card-icon">${techIcon(item)}</span>
              <span class="tech-card-name">${escapeHtml(techName(item))}</span>
              <span class="tech-card-meta">${escapeHtml(techCostLabel(item))}</span>
            </button>`).join("")}
        </div>
      </section>`;
    }).join("");
    $("tech-list").onclick = (ev) => {
      const btn = ev.target.closest("[data-tech]");
      if (!btn) return;
      const nextId = btn.dataset.tech;
      const panel = $("tech-detail");
      if (panel) panel.remove();
      if (state.techSelected === nextId) {
        state.techSelected = "";
        draw();
        return;
      }
      state.techSelected = nextId;
      renderTechDetail(techById(state.techSelected));
      draw();
    };
  };
  $("tech-search").oninput = draw;
  draw();
  if (state.techSelected) renderTechDetail(techById(state.techSelected));
}

function renderSettings() {
  const s = state.status || {};
  $("page-settings").innerHTML = `
    <div class="settings-grid">
      <div class="panel settings-card">
        <div class="legend">${t("settings.language")}</div>
        <div class="select" id="settings-lang"></div>
      </div>
      <div class="panel settings-card">
        <div class="legend">${t("settings.install")}</div>
        <input id="install-dir" value="${escapeHtml(s.installDir || "")}" />
        <p class="muted">${t("settings.browseHint")}</p>
        <div class="page-actions">
          <button class="btn" id="save-path">${t("settings.savePath")}</button>
          <button class="btn secondary" id="redetect">${t("settings.detect")}</button>
        </div>
      </div>
      <div class="panel settings-card">
        <div class="legend">${t("overview.status")}</div>
        <p class="muted">${escapeHtml(statusText(s))}</p>
        <p class="muted">${t("overview.extractHint")}</p>
        <div class="page-actions">
          <button class="btn" data-extract>${s.hasCatalog ? t("overview.refresh") : t("overview.extract")}</button>
        </div>
      </div>
      <div class="panel settings-card">
        <div class="legend">${t("settings.data")}</div>
        <p class="muted">${t("settings.dataHint")}</p>
        <p class="muted" id="settings-data-status"></p>
        <div class="page-actions">
          <button class="btn" id="export-data" ${s.hasCatalog ? "" : "disabled"}>${t("settings.export")}</button>
          <button class="btn secondary" id="import-data">${t("settings.import")}</button>
        </div>
      </div>
    </div>`;
  const storage = document.createElement("div");
  storage.id = "local-storage";
  $("page-settings").querySelector(".settings-grid").append(storage);
  window.mountStorage?.();
  mountLanguageSelect($("settings-lang"), state.preference);
  $("save-path").onclick = async () => { await api().set_install_dir($("install-dir").value.trim()); await pollStatus(); };
  $("redetect").onclick = async () => { await api().detect_install(); await pollStatus(); };
  $("export-data").onclick = async () => {
    const statusEl = $("settings-data-status");
    const result = await api().export_catalog_data();
    if (result?.cancelled) return;
    statusEl.textContent = result?.ok ? t("settings.exportOk") : t("settings.exportFail");
  };
  $("import-data").onclick = async () => {
    if (!window.confirm(t("settings.importConfirm"))) return;
    const statusEl = $("settings-data-status");
    const result = await api().import_catalog_data();
    if (result?.cancelled) return;
    if (!result?.ok) {
      statusEl.textContent = t("settings.importFail");
      return;
    }
    statusEl.textContent = t("settings.importOk");
    state.status = result.status || await api().get_status();
    state.map.payload = null;
    state.mapBackground = (await api().get_bootstrap()).mapBackground || "";
    await loadCatalogData();
    renderSettings();
    $("settings-data-status").textContent = t("settings.importOk");
    updateSidebarStatus();
  };
  bindExtractButtons($("page-settings"));
}

function mapSummary() {
  const payload = state.map.payload;
  if (!payload) return t("map.subtitle");
  const markers = (payload.bosses || []).length + (payload.fastTravel || []).length + (payload.towers || []).length + (payload.minigameTowers || []).length + (payload.bounties || []).length;
  return t("map.summary", { markers, species: (payload.spawnIndex || []).length });
}

const TIME_ICONS = {
  day: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M4.8 4.8l1.6 1.6M17.6 17.6l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.8 19.2l1.6-1.6M17.6 6.4l1.6-1.6"/></svg>',
  night: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M16.8 14.6A6.6 6.6 0 0 1 9.2 6.4 7.2 7.2 0 1 0 16.8 14.6Z"/></svg>',
};

let leafletMap = null;
let leafletLayers = [];
let mapImageLayer = null;
let spawnLayer = null;
let relicLayer = null;

function destroyMap() {
  leafletLayers = [];
  mapImageLayer = null;
  spawnLayer = null;
  relicLayer = null;
  if (leafletMap) {
    leafletMap.remove();
    leafletMap = null;
  }
}

function spawnRows() {
  const payload = state.map.payload || {};
  return (payload.spawnIndex || []).map((item) => ({ ...item, pal: palOf(item.id) }))
    .filter((item) => item.pal.paldeck || (item.pal.names && (item.pal.names[state.locale] || item.pal.names.en)))
    .filter((item) => {
      const q = state.map.palQuery.trim().toLowerCase();
      return !q || palName(item.pal).toLowerCase().includes(q) || item.id.includes(q) || (item.pal.paldeck || "").toLowerCase().includes(q);
    })
    .sort((a, b) => String(a.pal.paldeck || "9999").localeCompare(String(b.pal.paldeck || "9999"), undefined, { numeric: true }));
}

function renderSpawnList() {
  const list = document.querySelector(".spawn-list");
  if (!list) return;
  list.innerHTML = spawnRows().map((item) => `
    <button class="spawn-item ${state.map.palId === item.id ? "active" : ""}" data-pal="${item.id}">
      <span class="deck">${item.pal.paldeck ? `#${item.pal.paldeck}` : "—"}</span>
      <span>${escapeHtml(palName(item.pal))}</span>
    </button>`).join("");
}

function relicRows() {
  const payload = state.map.payload || {};
  const grouped = new Map();
  (payload.relics || []).forEach((row) => {
    const id = row.relicId || row.palId;
    if (!id) return;
    const current = grouped.get(id) || { id, palId: row.palId, names: row.names || {}, count: 0 };
    current.count += 1;
    grouped.set(id, current);
  });
  return [...grouped.values()]
    .map((item) => ({ ...item, pal: palOf(item.palId) }))
    .filter((item) => {
      const q = state.map.relicQuery.trim().toLowerCase();
      const label = item.names?.[state.locale] || item.names?.en || palName(item.pal);
      return !q || label.toLowerCase().includes(q) || item.id.toLowerCase().includes(q) || palName(item.pal).toLowerCase().includes(q);
    })
    .sort((a, b) => String(a.pal.paldeck || "9999").localeCompare(String(b.pal.paldeck || "9999"), undefined, { numeric: true }));
}

function renderRelicList() {
  const list = document.querySelector(".relic-list");
  if (!list) return;
  list.innerHTML = relicRows().map((item) => {
    const label = item.names?.[state.locale] || item.names?.en || palName(item.pal);
    return `<button class="spawn-item ${state.map.relicId === item.id ? "active" : ""}" data-relic="${escapeHtml(item.id)}">
      <span class="deck">${item.pal.paldeck ? `#${item.pal.paldeck}` : "—"}</span>
      <span>${escapeHtml(label)}</span>
    </button>`;
  }).join("");
}

function renderMap() {
  if (!catalogReady()) {
    destroyMap();
    $("page-map").innerHTML = emptyCatalogState();
    bindExtractButtons($("page-map"));
    return;
  }
  const keepMap = Boolean(leafletMap && $("map-root"));
  if (!keepMap) destroyMap();
  if (!$("map-root")) {
    $("page-map").innerHTML = `
      <div class="map-layout">
        <aside class="panel map-filters">
          <div class="map-filter-head">
            <h2>${t("map.filters")}</h2>
            <button class="btn ghost" id="map-reset">${t("map.reset")}</button>
          </div>
          <div class="map-filter-scroll">
            <section class="map-section">
              <h3>${t("map.layers")}</h3>
              <div class="layer-grid">
                ${["boss", "travel", "tower", "minigame", "bounty"].map((key) => `<label><input type="checkbox" data-layer="${key}" ${state.map.layers[key] ? "checked" : ""}/> ${t(`map.${key}`)}</label>`).join("")}
              </div>
            </section>
            <section class="map-section grow">
              <h3>${t("map.spawn")}</h3>
              <div class="spawn-search-row">
                <input class="search-input" id="map-pal-search" placeholder="${t("map.searchPal")}" value="${escapeHtml(state.map.palQuery)}" />
                <button type="button" class="time-btn ${state.map.time === "day" ? "active" : ""}" data-time="day" title="${t("map.day")}">${TIME_ICONS.day}</button>
                <button type="button" class="time-btn ${state.map.time === "night" ? "active" : ""}" data-time="night" title="${t("map.night")}">${TIME_ICONS.night}</button>
              </div>
              <div class="spawn-list"></div>
            </section>
            <section class="map-section grow">
              <h3>${t("map.relic")}</h3>
              <input class="search-input" id="map-relic-search" placeholder="${t("map.searchRelic")}" value="${escapeHtml(state.map.relicQuery)}" />
              <div class="spawn-list relic-list"></div>
            </section>
          </div>
        </aside>
        <div class="map-stage"><div id="map-root"></div></div>
      </div>`;
    document.querySelectorAll("[data-layer]").forEach((box) => box.onchange = () => {
      state.map.layers[box.dataset.layer] = box.checked;
      drawLeafletMarkers();
    });
    document.querySelectorAll("[data-time]").forEach((btn) => btn.onclick = async () => {
      state.map.time = btn.dataset.time;
      document.querySelectorAll("[data-time]").forEach((el) => el.classList.toggle("active", el.dataset.time === state.map.time));
      await refreshSpawnPoints();
    });
    $("map-pal-search").oninput = (ev) => {
      state.map.palQuery = ev.target.value;
      renderSpawnList();
    };
    $("map-relic-search").oninput = (ev) => {
      state.map.relicQuery = ev.target.value;
      renderRelicList();
    };
    $("page-map").onclick = async (ev) => {
      const palBtn = ev.target.closest("[data-pal]");
      if (palBtn) {
        state.map.palId = state.map.palId === palBtn.dataset.pal ? "" : palBtn.dataset.pal;
        state.map.layers.spawn = Boolean(state.map.palId);
        if (state.map.palId) {
          state.map.relicId = "";
          state.map.layers.relic = false;
          state.map.relicPoints = [];
        }
        renderSpawnList();
        renderRelicList();
        await refreshSpawnPoints();
        drawRelicMarkers();
        return;
      }
      const relicBtn = ev.target.closest("[data-relic]");
      if (!relicBtn) return;
      state.map.relicId = state.map.relicId === relicBtn.dataset.relic ? "" : relicBtn.dataset.relic;
      state.map.layers.relic = Boolean(state.map.relicId);
      if (state.map.relicId) {
        state.map.palId = "";
        state.map.layers.spawn = false;
        state.map.spawnPoints = [];
      }
      renderRelicList();
      renderSpawnList();
      drawSpawnMarkers();
      await refreshRelicPoints();
    };
    $("map-reset").onclick = () => {
      state.map.layers = { ...DEFAULT_MAP_LAYERS };
      state.map.palId = "";
      state.map.palQuery = "";
      state.map.relicId = "";
      state.map.relicQuery = "";
      state.map.time = "day";
      state.map.spawnPoints = [];
      state.map.relicPoints = [];
      destroyMap();
      renderMap();
    };
  } else {
    document.querySelectorAll("[data-layer]").forEach((box) => { box.checked = Boolean(state.map.layers[box.dataset.layer]); });
    document.querySelectorAll("[data-time]").forEach((el) => el.classList.toggle("active", el.dataset.time === state.map.time));
    if ($("map-pal-search") && $("map-pal-search").value !== state.map.palQuery) $("map-pal-search").value = state.map.palQuery;
    if ($("map-relic-search") && $("map-relic-search").value !== state.map.relicQuery) $("map-relic-search").value = state.map.relicQuery;
  }
  renderSpawnList();
  renderRelicList();
  if (!leafletMap) initLeaflet();
  else {
    leafletMap.invalidateSize();
    drawLeafletMarkers();
  }
}

function initLeaflet() {
  const payload = state.map.payload;
  const root = $("map-root");
  if (!payload || !root || !window.L) return;
  const width = payload.map?.bounds?.width || 8192;
  const height = payload.map?.bounds?.height || 8192;
  const bounds = L.latLngBounds([0, 0], [height, width]);
  leafletMap = L.map(root, {
    crs: L.CRS.Simple,
    minZoom: -5,
    maxZoom: 3,
    zoomSnap: 0.25,
    zoomControl: true,
    attributionControl: false,
    preferCanvas: true,
    fadeAnimation: false,
    markerZoomAnimation: false,
  });
  if (payload.image) mapImageLayer = L.imageOverlay(payload.image, bounds).addTo(leafletMap);
  spawnLayer = L.layerGroup().addTo(leafletMap);
  relicLayer = L.layerGroup().addTo(leafletMap);
  leafletMap.fitBounds(bounds);
  requestAnimationFrame(() => {
    if (!leafletMap) return;
    leafletMap.invalidateSize();
    leafletMap.fitBounds(bounds);
  });
  drawLeafletMarkers();
}

function latLngOf(row, height) {
  return [height - (row.py || 0), row.px || 0];
}

function popupHtml(title, lines) {
  return `<div class="popup-title">${escapeHtml(title)}</div>${lines.map(([label, value]) => `<div class="popup-line"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>`).join("")}`;
}

function drawLeafletMarkers() {
  if (!leafletMap || !state.map.payload) return;
  leafletLayers.forEach((layer) => leafletMap.removeLayer(layer));
  leafletLayers = [];
  const payload = state.map.payload;
  const height = payload.map?.bounds?.height || 8192;
  const add = (rows, makeIcon, labelFn, categoryKey) => {
    (rows || []).forEach((row) => {
      if (row.px == null || row.py == null) return;
      const marker = L.marker(latLngOf(row, height), { icon: makeIcon(row), keyboard: false });
      const title = labelFn(row);
      marker.bindPopup(popupHtml(title, [
        [t("map.popup.category"), t(categoryKey)],
        [t("map.popup.coords"), `${Math.round(row.location?.x || 0)}, ${Math.round(row.location?.y || 0)}`],
        ...(row.level ? [[t("map.popup.level"), String(row.level)]] : []),
      ]));
      marker.addTo(leafletMap);
      leafletLayers.push(marker);
    });
  };
  if (state.map.layers.boss) {
    add(payload.bosses, (row) => {
      const pal = palOf(row.palId);
      const img = pal.icon ? `<img src="${pal.icon}" alt="" />` : "";
      return L.divIcon({ className: "", html: `<div class="pal-marker">${img}</div>`, iconSize: [30, 30], iconAnchor: [15, 15] });
    }, (row) => palName(palOf(row.palId)) || row.palId, "map.boss");
  }
  if (state.map.layers.travel) {
    add(payload.fastTravel, () => {
      const src = payload.icons?.fastTravel;
      return L.divIcon({ className: "", html: `<div class="icon-marker">${src ? `<img src="${src}" alt="" />` : ""}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] });
    }, (row) => row.names?.[state.locale] || row.id, "map.travel");
  }
  if (state.map.layers.tower) {
    add(payload.towers, () => {
      const src = payload.icons?.tower;
      return L.divIcon({ className: "", html: `<div class="icon-marker">${src ? `<img src="${src}" alt="" />` : ""}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] });
    }, (row) => row.names?.[state.locale] || row.id, "map.tower");
  }
  if (state.map.layers.minigame) {
    add(payload.minigameTowers, () => L.divIcon({
      className: "",
      html: `<div class="minigame-marker"><span></span></div>`,
      iconSize: [22, 22],
      iconAnchor: [11, 11],
    }), () => t("map.minigame"), "map.minigame");
  }
  if (state.map.layers.bounty) {
    add(payload.bounties, (row) => {
      const img = row.icon ? `<img src="${row.icon}" alt="" />` : "";
      return L.divIcon({ className: "", html: `<div class="pal-marker bounty-marker">${img}</div>`, iconSize: [30, 30], iconAnchor: [15, 15] });
    }, (row) => row.names?.[state.locale] || row.names?.en || row.bountyId || row.id, "map.bounty");
  }
  drawSpawnMarkers();
  drawRelicMarkers();
}

function drawSpawnMarkers() {
  if (!leafletMap) return;
  if (!spawnLayer) spawnLayer = L.layerGroup().addTo(leafletMap);
  spawnLayer.clearLayers();
  if (!(state.map.layers.spawn && state.map.palId)) return;
  const height = state.map.payload?.map?.bounds?.height || 8192;
  const points = [];
  (state.map.spawnPoints || []).forEach((spawn) => {
    if (spawn.px == null) return;
    const circle = L.circleMarker(latLngOf(spawn, height), { radius: 5, color: "#f87171", weight: 1, fillColor: "#f87171", fillOpacity: 0.55 });
    circle.bindPopup(popupHtml(palName(palOf(state.map.palId)), [[t("map.popup.category"), t("map.spawn")]]));
    spawnLayer.addLayer(circle);
    points.push(latLngOf(spawn, height));
  });
  if (points.length) leafletMap.fitBounds(points, { padding: [40, 40], maxZoom: 1 });
}

function drawRelicMarkers() {
  if (!leafletMap) return;
  if (!relicLayer) relicLayer = L.layerGroup().addTo(leafletMap);
  relicLayer.clearLayers();
  if (!(state.map.layers.relic && state.map.relicId)) return;
  const height = state.map.payload?.map?.bounds?.height || 8192;
  const points = [];
  const row = relicRows().find((item) => item.id === state.map.relicId);
  const pal = palOf(row?.palId || "");
  const img = pal.icon ? `<img src="${pal.icon}" alt="" />` : "";
  (state.map.relicPoints || []).forEach((relic) => {
    if (relic.px == null) return;
    const marker = L.marker(latLngOf(relic, height), {
      icon: L.divIcon({ className: "", html: `<div class="pal-marker relic-marker">${img}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] }),
      keyboard: false,
    });
    const title = relic.names?.[state.locale] || relic.names?.en || palName(pal) || state.map.relicId;
    marker.bindPopup(popupHtml(title, [[t("map.popup.category"), t("map.relic")]]));
    relicLayer.addLayer(marker);
    points.push(latLngOf(relic, height));
  });
  if (points.length) leafletMap.fitBounds(points, { padding: [40, 40], maxZoom: 1 });
}

async function refreshSpawnPoints() {
  if (!state.map.palId) {
    state.map.spawnPoints = [];
    drawSpawnMarkers();
    return;
  }
  const result = await api().get_pal_spawns({ mapId: state.map.id, palId: state.map.palId, time: state.map.time });
  state.map.spawnPoints = result.points || [];
  drawSpawnMarkers();
}

async function refreshRelicPoints() {
  if (!state.map.relicId) {
    state.map.relicPoints = [];
    drawRelicMarkers();
    return;
  }
  const result = await api().get_relic_points({ mapId: state.map.id, relicId: state.map.relicId });
  state.map.relicPoints = result.points || [];
  drawRelicMarkers();
}

async function loadMap() {
  if (!catalogReady()) {
    renderMap();
    return;
  }
  destroyMap();
  state.map.payload = await api().get_map_payload(state.map.id);
  $("page-subtitle").textContent = mapSummary();
  refreshPageActions();
  renderMap();
  if (state.map.palId) await refreshSpawnPoints();
  if (state.map.relicId) await refreshRelicPoints();
}

function languageOptions() {
  return [
    ["system", t("lang.system")],
    ["zh-CN", t("lang.zh")],
    ["ja", t("lang.ja")],
    ["en", t("lang.en")],
  ];
}

function closeSelectMenus() {
  document.querySelectorAll(".select.open").forEach((el) => {
    el.classList.remove("open");
    const menu = el.querySelector(".select-menu");
    if (menu) menu.remove();
  });
}

function mountLanguageSelect(host, value) {
  if (!host) return;
  const options = languageOptions();
  const current = options.find(([id]) => id === value) || options[0];
  host.dataset.value = current[0];
  host.innerHTML = `<button type="button" class="select-trigger"><span>${escapeHtml(current[1])}</span><i></i></button>`;
  host.querySelector(".select-trigger").onclick = (ev) => {
    ev.stopPropagation();
    const open = host.classList.contains("open");
    closeSelectMenus();
    if (open) return;
    host.classList.add("open");
    host.insertAdjacentHTML("beforeend", `<div class="select-menu">${options.map(([id, label]) =>
      `<button type="button" data-value="${id}" class="${id === host.dataset.value ? "active" : ""}">${escapeHtml(label)}</button>`
    ).join("")}</div>`);
    host.querySelector(".select-menu").onclick = async (menuEv) => {
      const btn = menuEv.target.closest("[data-value]");
      if (!btn) return;
      closeSelectMenus();
      if (btn.dataset.value !== state.preference) await applyLanguage(btn.dataset.value);
    };
  };
}

async function applyLanguage(choice) {
  applyBootstrap(await api().set_language(choice));
}

function applyBootstrap(boot) {
  state.strings = boot.strings || {};
  state.locale = boot.locale;
  state.preference = boot.preference;
  state.version = boot.version;
  state.status = boot.status || {};
  state.logo = boot.logo || state.logo;
  state.mapBackground = boot.mapBackground || state.mapBackground;
  state.uiIcons = boot.uiIcons || state.uiIcons;
  renderNav();
  showPage(state.page);
}

async function loadCatalogData() {
  const meta = await api().get_catalog_meta();
  state.pals = meta.pals || [];
  state.palById = Object.fromEntries(state.pals.map((pal) => [pal.id, pal]));
  const techs = await api().get_technologies();
  state.techs = techs.items || [];
  const items = await api().get_items();
  state.items = items.items || [];
}

async function pollStatus() {
  if (!api()) return;
  const previous = state.status || {};
  state.status = await api().get_status();
  updateSidebarStatus();
  const ready = catalogReady();
  const justFinished = previous.state === "extracting" && ready;
  if (ready && (!state.pals.length || justFinished)) {
    await loadCatalogData();
    const boot = await api().get_bootstrap();
    state.mapBackground = boot.mapBackground || state.mapBackground;
    if (state.page === "map") await loadMap();
    else if (state.page === "breeding") renderBreeding();
    else if (state.page === "paldex") renderPaldex();
    else if (state.page === "items") renderItems();
    else if (state.page === "technology") renderTechnology();
  } else if (state.page === "map" && ready && !state.map.payload) {
    await loadMap();
  }
  if (state.page === "overview") renderOverview();
  if (state.page === "settings" && (previous.state !== state.status.state || previous.error !== state.status.error)) renderSettings();
  if (!ready && ["breeding", "paldex", "items", "technology", "map"].includes(state.page) && previous.state !== state.status.state) {
    showPage(state.page);
  }
}

async function boot() {
  const ready = () => window.pywebview && window.pywebview.api;
  if (!ready()) {
    window.addEventListener("pywebviewready", boot, { once: true });
    return;
  }
  document.addEventListener("click", (ev) => {
    if (state.picker.open && !ev.target.closest(".picker-float, [data-open-picker]")) closePicker();
    if (state.techSelected && !ev.target.closest("#tech-detail, [data-tech]")) closeTechDetail();
    if ((state.paldex.selected || state.itemDex.selected) && !ev.target.closest("#dex-detail, [data-paldex], [data-item]")) {
      closeDexDetail();
      if (state.page === "paldex") renderPaldex();
      if (state.page === "items") renderItems();
    }
    if (!ev.target.closest(".select")) closeSelectMenus();
  });
  applyBootstrap(await api().get_bootstrap());
  await pollStatus();
  setInterval(pollStatus, 1500);
}

boot();
