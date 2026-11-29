"""
Modul Data Wilayah Indonesia Lengkap (Sabang sampai Merauke)
Memuat seluruh data kode wilayah tingkat I (Provinsi), tingkat II (Kabupaten/Kota),
tingkat III (Kecamatan), hingga tingkat IV (Desa/Kelurahan - adm4) dari file `wilayah_full.csv`
(lebih dari 83.000 desa/kelurahan di seluruh Indonesia).
"""

import csv
import math
import os
import re
import requests

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wilayah_full.csv")
SQL_SOURCE_URL = "https://raw.githubusercontent.com/cahyadsn/wilayah/master/db/wilayah.sql"

# Titik referensi kota/kabupaten di seluruh kepulauan Indonesia (38 Provinsi) untuk marker peta & fallback koordinat
KOTA_REFERENSI_PETA = [
    {"nama": "Sabang", "provinsi": "Aceh", "adm4": "11.72.01.2004", "lat": 5.8897, "lon": 95.3164},
    {"nama": "Banda Aceh", "provinsi": "Aceh", "adm4": "11.71.01.2001", "lat": 5.5540, "lon": 95.3175},
    {"nama": "Medan", "provinsi": "Sumatera Utara", "adm4": "12.71.01.1001", "lat": 3.5752, "lon": 98.6888},
    {"nama": "Padang", "provinsi": "Sumatera Barat", "adm4": "13.71.01.1001", "lat": -0.9634, "lon": 100.3547},
    {"nama": "Pekanbaru", "provinsi": "Riau", "adm4": "14.71.01.1002", "lat": 0.5262, "lon": 101.4385},
    {"nama": "Tanjungpinang", "provinsi": "Kepulauan Riau", "adm4": "21.72.01.1001", "lat": 0.9186, "lon": 104.4463},
    {"nama": "Jambi", "provinsi": "Jambi", "adm4": "15.71.01.1001", "lat": -1.6101, "lon": 103.5820},
    {"nama": "Bengkulu", "provinsi": "Bengkulu", "adm4": "17.71.01.1001", "lat": -3.8168, "lon": 102.3154},
    {"nama": "Palembang", "provinsi": "Sumatera Selatan", "adm4": "16.71.01.1001", "lat": -2.9909, "lon": 104.7458},
    {"nama": "Pangkalpinang", "provinsi": "Kep. Bangka Belitung", "adm4": "19.71.01.1004", "lat": -2.1316, "lon": 106.1169},
    {"nama": "Bandar Lampung", "provinsi": "Lampung", "adm4": "18.71.01.1003", "lat": -5.3822, "lon": 105.2580},
    {"nama": "Serang", "provinsi": "Banten", "adm4": "36.73.01.1001", "lat": -6.1200, "lon": 106.1503},
    {"nama": "Jakarta Pusat", "provinsi": "DKI Jakarta", "adm4": "31.71.01.1001", "lat": -6.1764, "lon": 106.8267},
    {"nama": "Bandung", "provinsi": "Jawa Barat", "adm4": "32.73.01.1001", "lat": -6.8673, "lon": 107.5897},
    {"nama": "Cirebon", "provinsi": "Jawa Barat", "adm4": "32.74.01.1001", "lat": -6.7063, "lon": 108.5570},
    {"nama": "Karangpucung (Cilacap)", "provinsi": "Jawa Tengah", "adm4": "33.01.12.2005", "lat": -7.4093, "lon": 108.8919},
    {"nama": "Purwokerto (Banyumas)", "provinsi": "Jawa Tengah", "adm4": "33.02.24.1006", "lat": -7.4452, "lon": 109.2341},
    {"nama": "Semarang", "provinsi": "Jawa Tengah", "adm4": "33.74.01.1001", "lat": -6.9825, "lon": 110.4208},
    {"nama": "Surakarta", "provinsi": "Jawa Tengah", "adm4": "33.72.01.1001", "lat": -7.5685, "lon": 110.7937},
    {"nama": "Yogyakarta", "provinsi": "DI Yogyakarta", "adm4": "34.71.01.1001", "lat": -7.7819, "lon": 110.3547},
    {"nama": "Surabaya", "provinsi": "Jawa Timur", "adm4": "35.78.01.1001", "lat": -7.3347, "lon": 112.6951},
    {"nama": "Malang", "provinsi": "Jawa Timur", "adm4": "35.73.01.1001", "lat": -7.9422, "lon": 112.6468},
    {"nama": "Denpasar", "provinsi": "Bali", "adm4": "51.71.01.1001", "lat": -8.7058, "lon": 115.2229},
    {"nama": "Mataram", "provinsi": "Nusa Tenggara Barat", "adm4": "52.71.01.1004", "lat": -8.5762, "lon": 116.0825},
    {"nama": "Kupang", "provinsi": "Nusa Tenggara Timur", "adm4": "53.71.01.1001", "lat": -10.1846, "lon": 123.5624},
    {"nama": "Pontianak", "provinsi": "Kalimantan Barat", "adm4": "61.71.01.1002", "lat": -0.0448, "lon": 109.3379},
    {"nama": "Palangka Raya", "provinsi": "Kalimantan Tengah", "adm4": "62.71.01.1001", "lat": -2.2089, "lon": 113.9248},
    {"nama": "Banjarmasin", "provinsi": "Kalimantan Selatan", "adm4": "63.71.01.1001", "lat": -3.3396, "lon": 114.5901},
    {"nama": "Samarinda", "provinsi": "Kalimantan Timur", "adm4": "64.72.01.1001", "lat": -0.5736, "lon": 117.1636},
    {"nama": "Balikpapan", "provinsi": "Kalimantan Timur", "adm4": "64.71.01.1001", "lat": -1.2379, "lon": 116.9684},
    {"nama": "Tarakan", "provinsi": "Kalimantan Utara", "adm4": "65.71.01.1001", "lat": 3.3144, "lon": 117.5791},
    {"nama": "Manado", "provinsi": "Sulawesi Utara", "adm4": "71.71.01.1001", "lat": 1.5310, "lon": 124.8442},
    {"nama": "Gorontalo", "provinsi": "Gorontalo", "adm4": "75.71.01.1001", "lat": 0.5335, "lon": 123.0413},
    {"nama": "Palu", "provinsi": "Sulawesi Tengah", "adm4": "72.71.01.1004", "lat": -0.8917, "lon": 119.8707},
    {"nama": "Mamuju", "provinsi": "Sulawesi Barat", "adm4": "76.02.01.1002", "lat": -2.6778, "lon": 118.8872},
    {"nama": "Makassar", "provinsi": "Sulawesi Selatan", "adm4": "73.71.01.1001", "lat": -5.1588, "lon": 119.4063},
    {"nama": "Kendari", "provinsi": "Sulawesi Tenggara", "adm4": "74.71.01.1005", "lat": -3.9675, "lon": 122.5150},
    {"nama": "Ternate", "provinsi": "Maluku Utara", "adm4": "82.71.01.1001", "lat": 0.7893, "lon": 127.3624},
    {"nama": "Ambon", "provinsi": "Maluku", "adm4": "81.71.01.2001", "lat": -3.7131, "lon": 128.1636},
    {"nama": "Sorong", "provinsi": "Papua Barat Daya", "adm4": "96.71.01.1001", "lat": -0.8762, "lon": 131.2558},
    {"nama": "Manokwari", "provinsi": "Papua Barat", "adm4": "92.02.12.1001", "lat": -0.8615, "lon": 134.0620},
    {"nama": "Nabire", "provinsi": "Papua Tengah", "adm4": "94.01.01.1001", "lat": -3.3667, "lon": 135.4964},
    {"nama": "Wamena", "provinsi": "Papua Pegunungan", "adm4": "95.01.01.1001", "lat": -4.0970, "lon": 138.9513},
    {"nama": "Jayapura", "provinsi": "Papua", "adm4": "91.71.01.1001", "lat": -2.5337, "lon": 140.7181},
    {"nama": "Merauke", "provinsi": "Papua Selatan", "adm4": "93.01.01.1002", "lat": -8.4932, "lon": 140.4018},
]


def ensure_csv_exists() -> None:
    """Mengunduh file CSV kode wilayah 38 Provinsi seluruh Indonesia jika belum ada di folder proyek."""
    if os.path.exists(CSV_PATH) and os.path.getsize(CSV_PATH) > 100000:
        return
    resp = requests.get(SQL_SOURCE_URL, timeout=25)
    resp.raise_for_status()
    rows = re.findall(r"\('([0-9.]+)',\s*'((?:[^']|'')+)'\)", resp.text)
    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for code, name in rows:
            writer.writerow([code, name.replace("''", "'")])


def load_wilayah_database() -> dict:
    """
    Membaca wilayah_full.csv (Sabang - Merauke) dan membentuk struktur indeks:
    - provinsi: { '33': 'JAWA TENGAH', ... }
    - kabkota: { '33.01': 'KAB. CILACAP', ... }
    - kecamatan: { '33.01.12': 'Karangpucung', ... }
    - desa_list: list dict setiap adm4 beserta teks pencarian lengkap
    - by_adm4: dict lookup cepat adm4 -> detail wilayah
    """
    ensure_csv_exists()

    provinsi = {}
    kabkota = {}
    kecamatan = {}
    raw_adm4 = []

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 2:
                continue
            code = row[0].strip()
            name = row[1].strip()
            clen = len(code)
            if clen == 2:
                provinsi[code] = name.title()
            elif clen == 5:
                kabkota[code] = name.title()
            elif clen == 8:
                kecamatan[code] = name
            elif clen == 13:
                raw_adm4.append((code, name))

    desa_list = []
    by_adm4 = {}

    for code, desa_name in raw_adm4:
        adm1 = code[:2]
        adm2 = code[:5]
        adm3 = code[:8]
        prov_name = provinsi.get(adm1, "")
        kab_name = kabkota.get(adm2, "")
        kec_name = kecamatan.get(adm3, "")
        label = f"{desa_name}, Kec. {kec_name}, {kab_name}, {prov_name} ({code})"
        search_blob = f"{desa_name} {kec_name} {kab_name} {prov_name} {code}".lower()

        entry = {
            "adm4": code,
            "adm3": adm3,
            "adm2": adm2,
            "adm1": adm1,
            "desa": desa_name,
            "desa_lower": desa_name.lower(),
            "kecamatan": kec_name,
            "kec_lower": kec_name.lower(),
            "kabkota": kab_name,
            "provinsi": prov_name,
            "label": label,
            "search_blob": search_blob,
        }
        desa_list.append(entry)
        by_adm4[code] = entry

    return {
        "provinsi": provinsi,
        "kabkota": kabkota,
        "kecamatan": kecamatan,
        "desa_list": desa_list,
        "by_adm4": by_adm4,
    }


def search_wilayah(db: dict, query: str, limit: int = 80) -> list[dict]:
    """
    Mencari wilayah tingkat desa/kelurahan (adm4) dari Sabang sampai Merauke
    berdasarkan kata kunci nama desa, kecamatan, kabupaten/kota, atau kode adm4.
    Contoh: 'karangpucung', 'karangpucung cilacap', 'purwokerto', '33.01.12.2005'.
    """
    q = (query or "").strip().lower()
    if not q:
        return []

    tokens = [t for t in re.split(r"[\s,]+", q) if t]
    if not tokens:
        return []

    exact_desa = []
    prefix_desa = []
    exact_kec = []
    other_matches = []

    first_tok = tokens[0]
    for item in db["desa_list"]:
        blob = item["search_blob"]
        if not all(tok in blob for tok in tokens):
            continue

        d_low = item["desa_lower"]
        k_low = item["kec_lower"]

        if d_low == q or d_low == first_tok:
            exact_desa.append(item)
        elif d_low.startswith(first_tok):
            prefix_desa.append(item)
        elif k_low == first_tok or k_low.startswith(first_tok):
            exact_kec.append(item)
        else:
            other_matches.append(item)

        if len(exact_desa) >= limit:
            break

    combined = exact_desa + prefix_desa + exact_kec + other_matches
    return combined[:limit]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Menghitung jarak permukaan bumi (km) antara dua titik koordinat."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def find_nearest_reference(lat: float, lon: float) -> tuple[dict, float]:
    """Mencari titik referensi kota terdekat berdasarkan jarak koordinat."""
    best = KOTA_REFERENSI_PETA[0]
    best_dist = float("inf")
    for item in KOTA_REFERENSI_PETA:
        d = haversine_km(lat, lon, item["lat"], item["lon"])
        if d < best_dist:
            best_dist = d
            best = item
    return best, best_dist


def resolve_map_click_to_adm4(db: dict, lat: float, lon: float) -> tuple[str, float | None]:
    """
    Menentukan kode wilayah adm4 saat pengguna mengklik titik koordinat (lat, lon) di peta:
    1. Jika klik sangat dekat (< 8 km) dengan marker kota referensi di peta, langsung gunakan marker tersebut.
    2. Jika pengguna mengklik area bebas di peta Indonesia, gunakan Reverse Geocoding (OpenStreetMap Nominatim)
       untuk mendeteksi nama desa/kelurahan, kecamatan, dan kabupaten di titik tersebut, lalu cocokkan
       dengan database 83.000+ wilayah adm4.
    3. Jika tidak ditemukan (misalnya klik di laut lepas), fallback ke kota referensi terdekat.
    """
    nearest_ref, dist_km = find_nearest_reference(lat, lon)
    if dist_km <= 8.0:
        return nearest_ref["adm4"], dist_km

    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": lat, "lon": lon, "format": "json", "zoom": 14, "addressdetails": 1},
            headers={"User-Agent": "BMKG-Streamlit-Dashboard-ID/1.0"},
            timeout=3.5,
        )
        if resp.status_code == 200:
            addr = resp.json().get("address", {})
            village = (
                addr.get("village")
                or addr.get("suburb")
                or addr.get("neighbourhood")
                or addr.get("hamlet")
                or addr.get("town")
                or ""
            )
            subdistrict = addr.get("municipality") or addr.get("city_district") or ""
            regency = addr.get("county") or addr.get("city") or ""
            state = addr.get("state") or ""

            # Bersihkan awalan umum agar pencocokan nama akurat
            clean_reg = re.sub(r"^(kabupaten|kota)\s+", "", regency.lower()).strip()
            clean_sub = re.sub(r"^(kecamatan|distrik)\s+", "", subdistrict.lower()).strip()
            clean_vil = re.sub(r"^(desa|kelurahan)\s+", "", village.lower()).strip()

            # Prioritas 1: Cocokkan Desa + Kabupaten/Kota
            if clean_vil and clean_reg:
                matches = search_wilayah(db, f"{clean_vil} {clean_reg}", limit=5)
                if matches:
                    return matches[0]["adm4"], 0.0

            # Prioritas 2: Cocokkan Desa + Provinsi
            if clean_vil and state:
                matches = search_wilayah(db, f"{clean_vil} {state}", limit=5)
                if matches:
                    return matches[0]["adm4"], 0.0

            # Prioritas 3: Cocokkan Kecamatan + Kabupaten/Kota
            if clean_sub and clean_reg:
                matches = search_wilayah(db, f"{clean_sub} {clean_reg}", limit=5)
                if matches:
                    return matches[0]["adm4"], 0.0

            # Prioritas 4: Cocokkan Kabupaten/Kota saja
            if clean_reg:
                matches = search_wilayah(db, clean_reg, limit=5)
                if matches:
                    return matches[0]["adm4"], 0.0
    except Exception:
        pass

    return nearest_ref["adm4"], dist_km
