"""
Komponen Visualisasi & Animasi Cuaca Dinamis (HTML5 Canvas + CSS3)
Menampilkan latar animasi cuaca (hujan, petir, awan bergerak, langit siang/malam)
dengan tata letak teks yang bersih, formal, dan informatif.
"""

import urllib.parse
from datetime import datetime


def classify_weather_scene(weather_desc: str, weather_code: int, local_datetime_str: str) -> dict:
    """
    Menentukan tipe animasi latar dan tema langit berdasarkan deskripsi cuaca BMKG dan jam lokal.
    """
    desc_lower = (weather_desc or "").lower()

    hour = 12
    try:
        dt = datetime.strptime(local_datetime_str[:19], "%Y-%m-%d %H:%M:%S")
        hour = dt.hour
    except Exception:
        pass

    is_night = hour >= 18 or hour < 6
    is_twilight = hour in (5, 6, 17, 18)

    if "petir" in desc_lower or weather_code in (95, 97):
        condition = "thunderstorm"#petir
        rain_count = 170
        cloud_count = 6
    elif "lebat" in desc_lower or weather_code in (63, 65, 81, 82):
        condition = "heavy_rain"#hujan lebat
        rain_count = 150
        cloud_count = 6
    elif "sedang" in desc_lower or weather_code in (61,):
        condition = "moderate_rain"#hujan sedang
        rain_count = 100
        cloud_count = 5
    elif "hujan" in desc_lower or weather_code in (60, 80, 51, 53):
        condition = "light_rain"#hujan ringan
        rain_count = 55
        cloud_count = 4
    elif "kabut" in desc_lower or "kabur" in desc_lower or "asap" in desc_lower or weather_code in (10, 45, 48):
        condition = "fog"#kabut
        rain_count = 0
        cloud_count = 4
    elif "berawan tebal" in desc_lower or weather_code in (4,):
        condition = "overcast"#berawan tebal
        rain_count = 0
        cloud_count = 6
    elif "cerah berawan" in desc_lower or weather_code in (1, 2):
        condition = "partly_cloudy"#cerah berawan
        rain_count = 0
        cloud_count = 3
    elif "berawan" in desc_lower or weather_code in (3,):
        condition = "cloudy"#berawan
        rain_count = 0
        cloud_count = 5
    else:
        condition = "clear"#cerah
        rain_count = 0
        cloud_count = 1

    if condition in ("thunderstorm", "heavy_rain"):
        sky_gradient = "linear-gradient(180deg, #0f172a 0%, #1e293b 55%, #334155 100%)"
    elif condition in ("moderate_rain", "light_rain"):
        if is_night:
            sky_gradient = "linear-gradient(180deg, #090d16 0%, #172554 55%, #1e3a8a 100%)"
        else:
            sky_gradient = "linear-gradient(180deg, #1e293b 0%, #334155 55%, #475569 100%)"
    elif condition == "overcast":
        sky_gradient = "linear-gradient(180deg, #1e293b 0%, #334155 55%, #475569 100%)"
    elif condition == "fog":
        sky_gradient = "linear-gradient(180deg, #334155 0%, #475569 55%, #64748b 100%)"
    else:
        if is_night:
            sky_gradient = "linear-gradient(180deg, #090d16 0%, #0f172a 55%, #1e293b 100%)"
        elif is_twilight:
            sky_gradient = "linear-gradient(180deg, #1e293b 0%, #475569 55%, #7c2d12 100%)"
        else:
            sky_gradient = "linear-gradient(180deg, #0c4a6e 0%, #0369a1 55%, #0284c7 100%)"

    return {
        "condition": condition,
        "is_night": is_night,
        "rain_count": rain_count,
        "cloud_count": cloud_count,
        "sky_gradient": sky_gradient,
    }


def build_animated_weather_html(lokasi: dict, forecast: dict, distance_km: float | None = None) -> str:
    """
    Menghasilkan HTML + Canvas animasi cuaca dengan teks informatif.
    """
    weather_desc = forecast.get("weather_desc", "Cerah Berawan")
    weather_desc_en = forecast.get("weather_desc_en", "")
    weather_code = int(forecast.get("weather", 2) or 2)
    local_dt = forecast.get("local_datetime", "")
    temp = forecast.get("t", "--")
    hu = forecast.get("hu", "--")
    ws = float(forecast.get("ws", 0) or 0)
    wd = forecast.get("wd", "-")
    wd_to = forecast.get("wd_to", "-")
    tcc = forecast.get("tcc", "--")
    tp = forecast.get("tp", 0)
    vs_text = forecast.get("vs_text") or (f"{forecast.get('vs')} m" if forecast.get("vs") else "> 10 km")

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
    lat = float(lokasi.get("lat", 0.0) or 0.0)
    lon = float(lokasi.get("lon", 0.0) or 0.0)
    tz_name = lokasi.get("timezone", "Asia/Jakarta")
    tz_short = "WIB" if "Jakarta" in tz_name or "Pontianak" in tz_name else ("WITA" if "Makassar" in tz_name else "WIT")

    formatted_time = local_dt
    try:
        dt_obj = datetime.strptime(local_dt[:19], "%Y-%m-%d %H:%M:%S")
        hari_map = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        bulan_map = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
        formatted_time = f"{hari_map[dt_obj.weekday()]}, {dt_obj.day} {bulan_map[dt_obj.month]} {dt_obj.year} | {dt_obj.strftime('%H:%M')} {tz_short}"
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
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: transparent;
    color: #f8fafc;
    overflow: hidden;
  }}
  .weather-stage {{
    position: relative;
    width: 100%;
    height: 350px;
    border-radius: 10px;
    background: {scene['sky_gradient']};
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.15);
  }}
  #fxCanvas {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 2;
    pointer-events: none;
  }}
  .lightning-flash {{
    position: absolute;
    inset: 0;
    background: rgba(255, 255, 255, 0.8);
    opacity: 0;
    z-index: 3;
    pointer-events: none;
    transition: opacity 0.06s ease;
  }}
  .sun-orb {{
    position: absolute;
    top: 28px;
    right: 48px;
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: radial-gradient(circle, #fffbeb 0%, #fde047 50%, #f59e0b 100%);
    box-shadow: 0 0 40px 12px rgba(250, 204, 21, 0.45);
    z-index: 1;
    display: {'block' if show_sun else 'none'};
  }}
  .moon-orb {{
    position: absolute;
    top: 30px;
    right: 52px;
    width: 58px;
    height: 58px;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #f8fafc 0%, #cbd5e1 65%, #94a3b8 100%);
    box-shadow: 0 0 30px 8px rgba(226, 232, 240, 0.25);
    z-index: 1;
    display: {'block' if show_moon else 'none'};
  }}
  .clouds-layer {{
    position: absolute;
    inset: 0;
    z-index: 1;
    pointer-events: none;
    overflow: hidden;
  }}
  .cloud {{
    position: absolute;
    background: rgba(255, 255, 255, 0.16);
    border-radius: 999px;
    filter: blur(2px);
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
  .fog-band {{
    position: absolute;
    left: -50%;
    width: 200%;
    height: 85px;
    background: linear-gradient(90deg, transparent 0%, rgba(226,232,240,0.25) 25%, rgba(248,250,252,0.38) 50%, rgba(226,232,240,0.25) 75%, transparent 100%);
    filter: blur(12px);
    z-index: 2;
    display: {'block' if show_fog else 'none'};
    animation: fogDrift 15s ease-in-out infinite alternate;
  }}
  .fog-band.f1 {{ bottom: 90px; }}
  .fog-band.f2 {{ bottom: 18px; animation-duration: 20s; animation-direction: alternate-reverse; }}
  @keyframes fogDrift {{
    0% {{ transform: translateX(-10%); }}
    100% {{ transform: translateX(10%); }}
  }}
  .hud-overlay {{
    position: relative;
    z-index: 5;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
    padding: 20px 24px;
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.25) 0%, rgba(15, 23, 42, 0.72) 100%);
  }}
  .top-bar {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
  }}
  .loc-title {{
    font-size: 1.25rem;
    font-weight: 700;
    color: #ffffff;
  }}
  .loc-sub {{
    font-size: 0.85rem;
    color: #cbd5e1;
    margin-top: 3px;
  }}
  .loc-meta {{
    font-size: 0.76rem;
    color: #94a3b8;
    margin-top: 5px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }}
  .time-box {{
    text-align: right;
    font-size: 0.8rem;
    color: #e2e8f0;
    background: rgba(15, 23, 42, 0.6);
    padding: 6px 12px;
    border-radius: 6px;
    border: 1px solid rgba(255, 255, 255, 0.12);
  }}
  .time-label {{
    font-size: 0.7rem;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  .center-hero {{
    display: flex;
    align-items: center;
    gap: 16px;
    margin: auto 0;
  }}
  .bmkg-icon {{
    width: 64px;
    height: 64px;
    object-fit: contain;
  }}
  .temp-value {{
    font-size: 3.4rem;
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.03em;
  }}
  .cond-text {{
    font-size: 1.05rem;
    font-weight: 600;
    color: #f1f5f9;
    margin-top: 4px;
  }}
  .cond-en {{
    font-size: 0.82rem;
    color: #cbd5e1;
    font-weight: 400;
  }}
  .metrics-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    border-top: 1px solid rgba(255, 255, 255, 0.15);
    padding-top: 12px;
  }}
  .metric-item {{
    display: flex;
    flex-direction: column;
    gap: 2px;
  }}
  .metric-label {{
    font-size: 0.72rem;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.03em;
  }}
  .metric-value {{
    font-size: 0.96rem;
    font-weight: 600;
    color: #f8fafc;
  }}
</style>
</head>
<body>
  <div class="weather-stage">
    <div class="sun-orb"></div>
    <div class="moon-orb"></div>
    <div class="clouds-layer" id="cloudsLayer"></div>
    <div class="fog-band f1"></div>
    <div class="fog-band f2"></div>
    <canvas id="fxCanvas"></canvas>
    <div class="lightning-flash" id="flashOverlay"></div>

    <div class="hud-overlay">
      <div class="top-bar">
        <div>
          <div class="loc-title">{desa}, Kec. {kecamatan}</div>
          <div class="loc-sub">{kotkab}, {provinsi}</div>
          <div class="loc-meta">Kode Wilayah: {adm4} | Koordinat: {lat:.4f}, {lon:.4f}</div>
        </div>
        <div class="time-box">
          <div class="time-label">Waktu Prakiraan</div>
          <div>{formatted_time}</div>
        </div>
      </div>

      <div class="center-hero">
        {f'<img class="bmkg-icon" src="{icon_url}" alt="{weather_desc}" />' if icon_url else ''}
        <div>
          <div class="temp-value">{temp}&deg;C</div>
          <div class="cond-text">
            {weather_desc}
            {f'<span class="cond-en">({weather_desc_en})</span>' if weather_desc_en else ''}
          </div>
        </div>
      </div>

      <div class="metrics-grid">
        <div class="metric-item">
          <span class="metric-label">Kelembapan</span>
          <span class="metric-value">{hu}%</span>
        </div>
        <div class="metric-item">
          <span class="metric-label">Angin ({wd} ke {wd_to})</span>
          <span class="metric-value">{ws} km/jam</span>
        </div>
        <div class="metric-item">
          <span class="metric-label">Tutupan Awan / Hujan</span>
          <span class="metric-value">{tcc}% / {tp} mm</span>
        </div>
        <div class="metric-item">
          <span class="metric-label">Jarak Pandang</span>
          <span class="metric-value">{vs_text}</span>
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

  const cloudsLayer = document.getElementById('cloudsLayer');
  for (let i = 0; i < cloudCount; i++) {{
    const c = document.createElement('div');
    c.className = 'cloud';
    const w = 130 + Math.random() * 140;
    const h = 36 + Math.random() * 26;
    c.style.width = w + 'px';
    c.style.height = h + 'px';
    c.style.top = (18 + i * 28 + Math.random() * 18) + 'px';
    c.style.left = (-180 + (i * 190)) + 'px';
    const baseDuration = Math.max(12, 38 - windSpeed * 0.9) + Math.random() * 14;
    c.style.animationDuration = baseDuration + 's';
    c.style.animationDelay = (-Math.random() * baseDuration) + 's';
    cloudsLayer.appendChild(c);
  }}

  const canvas = document.getElementById('fxCanvas');
  const ctx = canvas.getContext('2d');
  const flashOverlay = document.getElementById('flashOverlay');
  let W = canvas.width = canvas.offsetWidth || 800;
  let H = canvas.height = canvas.offsetHeight || 350;

  window.addEventListener('resize', () => {{
    W = canvas.width = canvas.offsetWidth;
    H = canvas.height = canvas.offsetHeight;
  }});

  const stars = [];
  if (showStars) {{
    for (let i = 0; i < 45; i++) {{
      stars.push({{
        x: Math.random() * W,
        y: Math.random() * (H * 0.6),
        r: 0.8 + Math.random() * 1.4,
        alpha: Math.random(),
        speed: 0.015 + Math.random() * 0.025
      }});
    }}
  }}

  const drops = [];
  const splashes = [];
  const windAngle = Math.min(4.0, (windSpeed / 10) * 1.5);

  for (let i = 0; i < rainCount; i++) {{
    drops.push({{
      x: Math.random() * W,
      y: Math.random() * H,
      len: 14 + Math.random() * 14,
      speed: 10 + Math.random() * 7 + (condition === 'heavy_rain' || condition === 'thunderstorm' ? 4 : 0),
      alpha: 0.35 + Math.random() * 0.4
    }});
  }}

  let lightningBolts = [];
  let nextLightning = Date.now() + 1500 + Math.random() * 2500;

  function triggerLightning() {{
    const startX = 80 + Math.random() * (W - 160);
    const segments = [];
    let currX = startX;
    let currY = 0;
    while (currY < H * 0.75) {{
      const nextX = currX + (Math.random() - 0.5) * 50;
      const nextY = currY + 18 + Math.random() * 24;
      segments.push({{x1: currX, y1: currY, x2: nextX, y2: nextY}});
      currX = nextX;
      currY = nextY;
    }}
    lightningBolts.push({{ segments, alpha: 1.0 }});
    flashOverlay.style.opacity = '0.45';
    setTimeout(() => {{ flashOverlay.style.opacity = '0'; }}, 75);
  }}

  function animate() {{
    ctx.clearRect(0, 0, W, H);

    if (showStars) {{
      for (const s of stars) {{
        s.alpha += s.speed;
        const a = 0.25 + Math.abs(Math.sin(s.alpha)) * 0.7;
        ctx.fillStyle = `rgba(255, 255, 255, ${{a}})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }}
    }}

    if (rainCount > 0) {{
      ctx.lineWidth = condition === 'heavy_rain' || condition === 'thunderstorm' ? 1.6 : 1.2;
      ctx.lineCap = 'round';
      for (const d of drops) {{
        ctx.strokeStyle = `rgba(186, 230, 253, ${{d.alpha}})`;
        ctx.beginPath();
        ctx.moveTo(d.x, d.y);
        ctx.lineTo(d.x + windAngle * 2, d.y + d.len);
        ctx.stroke();

        d.x += windAngle;
        d.y += d.speed;

        if (d.y > H - 10) {{
          if (Math.random() < 0.3) {{
            splashes.push({{
              x: d.x,
              y: H - 6 - Math.random() * 6,
              r: 1,
              maxR: 3 + Math.random() * 4,
              alpha: 0.6
            }});
          }}
          d.y = -20;
          d.x = Math.random() * W;
        }}
        if (d.x > W) d.x = 0;
      }}

      for (let i = splashes.length - 1; i >= 0; i--) {{
        const sp = splashes[i];
        ctx.strokeStyle = `rgba(186, 230, 253, ${{sp.alpha}})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.ellipse(sp.x, sp.y, sp.r * 1.8, sp.r * 0.55, 0, 0, Math.PI * 2);
        ctx.stroke();
        sp.r += 0.32;
        sp.alpha -= 0.04;
        if (sp.alpha <= 0 || sp.r >= sp.maxR) {{
          splashes.splice(i, 1);
        }}
      }}
    }}

    if (showLightning) {{
      if (Date.now() > nextLightning) {{
        triggerLightning();
        nextLightning = Date.now() + 2400 + Math.random() * 3600;
      }}
      for (let i = lightningBolts.length - 1; i >= 0; i--) {{
        const bolt = lightningBolts[i];
        ctx.strokeStyle = `rgba(254, 240, 138, ${{bolt.alpha}})`;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        for (const seg of bolt.segments) {{
          ctx.moveTo(seg.x1, seg.y1);
          ctx.lineTo(seg.x2, seg.y2);
        }}
        ctx.stroke();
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
