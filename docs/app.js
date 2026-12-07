/* Indonesia Social Protection Targeting Monitor — static app.
   All numbers are precomputed (see build/export_static.py); this file only
   selects slices and renders. Mirrors the retired Streamlit app 1:1. */

"use strict";

const NAVY = "#1a3358", GOLD = "#c8a84b", CREAM = "#f5ecd2";
const PROGRAMS = ["PKH", "BPNT", "PBI", "PIP"];

const state = {
  year: "2025",
  pkh: 4, cond: true, bpnt: 4, pbi: 5, pip: 4,
  provProg: "PKH",
  distProv: "All", distSearch: "",
  mapProg: "PKH", mapErr: "EE", mapProv: "All",
  tab: "incid",
};

const yearData = {};   // year -> parsed year_YYYY.json
let GEO = null;        // geojson
let GEO_PCODES = null; // Set of pcodes in the geojson
const dirtyTabs = new Set();

const $ = (id) => document.getElementById(id);

// ── data access ───────────────────────────────────────────────────────────────
function Y() { return yearData[state.year]; }

function errKey(prog) {
  if (prog === "PKH") return `PKH_${state.pkh}_${state.cond ? 1 : 0}`;
  return `${prog}_${state[prog.toLowerCase()]}`;
}

function errSlice(prog) { return Y().err[errKey(prog)]; }

const fmtPct = (v) => (v == null ? "—" : v.toFixed(1) + "%");
const fmtNum = (v) => (v == null ? "—" : v.toFixed(1));
const fmtCnt = (v) => (v == null ? "—" : Math.round(v).toLocaleString("en-US"));

// ── loading ───────────────────────────────────────────────────────────────────
async function loadYear(year) {
  if (!yearData[year]) {
    const r = await fetch(`data/year_${year}.json`);
    yearData[year] = await r.json();
  }
  return yearData[year];
}

async function init() {
  const [geo] = await Promise.all([
    fetch("data/indonesia_adm2.geojson").then((r) => r.json()),
    loadYear(state.year),
  ]);
  GEO = geo;
  GEO_PCODES = new Set(GEO.features.map((f) => f.properties.pcode));
  $("loading").style.display = "none";
  bindControls();
  populateSelects();
  renderAll();
}

// ── controls ──────────────────────────────────────────────────────────────────
function bindControls() {
  for (const p of ["pkh", "bpnt", "pbi", "pip"]) {
    const el = $(`sl-${p}`);
    el.addEventListener("input", () => {
      state[p] = +el.value;
      $(`sl-${p}-val`).textContent = el.value;
      renderAll();
    });
  }
  $("cb-cond").addEventListener("change", (e) => { state.cond = e.target.checked; renderAll(); });

  document.querySelectorAll('#year-radio input').forEach((r) =>
    r.addEventListener("change", async () => {
      state.year = r.value;
      $("sidebar-year").textContent = `March ${r.value}`;
      await loadYear(r.value);
      populateSelects();
      renderAll();
    }));

  document.querySelectorAll('#prov-prog-radio input').forEach((r) =>
    r.addEventListener("change", () => { state.provProg = r.value; renderTab("prov"); }));
  document.querySelectorAll('#map-prog-radio input').forEach((r) =>
    r.addEventListener("change", () => { state.mapProg = r.value; renderTab("map"); }));
  document.querySelectorAll('#map-err-radio input').forEach((r) =>
    r.addEventListener("change", () => { state.mapErr = r.value; renderTab("map"); }));

  $("dist-prov-sel").addEventListener("change", (e) => { state.distProv = e.target.value; renderTab("dist"); });
  $("dist-search").addEventListener("input", (e) => { state.distSearch = e.target.value; renderTab("dist"); });
  $("map-prov-sel").addEventListener("change", (e) => { state.mapProv = e.target.value; renderTab("map"); });

  document.querySelectorAll("#tabbar button").forEach((b) =>
    b.addEventListener("click", () => {
      state.tab = b.dataset.tab;
      document.querySelectorAll("#tabbar button").forEach((x) => x.classList.toggle("active", x === b));
      document.querySelectorAll(".tab-panel").forEach((p) =>
        p.classList.toggle("active", p.id === `tab-${state.tab}`));
      if (dirtyTabs.has(state.tab)) renderTab(state.tab);
      window.dispatchEvent(new Event("resize")); // let plotly size newly-visible charts
    }));
}

function populateSelects() {
  const d = Y().dist;
  // District tab: provinces in prov-code order (first occurrence preserves order)
  const seen = new Set(), byCode = [];
  d.provname.forEach((n) => { if (!seen.has(n)) { seen.add(n); byCode.push(n); } });
  fillSelect($("dist-prov-sel"), ["All", ...byCode], state.distProv);
  // Map tab: alphabetical
  fillSelect($("map-prov-sel"), ["All", ...[...seen].sort()], state.mapProv);
}

function fillSelect(sel, options, current) {
  sel.innerHTML = "";
  for (const o of options) {
    const opt = document.createElement("option");
    opt.value = opt.textContent = o;
    sel.appendChild(opt);
  }
  sel.value = options.includes(current) ? current : "All";
  if (sel.value === "All") {
    if (sel.id === "dist-prov-sel") state.distProv = "All";
    if (sel.id === "map-prov-sel") state.mapProv = "All";
  }
}

// ── rendering ─────────────────────────────────────────────────────────────────
function renderAll() {
  renderNational();
  PROGRAMS.forEach(() => {});
  ["incid", "prov", "dist", "map", "method"].forEach((t) => dirtyTabs.add(t));
  renderTab(state.tab);
}

function renderTab(tab) {
  dirtyTabs.delete(tab);
  if (tab === "incid") renderIncidence();
  else if (tab === "prov") renderProvince();
  else if (tab === "dist") renderDistrict();
  else if (tab === "map") renderMap();
  else if (tab === "method") renderMethod();
}

function renderNational() {
  const cards = [];
  for (const kind of [0, 1]) { // 0 = EE row, 1 = IE row
    for (const prog of PROGRAMS) {
      const v = errSlice(prog).nat[kind];
      const lbl = `${kind ? "IE" : "EE"} ${prog}`;
      const cls = `nat-${prog.toLowerCase()}-${kind ? "ie" : "ee"}`;
      cards.push(`<div class="nat-card ${cls}"><div class="nat-lbl">${lbl}</div>` +
                 `<div class="nat-val">${fmtPct(v)}</div></div>`);
    }
  }
  $("nat-grid").innerHTML = cards.join("");
  const pkhLabel = `Decile 1–${state.pkh}` + (state.cond ? " + conditionality" : "");
  $("target-line").innerHTML =
    `Target — PKH: ${pkhLabel} &middot; BPNT: Decile 1–${state.bpnt} &middot; ` +
    `PBI: Decile 1–${state.pbi} &middot; PIP: Decile 1–${state.pip} + school-age ` +
    `&nbsp;·&nbsp; <span class="navy">Change target settings in the sidebar.</span>`;
  $("sidebar-year").textContent = `March ${state.year}`;
}

// ── Tab: Incidences ───────────────────────────────────────────────────────────
const INCID_TITLES = {
  PKH: "PKH — % of households receiving, by decile",
  BPNT: "BPNT — % of households receiving, by decile",
  PBI: "PBI — % of individuals receiving, by decile",
  PIP: "PIP — % of school-aged individuals receiving, by decile",
};

function renderIncidence() {
  const deciles = [...Array(10)].map((_, i) => i + 1);
  for (const prog of PROGRAMS) {
    const pct = Y().incidence[prog];
    const notPct = pct.map((v) => 100 - v);
    const layout = {
      barmode: "stack", height: 320,
      margin: { t: 40, b: 55, l: 40, r: 10 },
      yaxis: { range: [0, 100], ticksuffix: "%" },
      xaxis: { tickmode: "linear", dtick: 1, title: { text: "Welfare decile", font: { size: 12 } } },
      legend: { orientation: "h", y: -0.28, itemclick: false, itemdoubleclick: false },
      showlegend: true,
      title: { text: INCID_TITLES[prog], font: { size: 13 } },
      font: { family: "inherit", color: NAVY },
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    };
    if (prog === "PIP") {
      layout.annotations = [{ x: 10, y: 105, text: "School-aged only (age 6–27)",
        showarrow: false, font: { size: 10, color: "#888" }, xanchor: "right" }];
    }
    Plotly.react($(`incid-${prog.toLowerCase()}`), [
      { type: "bar", x: deciles, y: pct, name: "Receiving", marker: { color: NAVY },
        hovertemplate: "%{y:.1f}%<extra>Receiving</extra>" },
      { type: "bar", x: deciles, y: notPct, name: "Not receiving", marker: { color: CREAM },
        hovertemplate: "%{y:.1f}%<extra>Not receiving</extra>" },
    ], layout, { responsive: true, displaylogo: false });
  }
}

// ── Tab: Province ─────────────────────────────────────────────────────────────
function renderProvince() {
  const prog = state.provProg;
  const dim = Y().prov;
  const [ee, ie] = errSlice(prog).prov;

  const bar = (el, vals, title, xTitle, scale) => {
    const pairs = dim.provname.map((n, i) => [n, vals[i]])
      .sort((a, b) => (a[1] ?? -Infinity) - (b[1] ?? -Infinity));
    Plotly.react($(el), [{
      type: "bar", orientation: "h",
      y: pairs.map((p) => p[0]), x: pairs.map((p) => p[1]),
      marker: { color: pairs.map((p) => p[1]), colorscale: scale, showscale: false },
      hovertemplate: `%{y}<br>${xTitle}=%{x:.1f}<extra></extra>`,
    }], {
      height: 750, margin: { t: 40, l: 150, r: 10, b: 40 },
      title: { text: title, font: { size: 14 } },
      xaxis: { title: { text: xTitle, font: { size: 12 } } },
      yaxis: { tickfont: { size: 11 }, tickmode: "linear", dtick: 1, automargin: true },
      font: { color: NAVY },
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    }, { responsive: true, displaylogo: false });
  };
  bar("prov-ee-chart", ee, `Exclusion Error — ${prog} (%)`, "EE (%)",
      [[0, "#d6e0ef"], [1, NAVY]]);
  bar("prov-ie-chart", ie, `Inclusion Error — ${prog} (%)`, "IE (%)",
      [[0, CREAM], [1, GOLD]]);

  // Tables: rows in prov-code order (dim order), Kepulauan -> Kep.
  const shortName = (n) => n.replace(/Kepulauan/gi, "Kep.");
  const table = (el, kind) => {
    const head = `<tr><th>Province</th>` +
      PROGRAMS.map((p) => `<th class="num">${p}</th>`).join("") + `</tr>`;
    const cols = PROGRAMS.map((p) => errSlice(p).prov[kind]);
    const rows = dim.provname.map((n, i) =>
      `<tr><td>${shortName(n)}</td>` +
      cols.map((c) => `<td class="num">${fmtNum(c[i])}</td>`).join("") + `</tr>`);
    $(el).innerHTML = head + rows.join("");
  };
  table("prov-ee-table", 0);
  table("prov-ie-table", 1);
}

// ── Tab: District ─────────────────────────────────────────────────────────────
function renderDistrict() {
  const d = Y().dist;
  const slices = PROGRAMS.map((p) => errSlice(p).dist);
  let rx = null;
  if (state.distSearch) {
    try { rx = new RegExp(state.distSearch, "i"); }
    catch { rx = null; }
  }
  const rows = [];
  for (let i = 0; i < d.pcode.length; i++) {
    if (state.distProv !== "All" && d.provname[i] !== state.distProv) continue;
    if (state.distSearch) {
      const name = d.kabname[i];
      if (rx ? !rx.test(name) : !name.toLowerCase().includes(state.distSearch.toLowerCase())) continue;
    }
    const cells = slices.map((s) => fmtPct(s[0][i]) + "</td><td class='num'>" + fmtPct(s[1][i]));
    rows.push(`<tr><td>${d.provname[i]}</td><td>${d.kabname[i]}</td><td class="num">` +
              cells.join("</td><td class='num'>") + `</td></tr>`);
  }
  const head = `<tr><th>Province</th><th>District</th>` +
    PROGRAMS.map((p) => `<th class="num">EE_${p}</th><th class="num">IE_${p}</th>`).join("") + `</tr>`;
  $("dist-table").innerHTML = head + rows.join("");

  const unmapped = d.pcode.filter((p) => !GEO_PCODES.has(p)).length;
  $("dist-unmapped-note").textContent =
    unmapped ? `ℹ️ ${unmapped} districts not shown on map (new Papua provinces)` : "";
}

// ── Tab: Map ──────────────────────────────────────────────────────────────────
function renderMap() {
  const d = Y().dist;
  const s = errSlice(state.mapProg).dist;
  const kind = state.mapErr === "EE" ? 0 : 1;
  const pct = s[kind], cnt = s[kind + 2];
  const errLabel = state.mapErr === "EE" ? "Exclusion" : "Inclusion";
  const unitLabel = (state.mapProg === "PBI" || state.mapProg === "PIP") ? "individuals" : "HH";

  const idx = [];
  for (let i = 0; i < d.pcode.length; i++) {
    if (!GEO_PCODES.has(d.pcode[i])) continue;
    if (pct[i] == null) continue;
    if (state.mapProv !== "All" && d.provname[i] !== state.mapProv) continue;
    idx.push(i);
  }

  let zoom = 3.6, centerLat = -2.0, centerLon = 118.0;
  if (state.mapProv !== "All") {
    zoom = 6.5;
    const pcodes = new Set(idx.map((i) => d.pcode[i]));
    let lats = [], lons = [];
    for (const f of GEO.features) {
      if (!pcodes.has(f.properties.pcode)) continue;
      const g = f.geometry;
      const polys = g.type === "Polygon" ? [g.coordinates] : g.coordinates;
      for (const poly of polys) for (const ring of poly) for (const pt of ring) {
        lons.push(pt[0]); lats.push(pt[1]);
      }
    }
    if (lats.length) {
      centerLat = (Math.min(...lats) + Math.max(...lats)) / 2;
      centerLon = (Math.min(...lons) + Math.max(...lons)) / 2;
    }
  }

  const locations = idx.map((i) => d.pcode[i]);
  const custom = idx.map((i) => [d.provname[i], d.kabname[i]]);
  const mapLayout = (title, colorbar) => ({
    map: { style: "carto-positron", center: { lat: centerLat, lon: centerLon }, zoom },
    height: 560, margin: { r: 0, t: 36, l: 0, b: 0 },
    title: { text: title, font: { size: 15, color: NAVY } },
    coloraxis: null,
  });

  Plotly.react($("map-pct"), [{
    type: "choroplethmap", geojson: GEO, locations,
    featureidkey: "properties.pcode",
    z: idx.map((i) => pct[i]), zmin: 0, zmax: 100,
    colorscale: "RdYlGn", reversescale: true,
    marker: { opacity: 0.75, line: { width: 0.4, color: "#ffffff" } },
    customdata: custom.map((c, k) => [c[0], cnt[idx[k]]]),
    text: idx.map((i) => d.kabname[i]),
    hovertemplate: `<b>%{text}</b><br>Province=%{customdata[0]}<br>` +
      `Error (%%)=%{z:.1f}<br>${unitLabel}=%{customdata[1]:,.0f}<extra></extra>`,
    colorbar: { title: { text: "%" }, ticksuffix: "%" },
  }], mapLayout(`${errLabel} Error — ${state.mapProg} (%)`),
    { responsive: true, displaylogo: false });

  const cntVals = idx.map((i) => cnt[i]);
  const maxCnt = cntVals.length ? Math.max(...cntVals) : 1;
  Plotly.react($("map-cnt"), [{
    type: "choroplethmap", geojson: GEO, locations,
    featureidkey: "properties.pcode",
    z: cntVals, zmin: 0, zmax: maxCnt,
    colorscale: "YlOrRd",
    marker: { opacity: 0.75, line: { width: 0.4, color: "#ffffff" } },
    customdata: custom.map((c, k) => [c[0], pct[idx[k]]]),
    text: idx.map((i) => d.kabname[i]),
    hovertemplate: `<b>%{text}</b><br>Province=%{customdata[0]}<br>` +
      `${unitLabel}=%{z:,.0f}<br>Error (%%)=%{customdata[1]:.1f}<extra></extra>`,
    colorbar: { title: { text: unitLabel } },
  }], mapLayout(`${errLabel} Error — ${state.mapProg} (${unitLabel})`),
    { responsive: true, displaylogo: false });

  // Unmapped districts expander
  const um = [];
  for (let i = 0; i < d.pcode.length; i++) {
    if (GEO_PCODES.has(d.pcode[i])) continue;
    if (pct[i] == null) continue;
    um.push(`<tr><td>${d.provname[i]}</td><td>${d.kabname[i]}</td>` +
            `<td class="num">${fmtPct(pct[i])}</td></tr>`);
  }
  const box = $("map-unmapped");
  if (um.length) {
    box.style.display = "";
    $("map-unmapped-summary").textContent =
      `⚠️ ${um.length} districts not on map (new Papua provinces)`;
    $("map-unmapped-table").innerHTML =
      `<tr><th>Province</th><th>District</th><th class="num">${state.mapErr}_${state.mapProg}</th></tr>` +
      um.join("");
  } else {
    box.style.display = "none";
  }
}

// ── Tab: Methodology ──────────────────────────────────────────────────────────
const METHOD_VARS = {
  2024: { pkh: "R2203", bpnt: "R2208A2–A5", pip: "R616", sch1: "R610", sch2: "R612",
          hh: "~343,000", ind: "~1.21 million" },
  2023: { pkh: "R2203", bpnt: "R2208A2–A5", pip: "R616", sch1: "R610", sch2: "R612",
          hh: "~342,000", ind: "~1.22 million" },
  2025: { pkh: "R2002", bpnt: "R2006A2–A5", pip: "R619", sch1: "R611", sch2: "R613",
          hh: "~343,000", ind: "~1.17 million" },
  2026: { pkh: "R2002", bpnt: "R2006A2–A5", pip: "R619", sch1: "R610", sch2: "R612",
          hh: "~354,000", ind: "~1.19 million" },
};

// Susenas variable codes by survey year. 2023 and 2024 share the questionnaire
// numbering; the 2025 wave renumbered the social-protection and education blocks;
// the 2026 wave moved the education block back by one (R611/R613 -> R610/R612).
const VAR_ROWS = [
  ["Nominal household expenditure per capita", "Blok 4.3",  "KAPITA",     "KAPITA",     "KAPITA",     "KAPITA"],
  ["Household sampling weight",                "Blok 4.3",  "WERT",       "WERT",       "WERT",       "WERT"],
  ["Individual sampling weight (HH file)",     "Blok 4.3",  "WEIND",      "WEIND",      "WEIND",      "WEIND"],
  ["Person sampling weight (individual file)", "KOR IND",   "FWT",        "FWT",        "FWT",        "FWT"],
  ["Received PKH last year",                   "KOR RT",    "R2203",      "R2203",      "R2002",      "R2002"],
  ["Received BPNT (Jan this year / Oct–Dec last year)", "KOR RT",
                                                            "R2208A2–A5", "R2208A2–A5", "R2006A2–A5", "R2006A2–A5"],
  ["Received PBI health insurance subsidy",    "KOR IND",   "R1101_A",    "R1101_A",    "R1101_A",    "R1101_A"],
  ["Received PIP school assistance",           "KOR IND",   "R616",       "R616",       "R619",       "R619"],
  ["Age",                                      "KOR IND",   "R407",       "R407",       "R407",       "R407"],
  ["Currently in school",                      "KOR IND",   "R610",       "R610",       "R611",       "R610"],
  ["Highest school level attended",            "KOR IND",   "R612",       "R612",       "R613",       "R612"],
];
const VAR_YEARS = [2023, 2024, 2025, 2026];

function varTable(year) {
  const hi = (y) => (Number(y) === Number(year) ? ' class="yr-active"' : "");
  const head = VAR_YEARS.map((y) => `<th${hi(y)}>March ${y}</th>`).join("");
  const body = VAR_ROWS.map((r) => {
    const cells = VAR_YEARS.map((y, i) => `<td${hi(y)}><code>${r[2 + i]}</code></td>`).join("");
    return `<tr><td>${r[0]}</td><td>${r[1]}</td>${cells}</tr>`;
  }).join("\n");
  return `<table class="varmat">
<tr><th>Description</th><th>Source block</th>${head}</tr>
${body}
</table>`;
}

function frac(top, bot) {
  return `<span class="frac"><span class="top">${top}</span><span class="bot">${bot}</span></span>`;
}

function renderMethod() {
  const v = METHOD_VARS[state.year];
  const y = state.year;
  $("method-content").innerHTML = `
<div class="about">
<strong>About this dashboard</strong><br>
The National Economic Council (<em>Dewan Ekonomi Nasional</em> — DEN) is
<a href="https://dewanekonomi.go.id/profil/struktur-organisasi" target="_blank" rel="noopener">mandated</a>
to monitor and evaluate the Indonesian government's strategic programs, including social
protection programs. This dashboard is part of that monitoring effort, tracking
<strong>targeting accuracy</strong> — how well Indonesia's four main social protection programs
(PKH, BPNT, PBI, and PIP) reach their intended beneficiaries.
</div>

<details class="expander" open><summary>1. Data Source</summary><div class="exp-body">
<p><strong>Survey:</strong> Susenas Maret ${y} (National Socioeconomic Survey, March wave)<br>
<strong>Publisher:</strong> Badan Pusat Statistik (BPS)<br>
<strong>Coverage:</strong> National, representative at district level<br>
<strong>Sample:</strong></p>
<ul><li>Household file: ${v.hh} households</li><li>Individual file: ${v.ind} individuals</li></ul>
<p><strong>Key variables used:</strong></p>
${varTable(y)}
<p class="tbl-note"><em>Codes shaded in blue are those used for the year currently selected in the sidebar. The 2025 wave renumbered the social-protection (R22xx → R20xx) and education (R610/R612 → R611/R613, R616 → R619) blocks; 2023 and 2024 share the same numbering. The 2026 wave moved school participation and school level back to R610/R612; in 2026, R613 is grade/class.</em></p>
<p><em>Note: this dashboard is served entirely from precomputed aggregates; no
household- or individual-level microdata is distributed with it.</em></p>
</div></details>

<details class="expander" open><summary>2. Welfare Measure and Deciles</summary><div class="exp-body">
<p>Welfare is measured as <strong>real per-capita household expenditure</strong>, spatially
deflated to remove price differences across regions:</p>
<div class="formula">real PCE<sub>i</sub> = nominal PCE<sub>i</sub> × ${frac("z̄", "z<sub>p,u</sub>")}</div>
<p>where z̄ is the national mean poverty line (weighted by w<sub>i</sub>), and
z<sub>p,u</sub> is the province × urban/rural poverty line for the survey wave (published by BPS).</p>
<p><strong>Welfare deciles</strong> are then constructed by ranking real PCE with individual
sampling weight (<code>WEIND</code>) as the frequency weight, yielding population-representative
decile cut-offs. Decile 1 = poorest 10%; Decile 10 = richest 10%.</p>
</div></details>

<details class="expander" open><summary>3. Program Definitions and Eligibility Flags</summary><div class="exp-body">
<p><strong>PKH — Program Keluarga Harapan (Conditional Cash Transfer)</strong></p>
<p>A household is flagged as a PKH target if it falls within the selected welfare decile
threshold <strong>and</strong> (optionally) satisfies the PKH component eligibility
(<code>comp_pkh</code>): child aged ≤ 5, school-enrolled member at SD–SMA (school level 1–17)
aged ≤ 21, or elderly member aged &gt; 60. The sidebar checkbox enables or disables this demographic condition.</p>
<p>Receipt flag: <code>receive_pkh = 1</code> if <code>${v.pkh}</code> = 1 (received PKH last year).</p>
<hr>
<p><strong>BPNT — Bantuan Pangan Non Tunai (Food Voucher)</strong></p>
<p>A household is a BPNT target if it falls within the selected welfare decile threshold
(no additional demographic condition).</p>
<p>Receipt flag: <code>receive_bpnt = 1</code> if the household received BPNT in January of the
survey year or in October–December of the previous year (<code>${v.bpnt}</code>), covering the
typical quarterly distribution cycle.</p>
<hr>
<p><strong>PBI — Penerima Bantuan Iuran (Subsidized Health Insurance)</strong></p>
<p>An individual is a PBI target if they fall within the selected welfare decile threshold.
Unit of analysis: individual (weight <code>FWT</code>).</p>
<p>Receipt flag: <code>receive_pbi = 1</code> if <code>R1101_A</code> = "A" (government-subsidised BPJS Kesehatan).</p>
<hr>
<p><strong>PIP — Program Indonesia Pintar (School Assistance)</strong></p>
<p>An individual is a PIP target if they are school-aged (<code>pip_age = 1</code>, age 6–27)
and fall within the selected welfare decile threshold. Unit of analysis: individual
(weight <code>FWT</code>).</p>
<p>Receipt flag: <code>receive_pip = 1</code> if <code>${v.pip}</code> = 1.</p>
</div></details>

<details class="expander" open><summary>4. Targeting Error Formulas</summary><div class="exp-body">
<p>Let w<sub>i</sub> be the sampling weight, T<sub>i</sub> ∈ {0,1} the target indicator, and
R<sub>i</sub> ∈ {0,1} the receipt indicator for individual or household i.</p>
<p><strong>Exclusion Error (EE)</strong> — share of the target population <em>not</em> receiving the benefit:</p>
<div class="formula">EE = ${frac("Σ<sub>i</sub> w<sub>i</sub> · 1[T<sub>i</sub>=1, R<sub>i</sub>=0]",
                                  "Σ<sub>i</sub> w<sub>i</sub> · 1[T<sub>i</sub>=1]")}</div>
<p><strong>Inclusion Error (IE)</strong> — share of recipients who are <em>outside</em> the target population:</p>
<div class="formula">IE = ${frac("Σ<sub>i</sub> w<sub>i</sub> · 1[T<sub>i</sub>=0, R<sub>i</sub>=1]",
                                  "Σ<sub>i</sub> w<sub>i</sub> · 1[R<sub>i</sub>=1]")}</div>
<p>Both errors are expressed as percentages. A perfect program would have EE = 0
(no eligible person is missed) and IE = 0 (no ineligible person receives the benefit).</p>
<p><strong>Weights used:</strong></p>
<ul><li>PKH and BPNT: household weight <code>WERT</code> (<code>wh</code>)</li>
<li>PBI and PIP: individual weight <code>FWT</code> (<code>wi</code>)</li></ul>
</div></details>

<details class="expander"><summary>5. Default Target Parameters</summary><div class="exp-body">
<p>The sidebar sliders allow users to vary the welfare decile threshold for each program.
The defaults below reflect the programmes' stated targeting criteria:</p>
<table><tr><th>Program</th><th>Default decile threshold</th><th>Additional condition</th></tr>
<tr><td>PKH</td><td>Bottom 40% (decile ≤ 4)</td><td><code>comp_pkh = 1</code> (enabled by default)</td></tr>
<tr><td>BPNT</td><td>Bottom 40% (decile ≤ 4), as in the latest Kepmensos</td><td>None</td></tr>
<tr><td>PBI</td><td>Bottom 50% (decile ≤ 5)</td><td>None</td></tr>
<tr><td>PIP</td><td>Bottom 40% (decile ≤ 4)</td><td><code>pip_age = 1</code> (age 6–27, always applied)</td></tr>
</table>
</div></details>

<details class="expander"><summary>6. Geographic Coverage</summary><div class="exp-body">
<p>District-level estimates are mapped to BPS 2020 administrative boundaries
(514 districts/cities). The survey covers all 38 provinces.</p>
<p><strong>Unmatched districts:</strong> 26 districts in the new Papua provinces (created after
the 2020 boundary release — Pegunungan Bintang, Mappi, etc.) cannot be displayed on the
choropleth map but are included in all tabular outputs.</p>
<p><strong>Map join key:</strong> <code>pcode = "ID" + prov.zfill(2) + kab.zfill(2)</code>
(matching the ADM2 GeoJSON <code>pcode</code> property from OCHA/BPS).</p>
</div></details>`;
}

init();
