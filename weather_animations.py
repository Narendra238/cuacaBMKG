"""
Komponen Visualisasi & Animasi Cuaca Dinamis (HTML5 Canvas + CSS3 + SVG)
Menampilkan efek cuaca real-time berdasarkan data prakiraan BMKG:
- Hujan (Ringan, Sedang, Lebat) dengan partikel air & cipratan (splash)
- Hujan Petir dengan kilatan petir (lightning bolt) & flash langit
- Cerah (Siang: Matahari bersinar & partikel cahaya; Malam: Bulan & bintang berkelip)
- Berawan / Cerah Berawan dengan lapisan awan bergerak mengikuti kecepatan angin BMKG
- Kabut / Udara Kabur dengan lapisan kabut mengalir
"""

import urllib.parse
from datetime import datetime


def classify_weather_scene(weather_desc: str, weather_code: int, local_datetime_str: str) -> dict:
    """
    Menentukan tipe animasi, tema langit (siang/sore/malam), dan intensitas efek
    berdasarkan deskripsi cuaca BMKG dan waktu lokal.
    """
    desc_lower = (weather_desc or "").lower()

    # Tentukan jam lokal untuk siklus langit (pagi/siang/sore/malam)
    hour = 12
    try:
        dt = datetime.strptime(local_datetime_str[:19], "%Y-%m-%d %H:%M:%S")
        hour = dt.hour
    except Exception:
        pass

    is_night = hour >= 18 or hour < 6
    is_twilight = hour in (5, 6, 17, 18)

    # Klasifikasi kondisi cuaca
    if "petir" in desc_lower or weather_code in (95, 97):
        condition = "thunderstorm"
        rain_count = 180
        cloud_count = 7
        accent_color = "#f59e0b"
        badge_bg = "rgba(245, 158, 11, 0.25)"
    elif "lebat" in desc_lower or weather_code in (63, 65, 81, 82):
        condition = "heavy_rain"
        rain_count = 160
        cloud_count = 6
        accent_color = "#38bdf8"
        badge_bg = "rgba(56, 189, 248, 0.25)"
    elif "sedang" in desc_lower or weather_code in (61,):
        condition = "moderate_rain"
        rain_count = 105
        cloud_count = 5
        accent_color = "#60a5fa"
        badge_bg = "rgba(96, 165, 250, 0.25)"
    elif "hujan" in desc_lower or weather_code in (60, 80, 51, 53):
        condition = "light_rain"
        rain_count = 60
        cloud_count = 4
        accent_color = "#7dd3fc"
        badge_bg = "rgba(125, 211, 252, 0.25)"
    elif "kabut" in desc_lower or "kabur" in desc_lower or "asap" in desc_lower or weather_code in (10, 45, 48):
        condition = "fog"
        rain_count = 0
        cloud_count = 5
        accent_color = "#cbd5e1"
        badge_bg = "rgba(203, 213, 225, 0.22)"
    elif "berawan tebal" in desc_lower or weather_code in (4,):
        condition = "overcast"
        rain_count = 0
        cloud_count = 7
        accent_color = "#94a3b8"
        badge_bg = "rgba(148, 163, 184, 0.25)"
    elif "cerah berawan" in desc_lower or weather_code in (1, 2):
        condition = "partly_cloudy"
        rain_count = 0
        cloud_count = 3
        accent_color = "#fbbf24" if not is_night else "#a78bfa"
        badge_bg = "rgba(251, 191, 36, 0.22)" if not is_night else "rgba(167, 139, 250, 0.22)"
    elif "berawan" in desc_lower or weather_code in (3,):
        condition = "cloudy"
        rain_count = 0
        cloud_count = 5
        accent_color = "#cbd5e1"
        badge_bg = "rgba(203, 213, 225, 0.22)"
    else:
        condition = "clear"
        rain_count = 0
        cloud_count = 1
        accent_color = "#facc15" if not is_night else "#818cf8"
        badge_bg = "rgba(250, 204, 21, 0.25)" if not is_night else "rgba(129, 140, 248, 0.25)"

    # Gradien langit berdasarkan kondisi & waktu
    if condition in ("thunderstorm", "heavy_rain"):
        sky_gradient = "linear-gradient(135deg, #0f172a 0%, #1e293b 45%, #334155 100%)"
    elif condition in ("moderate_rain", "light_rain"):
        if is_night:
            sky_gradient = "linear-gradient(135deg, #090d16 0%, #172554 50%, #1e3a8a 100%)"
        else:
            sky_gradient = "linear-gradient(135deg, #1e293b 0%, #334155 45%, #475569 100%)"
    elif condition == "overcast":
        sky_gradient = "linear-gradient(135deg, #1e293b 0%, #334155 50%, #64748b 100%)"
    elif condition == "fog":
        sky_gradient = "linear-gradient(135deg, #334155 0%, #475569 50%, #94a3b8 100%)"
    else:
        if is_night:
            sky_gradient = "linear-gradient(135deg, #070b19 0%, #0f172a 45%, #1e1b4b 100%)"
        elif is_twilight:
            sky_gradient = "linear-gradient(135deg, #1e1b4b 0%, #7c2d12 50%, #ea580c 100%)"
        else:
            sky_gradient = "linear-gradient(135deg, #0369a1 0%, #0284c7 45%, #38bdf8 100%)"

    return {
        "condition": condition,
        "is_night": is_night,
        "is_twilight": is_twilight,
        "hour": hour,
        "rain_count": rain_count,
        "cloud_count": cloud_count,
        "sky_gradient": sky_gradient,
        "accent_color": accent_color,
        "badge_bg": badge_bg,
    }


def build_animated_weather_html(lokasi: dict, forecast: dict, distance_km: float | None = None) -> str:
    """
    Menghasilkan HTML + CSS + Canvas JavaScript interaktif untuk menampilkan
    animasi cuaca dinamis beserta kartu metrik lengkap.
    """
    weather_desc = forecast.get("weather_desc", "Cerah Berawan")
    weather_desc_en = forecast.get("weather_desc_en", "Partly Cloudy")
    weather_code = int(forecast.get("weather", 2) or 2)
    local_dt = forecast.get("local_datetime", "")
    temp = forecast.get("t", "--")
    hu = forecast.get("hu", "--")
    ws = float(forecast.get("ws", 0) or 0)
    wd = forecast.get("wd", "N")
    wd_to = forecast.get("wd_to", "S")
    wd_deg = float(forecast.get("wd_deg", 0) or 0)
    tcc = forecast.get("tcc", "--")
    tp = forecast.get("tp", 0)
    vs_text = forecast.get("vs_text") or (f"{forecast.get('vs')} m" if forecast.get("vs") else "Normal (>10 km)")

    # Encode URL icon BMKG (karena sering ada spasi di nama file SVG)
    raw_img = forecast.get("image", "")
    if raw_img:
        parts = urllib.parse.urlsplit(raw_img)
        safe_path = urllib.parse.quote(urllib.parse.unquote(parts.path))
        icon_url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, safe_path, parts.query, parts.fragment))
    else:
        icon_url = ""

    scene = classify_weather_scene(weather_desc, weather_code, local_dt)

    desa = lokasi.get("desa", "-")
    kecamatan = lokasi.get("kecamatan", "-")
    kotkab = lokasi.get("kotkab", "-")
    provinsi = lokasi.get("provinsi", "-")
    adm4 = lokasi.get("adm4", "-")
    lat = lokasi.get("lat", 0.0)
    lon = lokasi.get("lon", 0.0)
    tz_name = lokasi.get("timezone", "Asia/Jakarta")
    tz_short = "WIB" if "Jakarta" in tz_name or "Pontianak" in tz_name else ("WITA" if "Makassar" in tz_name else "WIT")

    dist_badge = ""
    if distance_km is not None and distance_km > 0.05:
        dist_badge = f'<span class="pill dist-pill">🎯 {distance_km:.1f} km dari titik klik</span>'

    # Format tanggal & jam ramah pengguna
    formatted_time = local_dt
    try:
        dt_obj = datetime.strptime(local_dt[:19], "%Y-%m-%d %H:%M:%S")
        hari_map = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        bulan_map = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
        formatted_time = f"{hari_map[dt_obj.weekday()]}, {dt_obj.day} {bulan_map[dt_obj.month]} {dt_obj.year} • {dt_obj.strftime('%H:%M')} {tz_short}"
    except Exception:
        pass

    show_sun = not scene["is_night"] and scene["condition"] in ("clear", "partly_cloudy", "cloudy", "light_rain")
    show_moon = scene["is_night"] and scene["condition"] in ("clear", "partly_cloudy", "cloudy", "light_rain")
    show_stars = scene["is_night"] and scene["condition"] in ("clear", "partly_cloudy")
    show_lightning = scene["condition"] == "thunderstorm"
    show_fog = scene["condition"] == "fog"

    html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  body {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    background: transparent;
    color: #f8fafc;
    overflow: hidden;
  }}
  .weather-stage {{
    position: relative;
    width: 100%;
    height: 365px;
    border-radius: 22px;
    background: {scene['sky_gradient']};
    overflow: hidden;
    box-shadow: 0 20px 45px -15px rgba(0, 0, 0, 0.55), inset 0 1px 1px rgba(255, 255, 255, 0.25);
    border: 1px solid rgba(255, 255, 255, 0.16);
    transition: background 0.8s ease;
  }}

  /* Canvas Partikel (Hujan, Bintang, Petir, Angin) */
  #fxCanvas {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 2;
    pointer-events: none;
  }}

  /* Flash Petir */
  .lightning-flash {{
    position: absolute;
    inset: 0;
    background: rgba(255, 255, 255, 0.85);
    opacity: 0;
    z-index: 3;
    pointer-events: none;
    transition: opacity 0.06s ease;
  }}

  /* Matahari Bersinar Dinamis */
  .sun-orb {{
    position: absolute;
    top: 32px;
    right: 52px;
    width: 78px;
    height: 78px;
    border-radius: 50%;
    background: radial-gradient(circle, #fffbeb 0%, #fde047 45%, #f59e0b 100%);
    box-shadow: 0 0 45px 15px rgba(250, 204, 21, 0.55), 0 0 90px 35px rgba(245, 158, 11, 0.3);
    z-index: 1;
    animation: sunPulse 4s ease-in-out infinite alternate;
    display: {'block' if show_sun else 'none'};
  }}
  .sun-rays {{
    position: absolute;
    inset: -22px;
    border-radius: 50%;
    border: 2px dashed rgba(253, 224, 71, 0.45);
    animation: spinRays 24s linear infinite;
  }}
  @keyframes sunPulse {{
    0% {{ transform: scale(0.95); box-shadow: 0 0 40px 12px rgba(250, 204, 21, 0.5); }}
    100% {{ transform: scale(1.06); box-shadow: 0 0 65px 24px rgba(250, 204, 21, 0.75); }}
  }}
  @keyframes spinRays {{
    0% {{ transform: rotate(0deg); }}
    100% {{ transform: rotate(360deg); }}
  }}

  /* Bulan Malam */
  .moon-orb {{
    position: absolute;
    top: 34px;
    right: 56px;
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #f8fafc 0%, #e2e8f0 60%, #94a3b8 100%);
    box-shadow: 0 0 38px 10px rgba(226, 232, 240, 0.35), 0 0 75px 25px rgba(129, 140, 248, 0.25);
    z-index: 1;
    animation: moonFloat 5s ease-in-out infinite alternate;
    display: {'block' if show_moon else 'none'};
  }}
  @keyframes moonFloat {{
    0% {{ transform: translateY(0px) scale(0.98); }}
    100% {{ transform: translateY(-6px) scale(1.03); }}
  }}

  /* Lapisan Awan Bergerak */
  .clouds-layer {{
    position: absolute;
    inset: 0;
    z-index: 1;
    pointer-events: none;
    overflow: hidden;
  }}
  .cloud {{
    position: absolute;
    background: rgba(255, 255, 255, 0.18);
    border-radius: 999px;
    filter: blur(2px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
    animation: floatCloud linear infinite;
  }}
  .cloud::before, .cloud::after {{
    content: '';
    position: absolute;
    background: inherit;
    border-radius: 50%;
  }}
  .cloud::before {{
    width: 55%;
    height: 135%;
    top: -55%;
    left: 16%;
  }}
  .cloud::after {{
    width: 42%;
    height: 110%;
    top: -40%;
    right: 16%;
  }}
  @keyframes floatCloud {{
    0% {{ transform: translateX(-260px); }}
    100% {{ transform: translateX(950px); }}
  }}

  /* Efek Kabut */
  .fog-band {{
    position: absolute;
    left: -50%;
    width: 200%;
    height: 90px;
    background: linear-gradient(90deg, transparent 0%, rgba(226,232,240,0.28) 25%, rgba(248,250,252,0.4) 50%, rgba(226,232,240,0.28) 75%, transparent 100%);
    filter: blur(14px);
    z-index: 2;
    display: {'block' if show_fog else 'none'};
    animation: fogDrift 14s ease-in-out infinite alternate;
  }}
  .fog-band.f2 {{
    bottom: 20px;
    animation-duration: 19s;
    animation-direction: alternate-reverse;
  }}
  .fog-band.f1 {{
    bottom: 95px;
  }}
  @keyframes fogDrift {{
    0% {{ transform: translateX(-12%); }}
    100% {{ transform: translateX(12%); }}
  }}

  /* Konten HUD Overlay */
  .hud-overlay {{
    position: relative;
    z-index: 5;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
    padding: 22px 26px;
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.18) 0%, rgba(15, 23, 42, 0.62) 100%);
  }}

  .top-bar {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    flex-wrap: wrap;
  }}
  .loc-group h2 {{
    font-size: 1.42rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    display: flex;
    align-items: center;
    gap: 8px;
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.45);
  }}
  .loc-sub {{
    font-size: 0.84rem;
    color: rgba(241, 245, 249, 0.85);
    margin-top: 3px;
    font-weight: 500;
  }}
  .pills-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
  }}
  .pill {{
    font-size: 0.72rem;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.18);
    backdrop-filter: blur(8px);
    color: #e2e8f0;
  }}
  .dist-pill {{
    background: rgba(16, 185, 129, 0.28);
    border-color: rgba(52, 211, 153, 0.5);
    color: #a7f3d0;
  }}
  .time-badge {{
    font-size: 0.78rem;
    font-weight: 600;
    padding: 6px 13px;
    border-radius: 12px;
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.18);
    backdrop-filter: blur(8px);
    color: #f8fafc;
    text-align: right;
  }}

  /* Tengah: Suhu & Ikon BMKG */
  .center-hero {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: auto 0;
    gap: 16px;
  }}
  .temp-block {{
    display: flex;
    align-items: center;
    gap: 16px;
  }}
  .bmkg-icon-wrap {{
    width: 82px;
    height: 82px;
    border-radius: 20px;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.25);
    backdrop-filter: blur(10px);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 10px 25px rgba(0,0,0,0.25);
    animation: iconBob 3.2s ease-in-out infinite alternate;
  }}
  .bmkg-icon-wrap img {{
    width: 62px;
    height: 62px;
    object-fit: contain;
    filter: drop-shadow(0 4px 8px rgba(0,0,0,0.35));
  }}
  @keyframes iconBob {{
    0% {{ transform: translateY(2px); }}
    100% {{ transform: translateY(-5px); }}
  }}
  .temp-value {{
    font-size: 3.7rem;
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.04em;
    text-shadow: 0 4px 18px rgba(0, 0, 0, 0.45);
  }}
  .weather-label {{
    display: inline-block;
    font-size: 1.08rem;
    font-weight: 700;
    padding: 5px 14px;
    border-radius: 999px;
    background: {scene['badge_bg']};
    border: 1px solid {scene['accent_color']};
    color: #ffffff;
    margin-top: 6px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.2);
  }}
  .weather-label-en {{
    font-size: 0.78rem;
    color: rgba(226, 232, 240, 0.8);
    margin-left: 6px;
    font-weight: 500;
  }}

  /* Bawah: Grid Metrik Cuaca */
  .metrics-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
  }}
  .metric-card {{
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.15);
    backdrop-filter: blur(10px);
    padding: 10px 13px;
    border-radius: 14px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }}
  .metric-title {{
    font-size: 0.72rem;
    color: rgba(203, 213, 225, 0.85);
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
  }}
  .metric-val {{
    font-size: 1.02rem;
    font-weight: 700;
    color: #f8fafc;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .wind-compass {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background: rgba(56, 189, 248, 0.25);
    border: 1px solid rgba(56, 189, 248, 0.6);
    font-size: 0.75rem;
    transform: rotate({wd_deg}deg);
    transition: transform 0.6s ease;
  }}
</style>
</head>
<body>
  <div class="weather-stage" id="stage">
    <!-- Matahari / Bulan -->
    <div class="sun-orb"><div class="sun-rays"></div></div>
    <div class="moon-orb"></div>

    <!-- Awan Bergerak Dinamis -->
    <div class="clouds-layer" id="cloudsLayer"></div>

    <!-- Kabut -->
    <div class="fog-band f1"></div>
    <div class="fog-band f2"></div>

    <!-- Canvas Partikel Hujan / Petir / Bintang / Angin -->
    <canvas id="fxCanvas"></canvas>
    <div class="lightning-flash" id="flashOverlay"></div>

    <!-- HUD Informasi Cuaca -->
    <div class="hud-overlay">
      <div class="top-bar">
        <div class="loc-group">
          <h2>📍 {desa}, {kecamatan}</h2>
          <div class="loc-sub">{kotkab} • Provinsi {provinsi}</div>
          <div class="pills-row">
            <span class="pill">Kode Wilayah (adm4): {adm4}</span>
            <span class="pill">Koordinat: {lat:.4f}, {lon:.4f}</span>
            {dist_badge}
          </div>
        </div>
        <div class="time-badge">
          🕒 Prakiraan Waktu Lokal<br>
          <span style="color: {scene['accent_color']}; font-weight: 700;">{formatted_time}</span>
        </div>
      </div>

      <div class="center-hero">
        <div class="temp-block">
          <div class="bmkg-icon-wrap">
            {f'<img src="{icon_url}" alt="{weather_desc}" />' if icon_url else '<span style="font-size:2.4rem;">⛅</span>'}
          </div>
          <div>
            <div class="temp-value">{temp}°C</div>
            <div>
              <span class="weather-label">{weather_desc}</span>
              <span class="weather-label-en">({weather_desc_en})</span>
            </div>
          </div>
        </div>
      </div>

      <div class="metrics-grid">
        <div class="metric-card">
          <span class="metric-title">💧 Kelembapan Udara</span>
          <span class="metric-val">{hu}%</span>
        </div>
        <div class="metric-card">
          <span class="metric-title">💨 Angin ({wd} → {wd_to})</span>
          <span class="metric-val">
            <span class="wind-compass" title="Arah {wd_deg}°">↑</span>
            {ws} km/jam
          </span>
        </div>
        <div class="metric-card">
          <span class="metric-title">☁️ Tutupan Awan & Hujan</span>
          <span class="metric-val">{tcc}% • {tp} mm</span>
        </div>
        <div class="metric-card">
          <span class="metric-title">👁️ Jarak Pandang</span>
          <span class="metric-val">{vs_text}</span>
        </div>
      </div>
    </div>
  </div>

<script>
(function() {{
  const condition = "{scene['condition']}";
  const rainCount = {scene['rain_count']};
  const cloudCount = {scene['cloud_count']};
  const showStars = {'true' if show_stars else 'false'};
  const showLightning = {'true' if show_lightning else 'false'};
  const windSpeed = {ws};

  // 1. Generate Awan Dinamis
  const cloudsLayer = document.getElementById('cloudsLayer');
  for (let i = 0; i < cloudCount; i++) {{
    const c = document.createElement('div');
    c.className = 'cloud';
    const w = 130 + Math.random() * 140;
    const h = 38 + Math.random() * 28;
    c.style.width = w + 'px';
    c.style.height = h + 'px';
    c.style.top = (18 + i * 28 + Math.random() * 20) + 'px';
    c.style.left = (-180 + (i * 190)) + 'px';
    // Semakin kencang angin BMKG, semakin cepat awan bergerak
    const baseDuration = Math.max(12, 38 - windSpeed * 0.9) + Math.random() * 14;
    c.style.animationDuration = baseDuration + 's';
    c.style.animationDelay = (-Math.random() * baseDuration) + 's';
    if (condition === 'thunderstorm' || condition === 'heavy_rain' || condition === 'overcast') {{
      c.style.background = 'rgba(148, 163, 184, 0.25)';
    }}
    cloudsLayer.appendChild(c);
  }}

  // 2. Setup Canvas Animasi (Hujan, Cipratan, Bintang, Petir)
  const canvas = document.getElementById('fxCanvas');
  const ctx = canvas.getContext('2d');
  const flashOverlay = document.getElementById('flashOverlay');
  let W = canvas.width = canvas.offsetWidth || 800;
  let H = canvas.height = canvas.offsetHeight || 365;

  window.addEventListener('resize', () => {{
    W = canvas.width = canvas.offsetWidth;
    H = canvas.height = canvas.offsetHeight;
  }});

  // Partikel Bintang Malam
  const stars = [];
  if (showStars) {{
    for (let i = 0; i < 55; i++) {{
      stars.push({{
        x: Math.random() * W,
        y: Math.random() * (H * 0.65),
        r: 0.8 + Math.random() * 1.8,
        alpha: Math.random(),
        speed: 0.015 + Math.random() * 0.03
      }});
    }}
  }}

  // Partikel Hujan & Cipratan
  const drops = [];
  const splashes = [];
  const windAngle = Math.min(4.5, (windSpeed / 10) * 1.6);

  for (let i = 0; i < rainCount; i++) {{
    drops.push({{
      x: Math.random() * W,
      y: Math.random() * H,
      len: 14 + Math.random() * 16,
      speed: 10 + Math.random() * 8 + (condition === 'heavy_rain' || condition === 'thunderstorm' ? 4 : 0),
      alpha: 0.35 + Math.random() * 0.45
    }});
  }}

  // Petir (Lightning Bolt)
  let lightningBolts = [];
  let nextLightning = Date.now() + 1200 + Math.random() * 2500;

  function triggerLightning() {{
    const startX = 80 + Math.random() * (W - 160);
    const segments = [];
    let currX = startX;
    let currY = 0;
    while (currY < H * 0.78) {{
      const nextX = currX + (Math.random() - 0.5) * 55;
      const nextY = currY + 18 + Math.random() * 25;
      segments.push({{x1: currX, y1: currY, x2: nextX, y2: nextY}});
      currX = nextX;
      currY = nextY;
    }}
    lightningBolts.push({{ segments, alpha: 1.0 }});
    flashOverlay.style.opacity = '0.55';
    setTimeout(() => {{ flashOverlay.style.opacity = '0'; }}, 80);
    setTimeout(() => {{
      flashOverlay.style.opacity = '0.25';
      setTimeout(() => {{ flashOverlay.style.opacity = '0'; }}, 60);
    }}, 140);
  }}

  function animate() {{
    ctx.clearRect(0, 0, W, H);

    // Gambar Bintang Berkelip
    if (showStars) {{
      for (const s of stars) {{
        s.alpha += s.speed;
        const a = 0.25 + Math.abs(Math.sin(s.alpha)) * 0.75;
        ctx.fillStyle = `rgba(255, 255, 255, ${{a}})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }}
    }}

    // Gambar Hujan
    if (rainCount > 0) {{
      ctx.lineWidth = condition === 'heavy_rain' || condition === 'thunderstorm' ? 1.8 : 1.3;
      ctx.lineCap = 'round';
      for (const d of drops) {{
        ctx.strokeStyle = `rgba(186, 230, 253, ${{d.alpha}})`;
        ctx.beginPath();
        ctx.moveTo(d.x, d.y);
        ctx.lineTo(d.x + windAngle * 2, d.y + d.len);
        ctx.stroke();

        d.x += windAngle;
        d.y += d.speed;

        if (d.y > H - 12) {{
          // Buat cipratan air di bawah
          if (Math.random() < 0.35) {{
            splashes.push({{
              x: d.x,
              y: H - 6 - Math.random() * 8,
              r: 1,
              maxR: 3 + Math.random() * 5,
              alpha: 0.65
            }});
          }}
          d.y = -20;
          d.x = Math.random() * W;
        }}
        if (d.x > W) d.x = 0;
      }}

      // Gambar Cipratan Air
      for (let i = splashes.length - 1; i >= 0; i--) {{
        const sp = splashes[i];
        ctx.strokeStyle = `rgba(186, 230, 253, ${{sp.alpha}})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.ellipse(sp.x, sp.y, sp.r * 1.8, sp.r * 0.6, 0, 0, Math.PI * 2);
        ctx.stroke();
        sp.r += 0.35;
        sp.alpha -= 0.04;
        if (sp.alpha <= 0 || sp.r >= sp.maxR) {{
          splashes.splice(i, 1);
        }}
      }}
    }}

    // Gambar Petir
    if (showLightning) {{
      if (Date.now() > nextLightning) {{
        triggerLightning();
        nextLightning = Date.now() + 2200 + Math.random() * 3800;
      }}
      for (let i = lightningBolts.length - 1; i >= 0; i--) {{
        const bolt = lightningBolts[i];
        ctx.strokeStyle = `rgba(254, 240, 138, ${{bolt.alpha}})`;
        ctx.shadowColor = '#facc15';
        ctx.shadowBlur = 18;
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        for (const seg of bolt.segments) {{
          ctx.moveTo(seg.x1, seg.y1);
          ctx.lineTo(seg.x2, seg.y2);
        }}
        ctx.stroke();
        ctx.shadowBlur = 0;
        bolt.alpha -= 0.07;
        if (bolt.alpha <= 0) {{
          lightningBolts.splice(i, 1);
        }}
      }}
    }}

    requestAnimationFrame(animate);
  }}

  animate();
}})();
</script>
</body>
</html>
"""
    return html
