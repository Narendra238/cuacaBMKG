"""
Dashboard Prakiraan Cuaca BMKG Indonesia (Sabang - Merauke)
Menampilkan peta interaktif Indonesia, pencarian seluruh desa/kelurahan (83.000+ kode adm4),
animasi kondisi cuaca dinamis, serta grafik prakiraan 3 hari ke depan.
"""

import time
import urllib.parse
from datetime import datetime

import folium
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

from wilayah_data import (
    KOTA_REFERENSI_PETA,
    load_wilayah_database,
    resolve_map_click_to_adm4,
    search_wilayah,
)
from weather_animations import build_animated_weather_html

# ---------------------------------------------------------------------------
# KONFIGURASI HALAMAN
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Prakiraan Cuaca BMKG Indonesia",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 3.6rem;
        padding-bottom: 2rem;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.35rem !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        line-height: 1.3 !important;
    }
    [data-testid="stMetricLabel"] {
        white-space: normal !important;
        overflow: visible !important;
    }
    .page-title {
        font-size: 1.45rem;
        font-weight: 700;
        margin-bottom: 2px;
    }
    .page-subtitle {
        font-size: 0.88rem;
        color: #64748b;
        margin-bottom: 16px;
    }
    .timeline-scroll {
        display: flex;
        gap: 10px;
        overflow-x: auto;
        padding: 8px 2px 14px 2px;
        scrollbar-width: thin;
    }
    .slot-card {
        min-width: 128px;
        background: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 10px;
        text-align: left;
        color: #f8fafc;
    }
    .slot-card.active-slot {
        border: 2px solid #0284c7;
        background: #1e293b;
    }
    .slot-time {
        font-size: 0.78rem;
        font-weight: 700;
        color: #38bdf8;
    }
    .slot-date {
        font-size: 0.7rem;
        color: #94a3b8;
        margin-bottom: 6px;
    }
    .slot-temp {
        font-size: 1.25rem;
        font-weight: 700;
        margin: 4px 0 2px 0;
        color: #ffffff;
    }
    .slot-desc {
        font-size: 0.75rem;
        font-weight: 500;
        color: #e2e8f0;
        min-height: 2.1em;
    }
    .slot-meta {
        font-size: 0.7rem;
        color: #94a3b8;
        margin-top: 6px;
        border-top: 1px solid rgba(255,255,255,0.08);
        padding-top: 5px;
        line-height: 1.4;
    }
    .footer-note {
        margin-top: 20px;
        padding-top: 12px;
        border-top: 1px solid rgba(148, 163, 184, 0.25);
        font-size: 0.8rem;
        color: #64748b;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# LOAD DATABASE WILAYAH (83.000+ DESA/KELURAHAN SABANG - MERAUKE)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Memuat indeks kode wilayah Indonesia (Sabang - Merauke)...")
def get_wilayah_db() -> dict:
    return load_wilayah_database()


wilayah_db = get_wilayah_db()


# ---------------------------------------------------------------------------
# PENGAMBILAN DATA API BMKG DENGAN CACHING 1 JAM
# ---------------------------------------------------------------------------
def _try_fetch_adm4(adm4_code: str) -> dict | None:
    url = f"https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={adm4_code.strip()}"#API dari BMKG
    headers = {
        "Accept": "application/json",
        "User-Agent": "BMKG-Streamlit-Weather-Dashboard/1.0",
    }
    resp = requests.get(url, headers=headers, timeout=12)
    if resp.status_code == 200:
        payload = resp.json()
        if payload and "data" in payload and payload["data"] and "lokasi" in payload:
            return payload
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_bmkg_forecast(adm4_code: str) -> tuple[dict | None, str | None]:
    code = adm4_code.strip()
    try:
        data = _try_fetch_adm4(code)
        if data:
            return data, None

        parts = code.split(".")
        if len(parts) == 4:
            prefix = ".".join(parts[:3])
            sibling_codes = [d["adm4"] for d in wilayah_db["desa_list"] if d["adm3"] == prefix][:6]
            candidates = sibling_codes + [
                f"{prefix}.{s}" for s in ("1001", "2001", "1002", "2002", "1003", "2003", "1004", "2005")
            ]
            seen = {code}
            for alt_code in candidates:
                if alt_code not in seen:
                    seen.add(alt_code)
                    data = _try_fetch_adm4(alt_code)
                    if data:
                        return data, None

        return None, f"Data cuaca untuk kode wilayah {code} tidak tersedia di server BMKG."
    except requests.exceptions.Timeout:
        return None, "Koneksi ke server BMKG habis waktu (timeout)."
    except Exception as exc:
        return None, f"Gagal mengambil data BMKG: {exc}"


def flatten_forecasts(api_payload: dict) -> list[dict]:
    slots = []
    try:
        cuaca_groups = api_payload.get("data", [])[0].get("cuaca", [])
        for day_group in cuaca_groups:
            if isinstance(day_group, list):
                for item in day_group:
                    if isinstance(item, dict):
                        slots.append(item)
            elif isinstance(day_group, dict):
                slots.append(day_group)
    except Exception:
        pass
    return slots


# ---------------------------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------------------------
if "selected_adm4" not in st.session_state:
    st.session_state.selected_adm4 = "33.01.12.2005"  # Karangpucung, Cilacap[Contoh Aja]
if "clicked_coords" not in st.session_state:
    st.session_state.clicked_coords = None
if "distance_from_click" not in st.session_state:
    st.session_state.distance_from_click = None
if "last_map_click_sig" not in st.session_state:
    st.session_state.last_map_click_sig = None
if "slot_idx" not in st.session_state:
    st.session_state.slot_idx = 0


# ---------------------------------------------------------------------------
# SIDEBAR: PENCARIAN DESA/KECAMATAN/KOTA (SABANG - MERAUKE)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.subheader("Pencarian Wilayah")

    search_query = st.text_input(
        "Cari Desa / Kecamatan / Kab / Kota",
        value="",
        placeholder="Ketik misal: karangpucung, sabang, merauke...",
    )

    if search_query.strip():
        matches = search_wilayah(wilayah_db, search_query.strip(), limit=80)
        if matches:
            st.caption(f"Ditemukan {len(matches)} wilayah yang cocok:")

            # Tentukan index jika selected_adm4 ada di dalam hasil pencarian
            match_idx = 0
            for idx, m_item in enumerate(matches):
                if m_item["adm4"] == st.session_state.selected_adm4:
                    match_idx = idx
                    break

            def on_search_select():
                chosen = st.session_state.search_result_select
                if chosen and chosen["adm4"] != st.session_state.selected_adm4:
                    st.session_state.selected_adm4 = chosen["adm4"]
                    st.session_state.clicked_coords = None
                    st.session_state.distance_from_click = None
                    st.session_state.slot_idx = 0

            chosen_item = st.selectbox(
                "Pilih hasil pencarian",
                options=matches,
                index=match_idx,
                format_func=lambda x: x["label"],
                key="search_result_select",
                on_change=on_search_select,
            )

            if st.button("Tampilkan Cuaca Wilayah Ini", width="stretch"):
                st.session_state.selected_adm4 = chosen_item["adm4"]
                st.session_state.clicked_coords = None
                st.session_state.distance_from_click = None
                st.session_state.slot_idx = 0
                st.rerun()
        else:
            st.warning("Wilayah tidak ditemukan. Coba kata kunci lain.")

    st.divider()
    st.subheader("Telusuri Wilayah Berjenjang")

    # Ambil wilayah aktif saat ini untuk default nilai filter berjenjang
    curr_entry = wilayah_db["by_adm4"].get(st.session_state.selected_adm4)
    default_adm1 = curr_entry["adm1"] if curr_entry else "33"
    default_adm2 = curr_entry["adm2"] if curr_entry else "33.01"
    default_adm3 = curr_entry["adm3"] if curr_entry else "33.01.12"

    prov_codes = sorted(wilayah_db["provinsi"].keys())
    prov_idx = prov_codes.index(default_adm1) if default_adm1 in prov_codes else 0
    sel_adm1 = st.selectbox(
        "Provinsi",
        options=prov_codes,
        index=prov_idx,
        format_func=lambda c: f"{wilayah_db['provinsi'][c]} ({c})",
    )

    kab_codes = sorted([k for k in wilayah_db["kabkota"].keys() if k.startswith(sel_adm1 + ".")])
    kab_idx = kab_codes.index(default_adm2) if default_adm2 in kab_codes else 0
    sel_adm2 = st.selectbox(
        "Kabupaten / Kota",
        options=kab_codes,
        index=kab_idx,
        format_func=lambda c: f"{wilayah_db['kabkota'][c]} ({c})",
    )

    kec_codes = sorted([k for k in wilayah_db["kecamatan"].keys() if k.startswith(sel_adm2 + ".")])
    kec_idx = kec_codes.index(default_adm3) if default_adm3 in kec_codes else 0
    sel_adm3 = st.selectbox(
        "Kecamatan",
        options=kec_codes,
        index=kec_idx,
        format_func=lambda c: f"{wilayah_db['kecamatan'][c]} ({c})",
    )

    desa_in_kec = [d for d in wilayah_db["desa_list"] if d["adm3"] == sel_adm3]
    desa_idx = 0
    for idx, d_item in enumerate(desa_in_kec):
        if d_item["adm4"] == st.session_state.selected_adm4:
            desa_idx = idx
            break

    sel_desa = st.selectbox(
        "Desa / Kelurahan (adm4)",
        options=desa_in_kec,
        index=desa_idx,
        format_func=lambda d: f"{d['desa']} ({d['adm4']})",
    )

    if st.button("Pilih Wilayah Berjenjang", width="stretch"):
        if sel_desa:
            st.session_state.selected_adm4 = sel_desa["adm4"]
            st.session_state.clicked_coords = None
            st.session_state.distance_from_click = None
            st.session_state.slot_idx = 0
            st.rerun()

    st.divider()
    st.subheader("Pengaturan Peta")
    map_tile_style = st.radio(
        "Tema Peta Dasar",
        options=["OpenStreetMap (Terang)", "Esri World Imagery (Satelit)"],
        index=0,
    )


# ---------------------------------------------------------------------------
# AMBIL DATA CUACA BMKG
# ---------------------------------------------------------------------------
bmkg_payload, bmkg_error = fetch_bmkg_forecast(st.session_state.selected_adm4)

if bmkg_error or not bmkg_payload:
    st.error(bmkg_error or "Gagal memuat data prakiraan cuaca BMKG.")
    st.stop()

lokasi_info = bmkg_payload.get("lokasi", {})
forecast_slots = flatten_forecasts(bmkg_payload)

if not forecast_slots:
    st.warning("Data prakiraan cuaca kosong untuk wilayah ini.")
    st.stop()

if st.session_state.slot_idx >= len(forecast_slots):
    st.session_state.slot_idx = 0


# ---------------------------------------------------------------------------
# HEADER RINGKAS & INFORMATIF
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="page-title">Prakiraan Cuaca BMKG Indonesia</div>
    <div class="page-subtitle">
      Menampilkan data wilayah: <strong>{lokasi_info.get('desa')}, Kec. {lokasi_info.get('kecamatan')}, {lokasi_info.get('kotkab')}, {lokasi_info.get('provinsi')}</strong>
      (Kode Wilayah: <code>{lokasi_info.get('adm4')}</code>)
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# LAYOUT 2 KOLOM: PETA INDONESIA & ANIMASI CUACA
# ---------------------------------------------------------------------------
col_map, col_anim = st.columns([1.05, 1.15], gap="large")

with col_map:
    st.subheader("Peta Wilayah Indonesia")
    st.caption("Klik titik mana saja pada peta untuk memuat prakiraan cuaca wilayah tersebut.")

    if "Satelit" in map_tile_style:
        tiles = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        attr = "Tiles &copy; Esri"
    else:
        tiles = "OpenStreetMap"
        attr = "&copy; OpenStreetMap contributors"

    active_lat = float(lokasi_info.get("lat", -2.5))
    active_lon = float(lokasi_info.get("lon", 118.0))

    m = folium.Map(
        location=[active_lat, active_lon],
        zoom_start=6,
        tiles=tiles,
        attr=attr,
        control_scale=True,
    )

    # Titik referensi kota di seluruh Indonesia
    for w in KOTA_REFERENSI_PETA:
        if w["adm4"] == lokasi_info.get("adm4"):
            continue
        folium.CircleMarker(
            location=[w["lat"], w["lon"]],
            radius=5,
            color="#0284c7",
            fill=True,
            fill_color="#0ea5e9",
            fill_opacity=0.8,
            weight=1.5,
            tooltip=f"{w['nama']} ({w['provinsi']})",
        ).add_to(m)

    # Marker untuk wilayah yang sedang aktif
    curr_slot = forecast_slots[st.session_state.slot_idx]
    active_tooltip = (
        f"<b>{lokasi_info.get('desa')}, Kec. {lokasi_info.get('kecamatan')}</b><br>"
        f"{lokasi_info.get('kotkab')}, {lokasi_info.get('provinsi')} ({lokasi_info.get('adm4')})<br>"
        f"Cuaca: {curr_slot.get('weather_desc')} | Suhu: {curr_slot.get('t')}&deg;C"
    )
    folium.CircleMarker(
        location=[active_lat, active_lon],
        radius=12,
        color="#dc2626",
        fill=True,
        fill_color="#ef4444",
        fill_opacity=0.45,
        weight=2,
    ).add_to(m)
    folium.Marker(
        location=[active_lat, active_lon],
        tooltip=folium.Tooltip(active_tooltip, sticky=True),
        icon=folium.Icon(color="red"),
    ).add_to(m)

    map_event = st_folium(
        m,
        width=None,
        height=430,
        returned_objects=["last_clicked", "last_object_clicked"],
        key="indonesia_weather_map",
    )

    clicked_point = None
    if map_event:
        if map_event.get("last_object_clicked"):
            clicked_point = map_event["last_object_clicked"]
        elif map_event.get("last_clicked"):
            clicked_point = map_event["last_clicked"]

    if clicked_point and "lat" in clicked_point and "lng" in clicked_point:
        clat = float(clicked_point["lat"])
        clon = float(clicked_point["lng"])
        click_sig = f"{clat:.5f},{clon:.5f}"

        if click_sig != st.session_state.last_map_click_sig:
            st.session_state.last_map_click_sig = click_sig
            resolved_adm4, dist_km = resolve_map_click_to_adm4(wilayah_db, clat, clon)
            st.session_state.selected_adm4 = resolved_adm4
            st.session_state.clicked_coords = (clat, clon)
            st.session_state.distance_from_click = dist_km
            st.session_state.slot_idx = 0
            st.rerun()


with col_anim:
    st.subheader("Prakiraan & Animasi Kondisi Cuaca")

    ctrl_col1, ctrl_col2 = st.columns([3.2, 1.3], gap="small")

    def format_slot_label(idx: int) -> str:
        s = forecast_slots[idx]
        ldt = s.get("local_datetime", "")
        try:
            dt_obj = datetime.strptime(ldt[:19], "%Y-%m-%d %H:%M:%S")
            return f"{dt_obj.strftime('%d %b %Y, %H:%M')} — {s.get('weather_desc')} ({s.get('t')}°C)"
        except Exception:
            return f"{ldt} — {s.get('weather_desc')} ({s.get('t')}°C)"

    with ctrl_col1:
        selected_slot_idx = st.selectbox(
            "Waktu Prakiraan",
            options=list(range(len(forecast_slots))),
            index=st.session_state.slot_idx,
            format_func=format_slot_label,
            label_visibility="collapsed",
        )
        if selected_slot_idx != st.session_state.slot_idx:
            st.session_state.slot_idx = selected_slot_idx

    with ctrl_col2:
        play_timelapse = st.button("Putar Time-Lapse", width="stretch")

    anim_placeholder = st.empty()

    if play_timelapse:
        max_steps = min(10, len(forecast_slots))
        for step_i in range(max_steps):
            slot_data = forecast_slots[step_i]
            html_scene = build_animated_weather_html(
                lokasi=lokasi_info,
                forecast=slot_data,
                distance_km=st.session_state.distance_from_click,
            )
            with anim_placeholder:
                components.html(html_scene, height=362, scrolling=False)
            time.sleep(1.1)
        st.session_state.slot_idx = 0
        st.rerun()
    else:
        active_forecast = forecast_slots[st.session_state.slot_idx]
        html_scene = build_animated_weather_html(
            lokasi=lokasi_info,
            forecast=active_forecast,
            distance_km=st.session_state.distance_from_click,
        )
        with anim_placeholder:
            components.html(html_scene, height=362, scrolling=False)

    temps = [float(s.get("t", 0)) for s in forecast_slots if s.get("t") is not None]
    hus = [float(s.get("hu", 0)) for s in forecast_slots if s.get("hu") is not None]
    rain_total = sum(float(s.get("tp", 0) or 0) for s in forecast_slots)
    max_ws = max((float(s.get("ws", 0) or 0) for s in forecast_slots), default=0.0)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Rentang Suhu (3 Hari)", f"{min(temps):.0f}°C - {max(temps):.0f}°C")
    m2.metric("Rata-rata Kelembapan", f"{sum(hus)/len(hus):.0f}%")
    m3.metric("Akumulasi Curah Hujan", f"{rain_total:.1f} mm")
    m4.metric("Angin Maksimum", f"{max_ws:.1f} km/jam")


# ---------------------------------------------------------------------------
# JADWAL PRAKIRAAN PER 3 JAM [PREDIKSI]
# ---------------------------------------------------------------------------
st.divider()
st.subheader(f"Jadwal Prakiraan Cuaca Per 3 Jam — {lokasi_info.get('desa')}, {lokasi_info.get('kotkab')}")

cards_html = ['<div class="timeline-scroll">']
for idx, slot in enumerate(forecast_slots):
    ldt = slot.get("local_datetime", "")
    time_str = ldt[11:16] if len(ldt) >= 16 else ldt
    date_str = ldt[:10]
    try:
        dt_obj = datetime.strptime(ldt[:19], "%Y-%m-%d %H:%M:%S")
        hari_map = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
        bulan_map = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
        date_str = f"{hari_map[dt_obj.weekday()]}, {dt_obj.day} {bulan_map[dt_obj.month]}"
        time_str = dt_obj.strftime("%H:%M")
    except Exception:
        pass

    active_cls = "active-slot" if idx == st.session_state.slot_idx else ""
    tp_val = float(slot.get("tp", 0) or 0)

    cards_html.append(
        f'<div class="slot-card {active_cls}">'
        f'<div class="slot-time">{time_str}</div>'
        f'<div class="slot-date">{date_str}</div>'
        f'<div class="slot-temp">{slot.get("t", "--")}&deg;C</div>'
        f'<div class="slot-desc">{slot.get("weather_desc", "-")}</div>'
        f'<div class="slot-meta">'
        f'Kelembapan: {slot.get("hu", "--")}%<br>'
        f'Hujan: {tp_val:.1f} mm<br>'
        f'Angin: {slot.get("ws", 0)} km/j ({slot.get("wd", "-")})'
        f'</div>'
        f'</div>'
    )
cards_html.append("</div>")
st.markdown("".join(cards_html), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# GRAFIK & TABEL DATA PRAKIRAAN[PREDIKSI]
# ---------------------------------------------------------------------------
st.subheader("Grafik Tren & Data Prakiraan")

df_forecast = pd.DataFrame(forecast_slots)
df_forecast["local_dt"] = pd.to_datetime(df_forecast["local_datetime"], errors="coerce")
df_forecast["tp"] = pd.to_numeric(df_forecast.get("tp", 0), errors="coerce").fillna(0.0)
df_forecast["t"] = pd.to_numeric(df_forecast.get("t", 0), errors="coerce")
df_forecast["hu"] = pd.to_numeric(df_forecast.get("hu", 0), errors="coerce")
df_forecast["ws"] = pd.to_numeric(df_forecast.get("ws", 0), errors="coerce")
df_forecast["tcc"] = pd.to_numeric(df_forecast.get("tcc", 0), errors="coerce")

tab_suhu, tab_angin, tab_tabel = st.tabs([
    "Suhu & Kelembapan",
    "Curah Hujan, Angin & Tutupan Awan",
    "Tabel Data",
])

with tab_suhu:
    fig_th = make_subplots(specs=[[{"secondary_y": True}]])
    fig_th.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["t"],
            name="Suhu Udara (°C)",
            mode="lines+markers",
            line=dict(color="#ea580c", width=3, shape="spline"),
            marker=dict(size=6, color="#ea580c"),
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Suhu: %{y}°C<extra></extra>",
        ),
        secondary_y=False,
    )
    fig_th.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["hu"],
            name="Kelembapan (%)",
            mode="lines+markers",
            line=dict(color="#0284c7", width=2.5, dash="dot", shape="spline"),
            marker=dict(size=6, color="#0284c7"),
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Kelembapan: %{y}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig_th.update_layout(
        height=340,
        margin=dict(l=20, r=20, t=25, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.03)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_th.update_yaxes(title_text="Suhu (°C)", secondary_y=False)
    fig_th.update_yaxes(title_text="Kelembapan (%)", secondary_y=True, range=[30, 105])
    st.plotly_chart(fig_th, width="stretch")

with tab_angin:
    fig_rw = make_subplots(specs=[[{"secondary_y": True}]])
    fig_rw.add_trace(
        go.Bar(
            x=df_forecast["local_dt"],
            y=df_forecast["tp"],
            name="Curah Hujan (mm)",
            marker_color="rgba(2, 132, 199, 0.65)",
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Curah Hujan: %{y} mm<extra></extra>",
        ),
        secondary_y=False,
    )
    fig_rw.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["ws"],
            name="Kecepatan Angin (km/jam)",
            mode="lines+markers",
            line=dict(color="#059669", width=2.5, shape="spline"),
            marker=dict(size=6, color="#059669"),
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Angin: %{y} km/jam<extra></extra>",
        ),
        secondary_y=True,
    )
    fig_rw.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["tcc"],
            name="Tutupan Awan (%)",
            mode="lines",
            line=dict(color="#64748b", width=2, dash="dash"),
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Tutupan Awan: %{y}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig_rw.update_layout(
        height=340,
        margin=dict(l=20, r=20, t=25, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.03)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_rw.update_yaxes(title_text="Curah Hujan (mm)", secondary_y=False)
    fig_rw.update_yaxes(title_text="Angin (km/j) & Awan (%)", secondary_y=True)
    st.plotly_chart(fig_rw, width="stretch")

with tab_tabel:
    display_cols = [
        "local_datetime",
        "weather_desc",
        "t",
        "hu",
        "tp",
        "ws",
        "wd",
        "wd_to",
        "tcc",
        "vs_text",
    ]
    existing_cols = [c for c in display_cols if c in df_forecast.columns]
    df_show = df_forecast[existing_cols].rename(
        columns={
            "local_datetime": "Waktu Lokal",
            "weather_desc": "Kondisi Cuaca",
            "t": "Suhu (°C)",
            "hu": "Kelembapan (%)",
            "tp": "Curah Hujan (mm)",
            "ws": "Kecepatan Angin (km/jam)",
            "wd": "Angin Dari",
            "wd_to": "Angin Ke",
            "tcc": "Tutupan Awan (%)",
            "vs_text": "Jarak Pandang",
        }
    )
    st.dataframe(df_show, width="stretch", hide_index=True)

    csv_bytes = df_show.to_csv(index=False).encode("utf-8")
    st.download_button(
        label=f"Unduh CSV ({lokasi_info.get('desa')})",
        data=csv_bytes,
        file_name=f"prakiraan_cuaca_bmkg_{lokasi_info.get('adm4')}.csv",
        mime="text/csv",
    )


# ---------------------------------------------------------------------------
# FOOTER SUMBER DATA
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="footer-note">
      <div>Sumber Data: BMKG (Badan Meteorologi, Klimatologi, dan Geofisika) — data.bmkg.go.id</div>
      <div>Endpoint: https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={lokasi_info.get('adm4')}</div>
    </div>
    """,
    unsafe_allow_html=True,
)
