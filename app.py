"""
Dashboard Prakiraan Cuaca Dinamis Indonesia (Berbasis API Publik Resmi BMKG)
Fitur Utama:
1. Peta Interaktif Indonesia (Folium): Klik titik koordinat mana saja di peta atau klik marker kota
   untuk otomatis mencari wilayah terdekat dan memuat animasi cuaca BMKG.
2. Animasi Cuaca Dinamis (HTML5 Canvas + CSS3): Efek visual hujan, cipratan air, kilatan petir,
   matahari bersinar, bulan & bintang malam, serta awan bergerak sesuai kecepatan angin BMKG.
3. Timeline Prakiraan Per 3 Jam (3 Hari ke Depan) + Mode Time-Lapse Otomatis.
4. Grafik Interaktif Plotly: Tren Suhu (°C), Kelembapan (%), Kecepatan Angin (km/jam), & Curah Hujan (mm).
5. Caching Cerdas (@st.cache_data TTL 1 Jam) & Atribusi Resmi BMKG sesuai ketentuan penggunaan.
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

from wilayah_data import WILAYAH_INDONESIA, find_nearest_wilayah, get_wilayah_by_adm4, haversine_km
from weather_animations import build_animated_weather_html

# ---------------------------------------------------------------------------
# KONFIGURASI HALAMAN STREAMLIT
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Dashboard Cuaca Dinamis BMKG Indonesia",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS untuk mempercantik tampilan dashboard
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
    }
    .bmkg-header {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #0284c7 100%);
        padding: 18px 24px;
        border-radius: 18px;
        color: #f8fafc;
        margin-bottom: 18px;
        border: 1px solid rgba(255,255,255,0.14);
        box-shadow: 0 10px 30px -10px rgba(2, 132, 199, 0.45);
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }
    .bmkg-header h1 {
        font-size: 1.55rem;
        font-weight: 800;
        margin: 0;
        color: #ffffff;
    }
    .bmkg-header p {
        margin: 4px 0 0 0;
        font-size: 0.88rem;
        color: #bae6fd;
    }
    .bmkg-badge {
        background: rgba(15, 23, 42, 0.55);
        border: 1px solid rgba(186, 230, 253, 0.35);
        padding: 8px 14px;
        border-radius: 12px;
        font-size: 0.78rem;
        color: #e0f2fe;
        text-align: right;
    }
    .timeline-scroll {
        display: flex;
        gap: 12px;
        overflow-x: auto;
        padding: 10px 4px 16px 4px;
        scrollbar-width: thin;
    }
    .slot-card {
        min-width: 132px;
        background: linear-gradient(160deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 16px;
        padding: 12px 10px;
        text-align: center;
        color: #f8fafc;
        box-shadow: 0 6px 16px rgba(0,0,0,0.22);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .slot-card.active-slot {
        border: 2px solid #38bdf8;
        background: linear-gradient(160deg, #0c4a6e 0%, #1e293b 100%);
        transform: translateY(-3px);
    }
    .slot-time {
        font-size: 0.76rem;
        font-weight: 700;
        color: #93c5fd;
    }
    .slot-date {
        font-size: 0.68rem;
        color: #94a3b8;
        margin-bottom: 6px;
    }
    .slot-temp {
        font-size: 1.35rem;
        font-weight: 800;
        margin: 4px 0 2px 0;
        color: #ffffff;
    }
    .slot-desc {
        font-size: 0.72rem;
        font-weight: 600;
        color: #e2e8f0;
        min-height: 2.1em;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .slot-meta {
        font-size: 0.68rem;
        color: #94a3b8;
        margin-top: 6px;
        border-top: 1px solid rgba(255,255,255,0.08);
        padding-top: 5px;
    }
    .attribution-footer {
        margin-top: 24px;
        padding: 14px 20px;
        border-radius: 14px;
        background: rgba(15, 23, 42, 0.06);
        border: 1px solid rgba(148, 163, 184, 0.25);
        font-size: 0.82rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# FUNGSI PENGAMBILAN DATA API BMKG DENGAN CACHING (TTL = 1 JAM / 3600 DETIK)
# ---------------------------------------------------------------------------
def _try_fetch_adm4(adm4_code: str) -> dict | None:
    """Request HTTP GET tunggal ke endpoint publik BMKG."""
    url = f"https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={adm4_code.strip()}"
    headers = {
        "Accept": "application/json",
        "User-Agent": "BMKG-Streamlit-Weather-Dashboard/1.0 (Educational & Non-Commercial)",
    }
    resp = requests.get(url, headers=headers, timeout=12)
    if resp.status_code == 200:
        payload = resp.json()
        if payload and "data" in payload and payload["data"] and "lokasi" in payload:
            return payload
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_bmkg_forecast(adm4_code: str) -> tuple[dict | None, str | None]:
    """
    Mengambil data prakiraan cuaca dari API resmi BMKG dengan caching 1 jam (3600 detik)
    agar hemat request dan mematuhi kebijakan rate-limit BMKG.
    Dilengkapi auto-fallback untuk akhiran kode kelurahan/desa (.1001 / .2001 / .1002 / .1003).
    """
    code = adm4_code.strip()
    try:
        data = _try_fetch_adm4(code)
        if data:
            return data, None

        # Jika kode berakhiran .1001 atau .2001 tidak ditemukan, coba kandidat kelurahan/desa di kecamatan yang sama
        parts = code.split(".")
        if len(parts) == 4:
            prefix = ".".join(parts[:3])
            for suffix in ("1001", "2001", "1002", "2002", "1003", "2003", "1004"):
                alt_code = f"{prefix}.{suffix}"
                if alt_code != code:
                    data = _try_fetch_adm4(alt_code)
                    if data:
                        return data, None

        return None, f"Kode wilayah adm4 `{code}` tidak ditemukan atau belum tersedia di server BMKG."
    except requests.exceptions.Timeout:
        return None, "Koneksi ke server BMKG timeout. Silakan coba beberapa saat lagi."
    except Exception as exc:
        return None, f"Gagal mengambil data dari API BMKG: {exc}"


def flatten_forecasts(api_payload: dict) -> list[dict]:
    """Meratakan struktur list-of-lists `cuaca` dari respons API BMKG menjadi list berurutan waktu."""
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


def safe_icon_url(raw_url: str) -> str:
    """Mengamankan spasi pada URL ikon SVG BMKG."""
    if not raw_url:
        return ""
    parts = urllib.parse.urlsplit(raw_url)
    safe_path = urllib.parse.quote(urllib.parse.unquote(parts.path))
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, safe_path, parts.query, parts.fragment))


def get_weather_emoji(desc: str) -> str:
    d = (desc or "").lower()
    if "petir" in d:
        return "⛈️"
    if "lebat" in d:
        return "🌧️"
    if "hujan" in d:
        return "🌦️"
    if "kabut" in d or "kabur" in d:
        return "🌫️"
    if "cerah berawan" in d:
        return "⛅"
    if "berawan" in d:
        return "☁️"
    return "☀️"


# ---------------------------------------------------------------------------
# INISIALISASI SESSION STATE
# ---------------------------------------------------------------------------
if "selected_adm4" not in st.session_state:
    st.session_state.selected_adm4 = "31.71.01.1001"  # Default: Gambir, Jakarta Pusat
if "clicked_coords" not in st.session_state:
    st.session_state.clicked_coords = None
if "distance_from_click" not in st.session_state:
    st.session_state.distance_from_click = None
if "last_map_click_sig" not in st.session_state:
    st.session_state.last_map_click_sig = None
if "slot_idx" not in st.session_state:
    st.session_state.slot_idx = 0
if "custom_locations" not in st.session_state:
    st.session_state.custom_locations = {}


# ---------------------------------------------------------------------------
# HEADER UTAMA
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="bmkg-header">
      <div>
        <h1>🌦️ Peta Interaktif & Animasi Prakiraan Cuaca Indonesia</h1>
        <p>Klik titik mana saja di Peta Indonesia untuk melihat animasi cuaca real-time & prakiraan 3 hari ke depan</p>
      </div>
      <div class="bmkg-badge">
        <strong>Sumber Data Resmi: BMKG</strong><br>
        Endpoint Publik (adm4) • Cache Aktif (TTL 1 Jam)
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# SIDEBAR: FILTER & PENCARIAN WILAYAH / KODE ADM4
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("🧭 Navigasi Wilayah")
    st.caption("Pilih wilayah dari daftar atau klik langsung titik mana saja pada peta Indonesia.")

    pulau_options = ["Semua Kepulauan", "Sumatera", "Jawa", "Bali & Nusra", "Kalimantan", "Sulawesi", "Maluku & Papua"]
    selected_pulau = st.selectbox("🏝️ Filter Kepulauan", pulau_options, index=0)

    filtered_wilayah = [
        w for w in WILAYAH_INDONESIA
        if selected_pulau == "Semua Kepulauan" or w["pulau"] == selected_pulau
    ]

    # Tambahkan lokasi kustom yang pernah dicari user
    all_selectable = list(filtered_wilayah) + list(st.session_state.custom_locations.values())

    # Tentukan index aktif di selectbox
    current_idx = 0
    for idx, item in enumerate(all_selectable):
        if item["adm4"] == st.session_state.selected_adm4:
            current_idx = idx
            break

    def on_dropdown_change():
        chosen = st.session_state.wilayah_dropdown
        st.session_state.selected_adm4 = chosen["adm4"]
        st.session_state.clicked_coords = None
        st.session_state.distance_from_click = None
        st.session_state.slot_idx = 0

    st.selectbox(
        "📍 Pilih Kota / Wilayah",
        options=all_selectable,
        index=current_idx,
        format_func=lambda x: f"{x['nama']} — {x['provinsi']} ({x['adm4']})",
        key="wilayah_dropdown",
        on_change=on_dropdown_change,
    )

    st.divider()
    st.subheader("🔎 Cari Kode Kelurahan/Desa (adm4)")
    st.caption(
        "Masukkan 10 digit kode wilayah tingkat IV (adm4) Kemendagri/BMKG "
        "(contoh: `31.71.01.1001` Gambir, `32.73.01.1001` Bandung, `51.71.01.1001` Denpasar)."
    )
    custom_adm4_input = st.text_input("Kode Wilayah adm4", placeholder="Contoh: 34.71.01.1001")
    if st.button("🚀 Muat Kode adm4", width="stretch"):
        if custom_adm4_input.strip():
            code_clean = custom_adm4_input.strip()
            test_data, err = fetch_bmkg_forecast(code_clean)
            if test_data:
                lok = test_data["lokasi"]
                real_adm4 = lok.get("adm4", code_clean)
                st.session_state.custom_locations[real_adm4] = {
                    "id": f"custom_{real_adm4}",
                    "nama": f"{lok.get('desa', '')} ({lok.get('kecamatan', '')})",
                    "kotkab": lok.get("kotkab", ""),
                    "provinsi": lok.get("provinsi", ""),
                    "adm4": real_adm4,
                    "lat": float(lok.get("lat", -6.1764)),
                    "lon": float(lok.get("lon", 106.8267)),
                    "pulau": "Kustom",
                }
                st.session_state.selected_adm4 = real_adm4
                st.session_state.clicked_coords = None
                st.session_state.distance_from_click = None
                st.session_state.slot_idx = 0
                st.rerun()
            else:
                st.error(err or "Kode adm4 tidak valid.")

    st.divider()
    st.subheader("🗺️ Pengaturan Peta")
    map_tile_style = st.radio(
        "Tema Peta Dasar",
        options=["CartoDB Dark Matter (Malam/Kontras)", "OpenStreetMap (Terang)", "Esri World Imagery (Satelit)"],
        index=0,
    )

    st.divider()
    st.subheader("⚡ Sistem Caching & Proteksi API")
    st.info(
        "Data prakiraan disimpan di cache lokal selama **1 jam (3600 detik)** per wilayah "
        "untuk mencegah *rate-limit* / pemblokiran IP oleh BMKG."
    )
    if st.button("🔄 Segarkan Cache Data BMKG", width="stretch"):
        fetch_bmkg_forecast.clear()
        st.toast("Cache data BMKG berhasil disegarkan!", icon="✅")
        st.rerun()


# ---------------------------------------------------------------------------
# AMBIL DATA CUACA BMKG UNTUK WILAYAH TERPILIH
# ---------------------------------------------------------------------------
with st.spinner("Mengambil data prakiraan cuaca resmi dari BMKG..."):
    bmkg_payload, bmkg_error = fetch_bmkg_forecast(st.session_state.selected_adm4)

if bmkg_error or not bmkg_payload:
    st.error(bmkg_error or "Gagal memuat data cuaca BMKG.")
    st.stop()

lokasi_info = bmkg_payload.get("lokasi", {})
forecast_slots = flatten_forecasts(bmkg_payload)

if not forecast_slots:
    st.warning("Data slot prakiraan cuaca kosong untuk wilayah ini.")
    st.stop()

# Pastikan slot_idx berada dalam rentang valid
if st.session_state.slot_idx >= len(forecast_slots):
    st.session_state.slot_idx = 0


# ---------------------------------------------------------------------------
# LAYOUT UTAMA: KOLOM KIRI (PETA INDONESIA) & KOLOM KANAN (ANIMASI CUACA)
# ---------------------------------------------------------------------------
col_map, col_anim = st.columns([1.08, 1.12], gap="large")

with col_map:
    st.markdown("### 🗺️ Peta Interaktif Indonesia (Klik di Mana Saja!)")
    st.caption(
        "💡 **Tips Interaksi:** Klik **marker kota** atau klik **titik mana saja di wilayah Indonesia** — "
        "dashboard akan otomatis mendeteksi wilayah terdekat dan memutar animasi cuacanya."
    )

    # Tentukan tile peta
    if "Dark" in map_tile_style:
        tiles = "CartoDB dark_matter"
        attr = "&copy; OpenStreetMap &copy; CartoDB"
    elif "Satelit" in map_tile_style:
        tiles = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        attr = "Tiles &copy; Esri"
    else:
        tiles = "OpenStreetMap"
        attr = "&copy; OpenStreetMap contributors"

    active_lat = float(lokasi_info.get("lat", -2.5))
    active_lon = float(lokasi_info.get("lon", 118.0))

    # Buat peta Folium
    m = folium.Map(
        location=[-2.2, 117.5],
        zoom_start=5,
        tiles=tiles,
        attr=attr,
        control_scale=True,
    )

    # Tambahkan marker seluruh wilayah Indonesia
    all_markers = list(WILAYAH_INDONESIA) + list(st.session_state.custom_locations.values())
    for w in all_markers:
        is_selected = (w["adm4"] == st.session_state.selected_adm4) or (w["adm4"] == lokasi_info.get("adm4"))
        if is_selected:
            curr_slot = forecast_slots[st.session_state.slot_idx]
            tooltip_html = (
                f"<b>📍 {lokasi_info.get('desa')}, {lokasi_info.get('kotkab')}</b><br>"
                f"Cuaca: <b>{curr_slot.get('weather_desc')} ({curr_slot.get('t')}°C)</b><br>"
                f"Kelembapan: {curr_slot.get('hu')}% | Angin: {curr_slot.get('ws')} km/j"
            )
            # Lingkaran radar berdenyut di lokasi terpilih
            folium.CircleMarker(
                location=[active_lat, active_lon],
                radius=16,
                color="#38bdf8",
                fill=True,
                fill_color="#0284c7",
                fill_opacity=0.35,
                weight=2,
            ).add_to(m)
            folium.Marker(
                location=[active_lat, active_lon],
                tooltip=folium.Tooltip(tooltip_html, sticky=True),
                icon=folium.Icon(color="red", icon="cloud", prefix="fa"),
            ).add_to(m)
        else:
            folium.CircleMarker(
                location=[w["lat"], w["lon"]],
                radius=6,
                color="#38bdf8",
                fill=True,
                fill_color="#0ea5e9",
                fill_opacity=0.85,
                weight=1.5,
                tooltip=f"📍 {w['nama']} ({w['provinsi']}) — Klik untuk lihat cuaca",
            ).add_to(m)

    # Jika pengguna mengklik titik bebas di peta, tampilkan pin titik klik & garis ke stasiun/wilayah terdekat
    if st.session_state.clicked_coords:
        clat, clon = st.session_state.clicked_coords
        folium.Marker(
            location=[clat, clon],
            tooltip=f"🎯 Titik Klik Anda ({clat:.4f}, {clon:.4f})",
            icon=folium.Icon(color="orange", icon="crosshairs", prefix="fa"),
        ).add_to(m)
        folium.PolyLine(
            locations=[[clat, clon], [active_lat, active_lon]],
            color="#f59e0b",
            weight=2.5,
            dash_array="6, 6",
            tooltip=f"Jarak ke {lokasi_info.get('kotkab')}: {st.session_state.distance_from_click:.1f} km",
        ).add_to(m)

    # Render peta dengan st_folium dan tangkap event klik
    map_event = st_folium(
        m,
        width=None,
        height=445,
        returned_objects=["last_clicked", "last_object_clicked"],
        key="indonesia_weather_map",
    )

    # Tangani klik dinamis pada peta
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
            nearest_w, dist_km = find_nearest_wilayah(clat, clon)
            st.session_state.selected_adm4 = nearest_w["adm4"]
            st.session_state.clicked_coords = (clat, clon)
            st.session_state.distance_from_click = dist_km
            st.session_state.slot_idx = 0
            st.rerun()


with col_anim:
    st.markdown("### ✨ Visualisasi & Animasi Cuaca Real-Time")

    # Kontrol pemilih jam prakiraan + tombol animasi time-lapse
    ctrl_col1, ctrl_col2 = st.columns([3.2, 1.3], gap="small")

    def format_slot_label(idx: int) -> str:
        s = forecast_slots[idx]
        ldt = s.get("local_datetime", "")
        emoji = get_weather_emoji(s.get("weather_desc", ""))
        try:
            dt_obj = datetime.strptime(ldt[:19], "%Y-%m-%d %H:%M:%S")
            return f"{emoji} {dt_obj.strftime('%d %b • %H:%M')} — {s.get('weather_desc')} ({s.get('t')}°C)"
        except Exception:
            return f"{emoji} {ldt} — {s.get('weather_desc')} ({s.get('t')}°C)"

    with ctrl_col1:
        selected_slot_idx = st.selectbox(
            "🕒 Pilih Waktu Prakiraan (Per 3 Jam)",
            options=list(range(len(forecast_slots))),
            index=st.session_state.slot_idx,
            format_func=format_slot_label,
            label_visibility="collapsed",
        )
        if selected_slot_idx != st.session_state.slot_idx:
            st.session_state.slot_idx = selected_slot_idx

    with ctrl_col2:
        play_timelapse = st.button("▶️ Time-Lapse", width="stretch", help="Putar animasi perubahan cuaca 3 hari ke depan secara berurutan")

    # Container untuk stage animasi HTML5 Canvas
    anim_placeholder = st.empty()

    if play_timelapse:
        # Putar animasi time-lapse melewati 8 slot waktu terdekat
        max_steps = min(10, len(forecast_slots))
        for step_i in range(max_steps):
            slot_data = forecast_slots[step_i]
            html_scene = build_animated_weather_html(
                lokasi=lokasi_info,
                forecast=slot_data,
                distance_km=st.session_state.distance_from_click,
            )
            with anim_placeholder:
                components.html(html_scene, height=378, scrolling=False)
            time.sleep(1.15)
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
            components.html(html_scene, height=378, scrolling=False)

    # Ringkasan Statistik Cepat 3 Hari untuk Wilayah Terpilih
    temps = [float(s.get("t", 0)) for s in forecast_slots if s.get("t") is not None]
    hus = [float(s.get("hu", 0)) for s in forecast_slots if s.get("hu") is not None]
    rain_total = sum(float(s.get("tp", 0) or 0) for s in forecast_slots)
    max_ws = max((float(s.get("ws", 0) or 0) for s in forecast_slots), default=0.0)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("🌡️ Rentang Suhu (3 Hari)", f"{min(temps):.0f}°C – {max(temps):.0f}°C")
    m2.metric("💧 Rata-rata Kelembapan", f"{sum(hus)/len(hus):.0f}%")
    m3.metric("🌧️ Akumulasi Curah Hujan", f"{rain_total:.1f} mm")
    m4.metric("💨 Angin Maksimum", f"{max_ws:.1f} km/j")


# ---------------------------------------------------------------------------
# TIMELINE HORIZONTAL PRAKIRAAN CUACA PER 3 JAM (3 HARI KE DEPAN)
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown(
    f"### 🗓️ Timeline Prakiraan Cuaca Per 3 Jam — **{lokasi_info.get('desa')}, {lokasi_info.get('kotkab')}**"
)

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

    icon_src = safe_icon_url(slot.get("image", ""))
    icon_tag = (
        f'<img src="{icon_src}" width="44" height="44" style="margin:4px auto;display:block;filter:drop-shadow(0 2px 5px rgba(0,0,0,0.4));" />'
        if icon_src
        else f'<div style="font-size:1.8rem;">{get_weather_emoji(slot.get("weather_desc", ""))}</div>'
    )
    active_cls = "active-slot" if idx == st.session_state.slot_idx else ""
    tp_val = float(slot.get("tp", 0) or 0)

    cards_html.append(
        f'<div class="slot-card {active_cls}">'
        f'<div class="slot-time">{time_str}</div>'
        f'<div class="slot-date">{date_str}</div>'
        f'{icon_tag}'
        f'<div class="slot-temp">{slot.get("t", "--")}°C</div>'
        f'<div class="slot-desc">{slot.get("weather_desc", "-")}</div>'
        f'<div class="slot-meta">'
        f'💧 {slot.get("hu", "--")}% • 🌧️ {tp_val:.1f} mm<br>'
        f'💨 {slot.get("ws", 0)} km/j ({slot.get("wd", "-")})'
        f'</div>'
        f'</div>'
    )
cards_html.append("</div>")
st.markdown("".join(cards_html), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# GRAFIK INTERAKTIF PLOTLY (SUHU, KELEMBAPAN, ANGIN, CURAH HUJAN)
# ---------------------------------------------------------------------------
st.markdown("### 📈 Grafik Dinamis Tren Cuaca (3 Hari ke Depan)")

df_forecast = pd.DataFrame(forecast_slots)
df_forecast["local_dt"] = pd.to_datetime(df_forecast["local_datetime"], errors="coerce")
df_forecast["tp"] = pd.to_numeric(df_forecast.get("tp", 0), errors="coerce").fillna(0.0)
df_forecast["t"] = pd.to_numeric(df_forecast.get("t", 0), errors="coerce")
df_forecast["hu"] = pd.to_numeric(df_forecast.get("hu", 0), errors="coerce")
df_forecast["ws"] = pd.to_numeric(df_forecast.get("ws", 0), errors="coerce")
df_forecast["tcc"] = pd.to_numeric(df_forecast.get("tcc", 0), errors="coerce")

tab_suhu, tab_angin, tab_tabel = st.tabs([
    "🌡️ Tren Suhu (°C) & Kelembapan (%)",
    "🌧️ Curah Hujan (mm), Angin (km/jam) & Tutupan Awan (%)",
    "📋 Tabel Data Lengkap & Unduh CSV",
])

with tab_suhu:
    fig_th = make_subplots(specs=[[{"secondary_y": True}]])
    fig_th.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["t"],
            name="Suhu Udara (°C)",
            mode="lines+markers+text",
            text=[f"{v:.0f}°" for v in df_forecast["t"]],
            textposition="top center",
            line=dict(color="#f59e0b", width=3.5, shape="spline"),
            marker=dict(size=8, color="#fbbf24"),
            fill="tozeroy",
            fillcolor="rgba(245, 158, 11, 0.12)",
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Suhu: <b>%{y}°C</b><extra></extra>",
        ),
        secondary_y=False,
    )
    fig_th.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["hu"],
            name="Kelembapan Udara (%)",
            mode="lines+markers",
            line=dict(color="#38bdf8", width=2.8, dash="dot", shape="spline"),
            marker=dict(size=7, color="#0ea5e9"),
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Kelembapan: <b>%{y}%</b><extra></extra>",
        ),
        secondary_y=True,
    )
    fig_th.update_layout(
        height=370,
        margin=dict(l=20, r=20, t=30, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.04)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_th.update_yaxes(title_text="Suhu (°C)", secondary_y=False, range=[min(df_forecast["t"]) - 3, max(df_forecast["t"]) + 4])
    fig_th.update_yaxes(title_text="Kelembapan (%)", secondary_y=True, range=[30, 105])
    st.plotly_chart(fig_th, width="stretch")

with tab_angin:
    fig_rw = make_subplots(specs=[[{"secondary_y": True}]])
    fig_rw.add_trace(
        go.Bar(
            x=df_forecast["local_dt"],
            y=df_forecast["tp"],
            name="Curah Hujan (mm)",
            marker_color="rgba(56, 189, 248, 0.65)",
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Curah Hujan: <b>%{y} mm</b><extra></extra>",
        ),
        secondary_y=False,
    )
    fig_rw.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["ws"],
            name="Kecepatan Angin (km/jam)",
            mode="lines+markers",
            line=dict(color="#10b981", width=3, shape="spline"),
            marker=dict(size=7, color="#34d399"),
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Angin: <b>%{y} km/jam</b><extra></extra>",
        ),
        secondary_y=True,
    )
    fig_rw.add_trace(
        go.Scatter(
            x=df_forecast["local_dt"],
            y=df_forecast["tcc"],
            name="Tutupan Awan (%)",
            mode="lines",
            line=dict(color="#94a3b8", width=2, dash="dash"),
            hovertemplate="<b>%{x|%d %b %Y, %H:%M}</b><br>Tutupan Awan: <b>%{y}%</b><extra></extra>",
        ),
        secondary_y=True,
    )
    fig_rw.update_layout(
        height=370,
        margin=dict(l=20, r=20, t=30, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.04)",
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
        "weather_desc_en",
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
            "weather_desc": "Cuaca (ID)",
            "weather_desc_en": "Cuaca (EN)",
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
        label=f"⬇️ Unduh Data Prakiraan Cuaca ({lokasi_info.get('desa')}) - CSV",
        data=csv_bytes,
        file_name=f"prakiraan_cuaca_bmkg_{lokasi_info.get('adm4')}.csv",
        mime="text/csv",
    )


# ---------------------------------------------------------------------------
# FOOTER ATRIBUSI RESMI BMKG
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="attribution-footer">
      <div>
        🏛️ <strong>Sumber Data: BMKG (Badan Meteorologi, Klimatologi, dan Geofisika)</strong> —
        Layanan Data Terbuka Publik (<a href="https://data.bmkg.go.id" target="_blank">data.bmkg.go.id</a>)
      </div>
      <div>
        Endpoint: <code>https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={lokasi_info.get('adm4')}</code> •
        Penggunaan Non-Komersial & Edukasi
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
