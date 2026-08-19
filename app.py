import streamlit as st
import pandas as pd
import plotly.express as px
import json
import base64
from pathlib import Path

import applib

_ROOT = Path(__file__).resolve().parent

@st.cache_resource
def _img_b64(path):
    with open(_ROOT / path, "rb") as f:
        return base64.b64encode(f.read()).decode()

st.set_page_config(
    page_title="Indonesia Social Protection Targeting Monitor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown("""
<style>
/* ── DEN brand colours ─────────────────────────────── */
:root {
    --den-navy: #1a3358;
    --den-gold: #c8a84b;
    --den-light: #f0f4f8;
}

/* Section subheaders */
h2, h3 { color: #1a3358 !important; margin-top: 0.4rem !important; }

/* Hide deploy/fork/settings buttons everywhere, but NOT the sidebar toggle */
#MainMenu { display: none !important; }
[data-testid="stToolbarActionButton"] { display: none !important; }
header[data-testid="stHeader"] {
    background: transparent !important;
    border-bottom: none !important;
}
/* Desktop: hide entire toolbar (sidebar is always pinned open, no toggle needed) */
@media (min-width: 769px) {
    [data-testid="stToolbar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    section[data-testid="stSidebar"] button { display: none !important; }
}

.block-container { padding-top: 0.5rem !important; }

/* Gold divider */
hr { border-top: 2px solid #c8a84b !important; margin: 0.4rem 0 !important; }

/* Metric cards */
div[data-testid="metric-container"] {
    background: #ffffff;
    border: 1px solid #dde4ef;
    border-top: 3px solid #c8a84b;
    border-radius: 6px;
    padding: 0.3rem 0.6rem;
    box-shadow: 0 1px 4px rgba(26,51,88,0.08);
}
div[data-testid="metric-container"] label {
    color: #1a3358 !important;
    font-weight: 600 !important;
    font-size: 0.75rem !important;
}
div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    color: #1a3358 !important;
    font-size: 1.25rem !important;
    font-weight: 700 !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #1a3358 !important;
}
section[data-testid="stSidebar"] > div:first-child {
    padding-top: 0.6rem !important;
}
section[data-testid="stSidebar"] * {
    color: #e8edf5 !important;
}
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #c8a84b !important;
}
section[data-testid="stSidebar"] hr {
    border-top: 1px solid rgba(200,168,75,0.35) !important;
}
section[data-testid="stSidebar"] .stSlider {
    margin-bottom: 0.1rem !important;
}
section[data-testid="stSidebar"] .stCheckbox {
    margin-bottom: 0.2rem !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    color: #1a3358;
    font-weight: 600;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: #c8a84b;
    border-bottom: 3px solid #c8a84b;
}

/* Hide Plotly modebar on mobile */
@media (max-width: 768px) {
    .modebar-container { display: none !important; }
}



/* Info boxes */
div[data-testid="stInfo"] {
    background: #eef3fa;
    border-left: 4px solid #1a3358;
}

/* National metrics responsive grid */
.nat-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.5rem;
    margin: 0.3rem 0;
}
.nat-card {
    background: #ffffff;
    border: 1px solid #dde4ef;
    border-top: 3px solid #c8a84b;
    border-radius: 6px;
    padding: 0.4rem 0.6rem;
    box-shadow: 0 1px 4px rgba(26,51,88,0.08);
}
.nat-lbl { color: #1a3358; font-weight: 600; font-size: 0.75rem; }
.nat-val { color: #1a3358; font-size: 1.25rem; font-weight: 700; }
/* Desktop: EE row then IE row */
.nat-pkh-ee  { order:1; } .nat-bpnt-ee { order:2; }
.nat-pbi-ee  { order:3; } .nat-pip-ee  { order:4; }
.nat-pkh-ie  { order:5; } .nat-bpnt-ie { order:6; }
.nat-pbi-ie  { order:7; } .nat-pip-ie  { order:8; }
/* Mobile: EE/IE paired per program */
@media (max-width: 768px) {
    .nat-grid { grid-template-columns: 1fr 1fr; }
    .nat-pkh-ee  { order:1; } .nat-pkh-ie  { order:2; }
    .nat-bpnt-ee { order:3; } .nat-bpnt-ie { order:4; }
    .nat-pbi-ee  { order:5; } .nat-pbi-ie  { order:6; }
    .nat-pip-ee  { order:7; } .nat-pip-ie  { order:8; }
}
</style>
""", unsafe_allow_html=True)

# ── Year selection (read state before data load) ───────────────────────────────
_yr_map  = {"March 2023": "2023", "March 2024": "2024", "March 2025": "2025"}
sel_year = _yr_map.get(st.session_state.get("year_sel", "March 2025"), "2025")

# ── Data loading (precomputed lookup tables — no microdata) ───────────────────
@st.cache_resource
def load_errors():
    return pd.read_parquet(_ROOT / "data" / "errors.parquet")

@st.cache_resource
def load_incidence():
    return pd.read_parquet(_ROOT / "data" / "incidence.parquet")

@st.cache_resource
def load_geo():
    with open(_ROOT / "data" / "indonesia_adm2.geojson", encoding="utf-8") as f:
        return json.load(f)

errors_store    = load_errors()
incidence_store = load_incidence()
geo             = load_geo()
GEO_PCODES = {f["properties"]["pcode"] for f in geo["features"]}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    _logo_sb = _img_b64("assets/den_logo.png")
    st.markdown(f"""
<div style="display:flex;align-items:center;gap:0.6rem;margin-top:-1rem;margin-bottom:0.5rem">
  <img src="data:image/png;base64,{_logo_sb}" width="52" style="flex-shrink:0">
  <div>
    <div style="font-size:0.62rem;font-weight:700;color:#c8a84b;line-height:1.2">
      Dewan Ekonomi Nasional
    </div>
    <div style="font-size:0.72rem;font-weight:700;color:#ffffff;line-height:1.3;margin-top:0.1rem">
      Indonesia Social Protection<br>Targeting Monitor
    </div>
  </div>
</div>
<hr style="border-top:1px solid rgba(200,168,75,0.35);margin:0 0 0.4rem 0">
""", unsafe_allow_html=True)
    st.markdown("<div style='font-size:0.8rem;font-weight:700;color:#c8a84b;margin-bottom:0.2rem'>Target Settings</div>",
                unsafe_allow_html=True)

    st.markdown("<div style='font-size:0.78rem;font-weight:600;margin-top:0.3rem'>PKH (Cash Transfer)</div>",
                unsafe_allow_html=True)
    pkh_decile   = st.slider("Bottom decile", 1, 10, 4, key="pkh_dec",
                             help="Households in decile 1 up to this value are PKH targets")
    use_comp_pkh = st.checkbox("Require household conditionality", value=True,
                               help="Household must have: child ≤5, school-enrolled member (SD–SMA), or elderly >60")

    st.markdown("<div style='font-size:0.78rem;font-weight:600;margin-top:0.3rem'>BPNT (Food Voucher)</div>",
                unsafe_allow_html=True)
    bpnt_decile  = st.slider("Bottom decile", 1, 10, 5, key="bpnt_dec")

    st.markdown("<div style='font-size:0.78rem;font-weight:600;margin-top:0.3rem'>PBI (Health Insurance)</div>",
                unsafe_allow_html=True)
    pbi_decile   = st.slider("Bottom decile", 1, 10, 5, key="pbi_dec")

    st.markdown("<div style='font-size:0.78rem;font-weight:600;margin-top:0.3rem'>PIP (School Assistance)</div>",
                unsafe_allow_html=True)
    pip_decile   = st.slider("Bottom decile", 1, 10, 4, key="pip_dec",
                             help="Target: school-aged individuals (pip_age=1) in selected deciles")

    st.markdown("<hr style='margin:0.4rem 0'>", unsafe_allow_html=True)
    st.caption(f"March {sel_year}")
    st.markdown("<div style='font-size:0.65rem;color:#6c757d;margin-top:0.2rem'>For inquiry, contact us at<br>arief.yusuf@dewanekonomi.go.id</div>", unsafe_allow_html=True)

# ── Derive frames from the precomputed store ──────────────────────────────────
_settings = dict(pkh_decile=pkh_decile, use_comp_pkh=use_comp_pkh,
                 bpnt_decile=bpnt_decile, pbi_decile=pbi_decile,
                 pip_decile=pip_decile)

nat_m   = applib.national(errors_store, sel_year, _settings)
prov_df = applib.geo_frame(errors_store, sel_year, _settings, "prov")
dist_df = applib.geo_frame(errors_store, sel_year, _settings, "dist")
dist_df["in_map"] = dist_df["pcode"].isin(GEO_PCODES)

# ── Page header ───────────────────────────────────────────────────────────────
_logo = _img_b64("assets/den_logo.png")
st.markdown(f"""
<div style="display:flex;align-items:center;gap:1rem;margin-bottom:0.3rem">
  <img src="data:image/png;base64,{_logo}" width="72" style="flex-shrink:0">
  <div>
    <div style="font-size:1.5rem;font-weight:700;color:#1a3358;line-height:1.2">
      Indonesia Social Protection Targeting Monitor
      <span style="font-size:0.65rem;font-weight:700;color:#1a3358;background:#f5ecd2;
                   border:1px solid #c8a84b;border-radius:3px;padding:0.1rem 0.4rem;
                   vertical-align:middle;letter-spacing:0.05em">BETA</span>
    </div>
    <div style="font-size:0.85rem;color:#c8a84b;font-weight:600;margin-top:0.15rem">
      Dewan Ekonomi Nasional
    </div>
  </div>
</div>""", unsafe_allow_html=True)

pkh_label = f"Decile 1–{pkh_decile}" + (" + conditionality" if use_comp_pkh else "")


# ── National metrics (2 rows: EE / IE) ───────────────────────────────────────
_yr_col, _nat_col = st.columns([3, 4])
with _yr_col:
    st.radio("Data year", ["March 2025", "March 2024", "March 2023"], key="year_sel",
             horizontal=True, label_visibility="collapsed")
with _nat_col:
    st.markdown("""<div style='padding-top:0.45rem;font-size:1rem;font-weight:700;color:#1a3358;text-align:right'>
<span style='display:inline-block;width:1.3em;height:0.9em;
             background:linear-gradient(#ce1126 50%,#ffffff 50%);
             border:1px solid #ccc;border-radius:2px;
             vertical-align:middle;margin-right:0.3em'></span>National</div>""",
                unsafe_allow_html=True)

st.markdown(f"""
<div class="nat-grid">
  <div class="nat-card nat-pkh-ee">
    <div class="nat-lbl">EE PKH</div><div class="nat-val">{nat_m['EE_PKH']:.1f}%</div></div>
  <div class="nat-card nat-bpnt-ee">
    <div class="nat-lbl">EE BPNT</div><div class="nat-val">{nat_m['EE_BPNT']:.1f}%</div></div>
  <div class="nat-card nat-pbi-ee">
    <div class="nat-lbl">EE PBI</div><div class="nat-val">{nat_m['EE_PBI']:.1f}%</div></div>
  <div class="nat-card nat-pip-ee">
    <div class="nat-lbl">EE PIP</div><div class="nat-val">{nat_m['EE_PIP']:.1f}%</div></div>
  <div class="nat-card nat-pkh-ie">
    <div class="nat-lbl">IE PKH</div><div class="nat-val">{nat_m['IE_PKH']:.1f}%</div></div>
  <div class="nat-card nat-bpnt-ie">
    <div class="nat-lbl">IE BPNT</div><div class="nat-val">{nat_m['IE_BPNT']:.1f}%</div></div>
  <div class="nat-card nat-pbi-ie">
    <div class="nat-lbl">IE PBI</div><div class="nat-val">{nat_m['IE_PBI']:.1f}%</div></div>
  <div class="nat-card nat-pip-ie">
    <div class="nat-lbl">IE PIP</div><div class="nat-val">{nat_m['IE_PIP']:.1f}%</div></div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style='margin-top:0.6rem;font-size:0.8rem;line-height:1.5'>
  <span style='color:#6c757d'><strong>EE</strong> = Exclusion Error or under-coverage (eligible but not receiving). <strong>IE</strong> = Inclusion Error or leakage (receiving but not eligible).</span><br>
  <span style='color:#c8a84b'>Target — PKH: {pkh_label} &middot; BPNT: Decile 1–{bpnt_decile} &middot;
  PBI: Decile 1–{pbi_decile} &middot; PIP: Decile 1–{pip_decile} + school-age &nbsp;·&nbsp; <strong><span style='color:#1a3358'>Change target settings in the sidebar.</span></strong></span>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_incid, tab_prov, tab_dist, tab_map, tab_method = st.tabs(["📊 Incidences", "🏙️ Province", "🗂️ District", "🗺️ Map", "📖 Methodology & Data"])

# ── Tab: Province ─────────────────────────────────────────────────────────────
with tab_prov:
    prog_prov = st.radio("Program", ["PKH", "BPNT", "PBI", "PIP"], horizontal=True, key="prog_prov")
    ee_col = f"EE_{prog_prov}"
    ie_col = f"IE_{prog_prov}"

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        fig_ee = px.bar(
            prov_df.sort_values(ee_col),
            x=ee_col, y="provname", orientation="h",
            title=f"Exclusion Error — {prog_prov} (%)",
            color=ee_col, color_continuous_scale=["#d6e0ef", "#1a3358"],
            labels={ee_col: "EE (%)", "provname": ""},
        )
        fig_ee.update_layout(height=750, coloraxis_showscale=False,
                             margin=dict(l=0), yaxis=dict(tickfont=dict(size=11), tickmode="linear", dtick=1))
        st.plotly_chart(fig_ee, width="stretch")

    with chart_col2:
        fig_ie = px.bar(
            prov_df.sort_values(ie_col),
            x=ie_col, y="provname", orientation="h",
            title=f"Inclusion Error — {prog_prov} (%)",
            color=ie_col, color_continuous_scale=["#f5ecd2", "#c8a84b"],
            labels={ie_col: "IE (%)", "provname": ""},
        )
        fig_ie.update_layout(height=750, coloraxis_showscale=False,
                             margin=dict(l=0), yaxis=dict(tickfont=dict(size=11), tickmode="linear", dtick=1))
        st.plotly_chart(fig_ie, width="stretch")

    base = prov_df[["prov", "provname", "EE_PKH", "IE_PKH", "EE_BPNT", "IE_BPNT",
                     "EE_PBI", "IE_PBI", "EE_PIP", "IE_PIP"]].copy().sort_values("prov")
    base["provname"] = base["provname"].str.replace("Kepulauan", "Kep.", case=False, regex=False)

    _num = st.column_config.NumberColumn(format="%.1f")
    _col_cfg = {
        "Province": st.column_config.TextColumn("Province"),
        "PKH": _num, "BPNT": _num, "PBI": _num, "PIP": _num,
    }
    ee_show = base[["provname", "EE_PKH", "EE_BPNT", "EE_PBI", "EE_PIP"]].rename(
        columns={"provname": "Province", "EE_PKH": "PKH", "EE_BPNT": "BPNT", "EE_PBI": "PBI", "EE_PIP": "PIP"})
    ie_show = base[["provname", "IE_PKH", "IE_BPNT", "IE_PBI", "IE_PIP"]].rename(
        columns={"provname": "Province", "IE_PKH": "PKH", "IE_BPNT": "BPNT", "IE_PBI": "PBI", "IE_PIP": "PIP"})

    st.markdown("**Exclusion Error — EE (%)**")
    st.dataframe(ee_show, width="stretch", hide_index=True, column_config=_col_cfg)
    st.markdown("**Inclusion Error — IE (%)**")
    st.dataframe(ie_show, width="stretch", hide_index=True, column_config=_col_cfg)

# ── Tab: District ─────────────────────────────────────────────────────────────
with tab_dist:
    col_filter, col_search = st.columns([2, 3])
    with col_filter:
        prov_order = dist_df[["prov", "provname"]].drop_duplicates().sort_values("prov")["provname"].tolist()
        prov_sel = st.selectbox("Filter by Province", ["All"] + prov_order)
    with col_search:
        kab_search = st.text_input("Search district name", placeholder="e.g. Bandung")

    d = dist_df.copy()
    if prov_sel != "All":
        d = d[d["provname"] == prov_sel]
    if kab_search:
        d = d[d["kabname"].str.contains(kab_search, case=False)]

    show_d_cols = ["prov", "kab", "provname", "kabname", "EE_PKH", "IE_PKH", "EE_BPNT", "IE_BPNT",
                   "EE_PBI", "IE_PBI", "EE_PIP", "IE_PIP"]
    show_d = d[show_d_cols].copy().sort_values(["prov", "kab"]).drop(columns=["prov", "kab"]).rename(
        columns={"provname": "Province", "kabname": "District"}
    )
    for col in show_d_cols[4:]:
        show_d[col] = show_d[col].map(lambda x: f"{x:.1f}%" if pd.notna(x) else "—")
    st.dataframe(show_d, width="stretch", hide_index=True)

    unmapped_count = (~dist_df["in_map"]).sum()
    if unmapped_count:
        st.caption(f"ℹ️ {unmapped_count} districts not shown on map (new Papua provinces)")

# ── Tab: Map ──────────────────────────────────────────────────────────────────
with tab_map:
    st.markdown("""
<div class="mobile-landscape-tip">
  🔄 For a better map experience, rotate your phone to <strong>landscape</strong> mode.
</div>
<style>
.mobile-landscape-tip {
    display: none;
    background: #eef3fa;
    border-left: 4px solid #1a3358;
    border-radius: 4px;
    padding: 0.5rem 0.8rem;
    font-size: 0.85rem;
    color: #1a3358;
    margin-bottom: 0.5rem;
}
@media (max-width: 768px) {
    .mobile-landscape-tip { display: block; }
}
</style>
""", unsafe_allow_html=True)
    map_col1, map_col2, map_col3 = st.columns([1, 1, 2])
    with map_col1:
        map_prog  = st.radio("Program", ["PKH", "BPNT", "PBI", "PIP"], horizontal=True, key="map_prog")
    with map_col2:
        map_error = st.radio("Error type", ["EE", "IE"], horizontal=True, key="map_err")
    with map_col3:
        map_prov_filter = st.selectbox("Zoom to Province",
                                       ["All"] + sorted(dist_df["provname"].unique()),
                                       key="map_prov")

    metric_pct = f"{map_error}_{map_prog}"
    metric_hh  = f"{map_error}_{map_prog}_hh"
    err_label  = "Exclusion" if map_error == "EE" else "Inclusion"
    unit_label = "individuals" if map_prog in ("PBI", "PIP") else "HH"

    map_data = dist_df[dist_df["in_map"]][
        ["pcode", "provname", "kabname", metric_pct, metric_hh]
    ].dropna(subset=[metric_pct])

    zoom, center_lat, center_lon = 3.6, -2.0, 118.0
    if map_prov_filter != "All":
        map_data = map_data[map_data["provname"] == map_prov_filter]
        zoom = 6.5
        # Compute center from GeoJSON bounding boxes of matching districts
        prov_pcodes = set(map_data["pcode"])
        lats, lons = [], []
        for f in geo["features"]:
            if f["properties"]["pcode"] in prov_pcodes:
                coords = f["geometry"]["coordinates"]
                rings = coords[0] if f["geometry"]["type"] == "Polygon" \
                        else [pt for part in coords for ring in part for pt in ring]
                lons.extend(c[0] for c in rings)
                lats.extend(c[1] for c in rings)
        if lats:
            center_lat = (min(lats) + max(lats)) / 2
            center_lon = (min(lons) + max(lons)) / 2

    def make_map(color_col, title, color_scale, range_col, colorbar_title, suffix=""):
        fig = px.choropleth_map(
            map_data,
            geojson=geo,
            locations="pcode",
            featureidkey="properties.pcode",
            color=color_col,
            color_continuous_scale=color_scale,
            range_color=range_col,
            map_style="carto-positron",
            zoom=zoom,
            center={"lat": center_lat, "lon": center_lon},
            opacity=0.75,
            hover_name="kabname",
            hover_data={"provname": True, "pcode": False,
                        metric_pct: ":.1f", metric_hh: ":,.0f"},
            labels={"provname": "Province", metric_pct: "Error (%)", metric_hh: unit_label},
            title=title,
        )
        fig.update_layout(
            height=560,
            margin={"r": 0, "t": 36, "l": 0, "b": 0},
            coloraxis_colorbar=dict(title=colorbar_title, ticksuffix=suffix),
        )
        return fig

    st.plotly_chart(
        make_map(metric_pct, f"{err_label} Error — {map_prog} (%)",
                 "RdYlGn_r", [0, 100], "%", "%"),
        width="stretch",
    )

    max_hh = int(map_data[metric_hh].max()) if not map_data.empty else 1
    st.plotly_chart(
        make_map(metric_hh, f"{err_label} Error — {map_prog} ({unit_label})",
                 "YlOrRd", [0, max_hh], unit_label),
        width="stretch",
    )

    unmapped = dist_df[~dist_df["in_map"]][["provname", "kabname", metric_pct]].dropna(subset=[metric_pct])
    if not unmapped.empty:
        with st.expander(f"⚠️ {len(unmapped)} districts not on map (new Papua provinces)"):
            show_u = unmapped.copy().rename(columns={"provname": "Province", "kabname": "District"})
            show_u[metric_pct] = show_u[metric_pct].map(lambda x: f"{x:.1f}%" if pd.notna(x) else "—")
            st.dataframe(show_u, width="stretch", hide_index=True)

# ── Tab: Incidences ───────────────────────────────────────────────────────────
with tab_incid:
    st.caption("Share of population receiving each program by welfare decile — national. Target settings in the sidebar do not apply here.")

    def stacked_chart(data, title, note=""):
        fig = px.bar(
            data.melt(id_vars="decile", value_vars=["pct", "not_pct"],
                      var_name="status", value_name="share"),
            x="decile", y="share", color="status",
            color_discrete_map={"pct": "#1a3358", "not_pct": "#f5ecd2"},
            labels={"decile": "Welfare decile", "share": "%", "status": ""},
            title=title,
            barmode="stack",
        )
        fig.update_layout(
            height=320,
            margin=dict(t=40, b=30, l=0, r=0),
            yaxis=dict(range=[0, 100], ticksuffix="%"),
            xaxis=dict(tickmode="linear", dtick=1),
            legend=dict(orientation="h", y=-0.2,
                        itemclick=False, itemdoubleclick=False),
            showlegend=True,
            title_font_size=13,
        )
        fig.for_each_trace(lambda t: t.update(
            name="Receiving" if t.name == "pct" else "Not receiving",
            hovertemplate="%{y:.1f}%<extra>%{fullData.name}</extra>"
        ))
        if note:
            fig.add_annotation(x=10, y=105, text=note, showarrow=False,
                               font=dict(size=10, color="#888"), xanchor="right")
        return fig

    st.markdown("<hr style='border:none;border-top:1px solid #c8a84b;margin:0.4rem 0'>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(stacked_chart(applib.incidence_frame(incidence_store, sel_year, "PKH"),
            "PKH — % of households receiving, by decile"), width="stretch")
    with col2:
        st.plotly_chart(stacked_chart(applib.incidence_frame(incidence_store, sel_year, "BPNT"),
            "BPNT — % of households receiving, by decile"), width="stretch")

    col3, col4 = st.columns(2)
    with col3:
        st.plotly_chart(stacked_chart(applib.incidence_frame(incidence_store, sel_year, "PBI"),
            "PBI — % of individuals receiving, by decile"), width="stretch")
    with col4:
        st.plotly_chart(stacked_chart(
            applib.incidence_frame(incidence_store, sel_year, "PIP"),
            "PIP — % of school-aged individuals receiving, by decile",
            note="School-aged only (age 6–27)"), width="stretch")


# ── Year-specific variable names for methodology ──────────────────────────────
if sel_year == "2024":
    _pkh_var, _bpnt_var, _pip_var = "R2203", "R2208A2–A5", "R616"
    _sch_var1, _sch_var2 = "R610", "R612"
    _hh_n, _ind_n = "~343,000", "~1.21 million"
elif sel_year == "2023":
    _pkh_var, _bpnt_var, _pip_var = "R2002", "R2006A2–A5", "R619"
    _sch_var1, _sch_var2 = "R611", "R613"
    _hh_n, _ind_n = "~342,000", "~1.22 million"
else:
    _pkh_var, _bpnt_var, _pip_var = "R2002", "R2006A2–A5", "R619"
    _sch_var1, _sch_var2 = "R611", "R613"
    _hh_n, _ind_n = "~343,000", "~1.17 million"

# ── Tab: Methodology & Data ───────────────────────────────────────────────────
with tab_method:
    st.markdown(f"""
<div style="border-left:4px solid #c8a84b;padding:0.6rem 1rem;background:#f8f5ec;
            border-radius:0 6px 6px 0;margin-bottom:1.2rem">
<strong style="color:#1a3358">About this dashboard</strong><br>
<span style="font-size:0.9rem">The National Economic Council (<em>Dewan Ekonomi Nasional</em> — DEN) is <a href="https://dewanekonomi.go.id/profil/struktur-organisasi" target="_blank" style="color:#c8a84b">mandated</a> to monitor and evaluate the Indonesian government's strategic programs, including social protection programs. This dashboard is part of that monitoring effort, tracking
<strong>targeting accuracy</strong> — how well Indonesia's four main social protection programs
(PKH, BPNT, PBI, and PIP) reach their intended beneficiaries.</span>
</div>
""", unsafe_allow_html=True)

    with st.expander("1. Data Source", expanded=True):
        st.markdown(f"""
**Survey:** Susenas Maret {sel_year} (National Socioeconomic Survey, March wave)
**Publisher:** Badan Pusat Statistik (BPS)
**Coverage:** National, representative at district level
**Sample:**
- Household file: {_hh_n} households
- Individual file: {_ind_n} individuals

**Key variables used:**

| Variable | Source block | Description |
|---|---|---|
| `KAPITA` | Blok 4.3 | Nominal household expenditure per capita |
| `WERT` | KOR RT | Household sampling weight |
| `WEIND` / `FWT` | KOR IND | Individual / person sampling weight |
| `{_pkh_var}` | KOR RT | Received PKH last year |
| `{_bpnt_var}` | KOR RT | Received BPNT (Jan this year / Oct–Dec last year) |
| `R1101_A` | KOR IND | Received PBI health insurance subsidy |
| `{_pip_var}` | KOR IND | Received PIP school assistance |
| `R407` | KOR IND | Age |
| `{_sch_var1}`, `{_sch_var2}` | KOR IND | Currently in school; highest school level attended |

*Note: this dashboard is served entirely from precomputed aggregates; no
household- or individual-level microdata is distributed with the app.*
""")

    with st.expander("2. Welfare Measure and Deciles", expanded=True):
        st.markdown(r"""
Welfare is measured as **real per-capita household expenditure**, spatially
deflated to remove price differences across regions:

$$\text{real PCE}_i = \text{nominal PCE}_i \;\times\; \frac{\bar{z}}{\,z_{p,u}\,}$$

where $\bar{z}$ is the national mean poverty line (weighted by $w_i$), and
$z_{p,u}$ is the province $\times$ urban/rural poverty line for the survey
wave (published by BPS).

**Welfare deciles** are then constructed by ranking real PCE with individual
sampling weight (`WEIND`) as the frequency weight, yielding population-
representative decile cut-offs.  Decile 1 = poorest 10%; Decile 10 = richest 10%.
""")

    with st.expander("3. Program Definitions and Eligibility Flags", expanded=True):
        st.markdown(f"""
**PKH — Program Keluarga Harapan (Conditional Cash Transfer)**

A household is flagged as a PKH target if it falls within the selected
welfare decile threshold **and** (optionally) satisfies the PKH component
eligibility (`comp_pkh`): child aged ≤ 5, school-enrolled member at SD–SMA
(school level 1–17), or elderly member aged > 60. The sidebar checkbox enables
or disables this demographic condition.

Receipt flag: `receive_pkh = 1` if `{_pkh_var}` = 1 (received PKH last year).

---

**BPNT — Bantuan Pangan Non Tunai (Food Voucher)**

A household is a BPNT target if it falls within the selected welfare decile
threshold (no additional demographic condition).

Receipt flag: `receive_bpnt = 1` if the household received BPNT in January
of the survey year or in October–December of the previous year (`{_bpnt_var}`),
covering the typical quarterly distribution cycle.

---

**PBI — Penerima Bantuan Iuran (Subsidized Health Insurance)**

An individual is a PBI target if they fall within the selected welfare decile
threshold. Unit of analysis: individual (weight `FWT`).

Receipt flag: `receive_pbi = 1` if `R1101_A` = "A" (government-subsidised BPJS Kesehatan).

---

**PIP — Program Indonesia Pintar (School Assistance)**

An individual is a PIP target if they are school-aged (`pip_age = 1`,
age 6–27) and fall within the selected welfare decile threshold.
Unit of analysis: individual (weight `FWT`).

Receipt flag: `receive_pip = 1` if `{_pip_var}` = 1.
""")

    with st.expander("4. Targeting Error Formulas", expanded=True):
        st.markdown(r"""
Let $w_i$ be the sampling weight, $T_i \in \{0,1\}$ the target indicator, and
$R_i \in \{0,1\}$ the receipt indicator for individual or household $i$.

**Exclusion Error (EE)** — share of the target population *not* receiving the benefit:

$$EE = \frac{\sum_i w_i \cdot \mathbf{1}[T_i=1,\; R_i=0]}{\sum_i w_i \cdot \mathbf{1}[T_i=1]}$$

**Inclusion Error (IE)** — share of recipients who are *outside* the target population:

$$IE = \frac{\sum_i w_i \cdot \mathbf{1}[T_i=0,\; R_i=1]}{\sum_i w_i \cdot \mathbf{1}[R_i=1]}$$

Both errors are expressed as percentages.  A perfect program would have
EE = 0 (no eligible person is missed) and IE = 0 (no ineligible person
receives the benefit).

**Weights used:**
- PKH and BPNT: household weight `WERT` (`wh`)
- PBI and PIP: individual weight `FWT` (`wi`)
""")

    with st.expander("5. Default Target Parameters", expanded=False):
        st.markdown("""
The sidebar sliders allow users to vary the welfare decile threshold for
each program.  The defaults below reflect the programmes' stated targeting
criteria:

| Program | Default decile threshold | Additional condition |
|---|---|---|
| PKH | Bottom 40% (decile ≤ 4) | `comp_pkh = 1` (enabled by default) |
| BPNT | Bottom 50% (decile ≤ 5) | None |
| PBI | Bottom 50% (decile ≤ 5) | None |
| PIP | Bottom 40% (decile ≤ 4) | `pip_age = 1` (age 6–27, always applied) |
""")

    with st.expander("6. Geographic Coverage", expanded=False):
        st.markdown("""
District-level estimates are mapped to BPS 2020 administrative boundaries
(514 districts/cities).  The survey covers all 38 provinces.

**Unmatched districts:** 26 districts in the new Papua provinces (created
after the 2020 boundary release — Pegunungan Bintang, Mappi, etc.) cannot
be displayed on the choropleth map but are included in all tabular outputs.

**Map join key:** `pcode = "ID" + prov.zfill(2) + kab.zfill(2)`
(matching the ADM2 GeoJSON `pcode` property from OCHA/BPS).
""")

    st.markdown("---")
    st.caption(
        "Dashboard developed for the National Economic Council (Dewan Ekonomi Nasional). "
        "Source code and methodology based on Susenas Maret processing scripts. "
        "All figures are precomputed from Susenas microdata; the app itself contains no microdata."
    )
