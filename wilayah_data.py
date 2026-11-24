"""
Dataset Wilayah Indonesia (Kode Wilayah Tingkat IV / adm4 Kemendagri & Koordinat)
Mencakup kota-kota utama & ibu kota provinsi dari Sabang sampai Merauke (38 Provinsi),
lengkap dengan fungsi pencarian titik terdekat (Haversine) saat pengguna mengklik
titik mana saja di Peta Indonesia.
"""

import math

# Daftar titik wilayah utama di seluruh Kepulauan Indonesia (Sabang - Merauke)
# Setiap entri memiliki kode adm4 valid BMKG, nama kota/daerah, provinsi, dan koordinat (lat, lon).
WILAYAH_INDONESIA = [
    # --- SUMATERA ---
    {"id": "sabang", "nama": "Sabang (Kota Atas)", "kotkab": "Kota Sabang", "provinsi": "Aceh", "adm4": "11.72.01.2001", "lat": 5.8897, "lon": 95.3164, "pulau": "Sumatera"},
    {"id": "banda_aceh", "nama": "Banda Aceh (Baiturrahman)", "kotkab": "Kota Banda Aceh", "provinsi": "Aceh", "adm4": "11.71.01.2001", "lat": 5.5540, "lon": 95.3175, "pulau": "Sumatera"},
    {"id": "lhokseumawe", "nama": "Lhokseumawe (Banda Sakti)", "kotkab": "Kota Lhokseumawe", "provinsi": "Aceh", "adm4": "11.73.02.2001", "lat": 5.1801, "lon": 97.1507, "pulau": "Sumatera"},
    {"id": "medan", "nama": "Medan (Medan Kota)", "kotkab": "Kota Medan", "provinsi": "Sumatera Utara", "adm4": "12.71.01.1001", "lat": 3.5752, "lon": 98.6888, "pulau": "Sumatera"},
    {"id": "pematangsiantar", "nama": "Pematangsiantar", "kotkab": "Kota Pematangsiantar", "provinsi": "Sumatera Utara", "adm4": "12.72.01.1001", "lat": 2.9595, "lon": 99.0682, "pulau": "Sumatera"},
    {"id": "gunungsitoli", "nama": "Gunungsitoli (Nias)", "kotkab": "Kota Gunungsitoli", "provinsi": "Sumatera Utara", "adm4": "12.78.01.1001", "lat": 1.2859, "lon": 97.6180, "pulau": "Sumatera"},
    {"id": "padang", "nama": "Padang (Padang Selatan)", "kotkab": "Kota Padang", "provinsi": "Sumatera Barat", "adm4": "13.71.01.1001", "lat": -0.9634, "lon": 100.3547, "pulau": "Sumatera"},
    {"id": "bukittinggi", "nama": "Bukittinggi (Guguak Panjang)", "kotkab": "Kota Bukittinggi", "provinsi": "Sumatera Barat", "adm4": "13.75.01.1001", "lat": -0.3039, "lon": 100.3692, "pulau": "Sumatera"},
    {"id": "pekanbaru", "nama": "Pekanbaru (Sukajadi)", "kotkab": "Kota Pekanbaru", "provinsi": "Riau", "adm4": "14.71.01.1002", "lat": 0.5262, "lon": 101.4385, "pulau": "Sumatera"},
    {"id": "dumai", "nama": "Dumai (Dumai Barat)", "kotkab": "Kota Dumai", "provinsi": "Riau", "adm4": "14.72.01.1002", "lat": 1.6675, "lon": 101.4431, "pulau": "Sumatera"},
    {"id": "tanjungpinang", "nama": "Tanjungpinang", "kotkab": "Kota Tanjungpinang", "provinsi": "Kepulauan Riau", "adm4": "21.72.01.1001", "lat": 0.9186, "lon": 104.4463, "pulau": "Sumatera"},
    {"id": "batam", "nama": "Batam (Belakang Padang / Batam)", "kotkab": "Kota Batam", "provinsi": "Kepulauan Riau", "adm4": "21.71.01.1001", "lat": 1.1301, "lon": 104.0529, "pulau": "Sumatera"},
    {"id": "jambi", "nama": "Jambi (Telanaipura)", "kotkab": "Kota Jambi", "provinsi": "Jambi", "adm4": "15.71.01.1001", "lat": -1.6101, "lon": 103.5820, "pulau": "Sumatera"},
    {"id": "bengkulu", "nama": "Bengkulu (Selebar)", "kotkab": "Kota Bengkulu", "provinsi": "Bengkulu", "adm4": "17.71.01.1001", "lat": -3.8168, "lon": 102.3154, "pulau": "Sumatera"},
    {"id": "palembang", "nama": "Palembang (Ilir Barat II)", "kotkab": "Kota Palembang", "provinsi": "Sumatera Selatan", "adm4": "16.71.01.1001", "lat": -2.9909, "lon": 104.7458, "pulau": "Sumatera"},
    {"id": "pangkalpinang", "nama": "Pangkalpinang (Bukit Intan)", "kotkab": "Kota Pangkalpinang", "provinsi": "Kepulauan Bangka Belitung", "adm4": "19.71.01.1001", "lat": -2.1316, "lon": 106.1169, "pulau": "Sumatera"},
    {"id": "bandar_lampung", "nama": "Bandar Lampung (Kedaton)", "kotkab": "Kota Bandar Lampung", "provinsi": "Lampung", "adm4": "18.71.01.1001", "lat": -5.3822, "lon": 105.2580, "pulau": "Sumatera"},

    # --- JAWA ---
    {"id": "serang", "nama": "Serang (Pusat Kota)", "kotkab": "Kota Serang", "provinsi": "Banten", "adm4": "36.73.01.1001", "lat": -6.1200, "lon": 106.1503, "pulau": "Jawa"},
    {"id": "tangerang", "nama": "Tangerang (Pusat Kota)", "kotkab": "Kota Tangerang", "provinsi": "Banten", "adm4": "36.71.01.1001", "lat": -6.1783, "lon": 106.6319, "pulau": "Jawa"},
    {"id": "jakarta_pusat", "nama": "Jakarta Pusat (Gambir)", "kotkab": "Kota Adm. Jakarta Pusat", "provinsi": "DKI Jakarta", "adm4": "31.71.01.1001", "lat": -6.1764, "lon": 106.8267, "pulau": "Jawa"},
    {"id": "jakarta_selatan", "nama": "Jakarta Selatan (Tebet)", "kotkab": "Kota Adm. Jakarta Selatan", "provinsi": "DKI Jakarta", "adm4": "31.74.01.1001", "lat": -6.2260, "lon": 106.8584, "pulau": "Jawa"},
    {"id": "bogor", "nama": "Bogor (Bogor Selatan)", "kotkab": "Kota Bogor", "provinsi": "Jawa Barat", "adm4": "32.71.01.1001", "lat": -6.6219, "lon": 106.8077, "pulau": "Jawa"},
    {"id": "bandung", "nama": "Bandung (Sukasari)", "kotkab": "Kota Bandung", "provinsi": "Jawa Barat", "adm4": "32.73.01.1001", "lat": -6.8673, "lon": 107.5897, "pulau": "Jawa"},
    {"id": "cirebon", "nama": "Cirebon (Kejaksan)", "kotkab": "Kota Cirebon", "provinsi": "Jawa Barat", "adm4": "32.74.01.1001", "lat": -6.7063, "lon": 108.5570, "pulau": "Jawa"},
    {"id": "semarang", "nama": "Semarang (Semarang Tengah)", "kotkab": "Kota Semarang", "provinsi": "Jawa Tengah", "adm4": "33.74.01.1001", "lat": -6.9825, "lon": 110.4208, "pulau": "Jawa"},
    {"id": "surakarta", "nama": "Surakarta / Solo (Laweyan)", "kotkab": "Kota Surakarta", "provinsi": "Jawa Tengah", "adm4": "33.72.01.1001", "lat": -7.5685, "lon": 110.7937, "pulau": "Jawa"},
    {"id": "tegal", "nama": "Tegal (Tegal Barat)", "kotkab": "Kota Tegal", "provinsi": "Jawa Tengah", "adm4": "33.76.01.1001", "lat": -6.8647, "lon": 109.1246, "pulau": "Jawa"},
    {"id": "yogyakarta", "nama": "Yogyakarta (Tegalrejo / Malioboro)", "kotkab": "Kota Yogyakarta", "provinsi": "DI Yogyakarta", "adm4": "34.71.01.1001", "lat": -7.7819, "lon": 110.3547, "pulau": "Jawa"},
    {"id": "surabaya", "nama": "Surabaya (Karangpilang)", "kotkab": "Kota Surabaya", "provinsi": "Jawa Timur", "adm4": "35.78.01.1001", "lat": -7.3347, "lon": 112.6951, "pulau": "Jawa"},
    {"id": "malang", "nama": "Malang (Blimbing)", "kotkab": "Kota Malang", "provinsi": "Jawa Timur", "adm4": "35.73.01.1001", "lat": -7.9422, "lon": 112.6468, "pulau": "Jawa"},
    {"id": "madiun", "nama": "Madiun (Kartoharjo)", "kotkab": "Kota Madiun", "provinsi": "Jawa Timur", "adm4": "35.77.01.1001", "lat": -7.6298, "lon": 111.5300, "pulau": "Jawa"},

    # --- BALI & NUSA TENGGARA ---
    {"id": "denpasar", "nama": "Denpasar (Denpasar Selatan)", "kotkab": "Kota Denpasar", "provinsi": "Bali", "adm4": "51.71.01.1001", "lat": -8.7058, "lon": 115.2229, "pulau": "Bali & Nusra"},
    {"id": "mataram", "nama": "Mataram (Ampenan)", "kotkab": "Kota Mataram", "provinsi": "Nusa Tenggara Barat", "adm4": "52.71.01.1001", "lat": -8.5762, "lon": 116.0825, "pulau": "Bali & Nusra"},
    {"id": "bima", "nama": "Bima (Rasanae Barat)", "kotkab": "Kota Bima", "provinsi": "Nusa Tenggara Barat", "adm4": "52.72.01.1001", "lat": -8.4557, "lon": 118.7275, "pulau": "Bali & Nusra"},
    {"id": "kupang", "nama": "Kupang (Alak)", "kotkab": "Kota Kupang", "provinsi": "Nusa Tenggara Timur", "adm4": "53.71.01.1001", "lat": -10.1846, "lon": 123.5624, "pulau": "Bali & Nusra"},
    {"id": "labuan_bajo", "nama": "Labuan Bajo (Komodo)", "kotkab": "Kab. Manggarai Barat", "provinsi": "Nusa Tenggara Timur", "adm4": "53.15.05.1024", "lat": -8.4964, "lon": 119.8877, "pulau": "Bali & Nusra"},

    # --- KALIMANTAN ---
    {"id": "pontianak", "nama": "Pontianak (Pontianak Selatan)", "kotkab": "Kota Pontianak", "provinsi": "Kalimantan Barat", "adm4": "61.71.01.1001", "lat": -0.0448, "lon": 109.3379, "pulau": "Kalimantan"},
    {"id": "singkawang", "nama": "Singkawang (Singkawang Tengah)", "kotkab": "Kota Singkawang", "provinsi": "Kalimantan Barat", "adm4": "61.72.01.1001", "lat": 0.9082, "lon": 108.9873, "pulau": "Kalimantan"},
    {"id": "palangkaraya", "nama": "Palangka Raya (Pahandut)", "kotkab": "Kota Palangka Raya", "provinsi": "Kalimantan Tengah", "adm4": "62.71.01.1001", "lat": -2.2089, "lon": 113.9248, "pulau": "Kalimantan"},
    {"id": "banjarmasin", "nama": "Banjarmasin (Banjarmasin Selatan)", "kotkab": "Kota Banjarmasin", "provinsi": "Kalimantan Selatan", "adm4": "63.71.01.1001", "lat": -3.3396, "lon": 114.5901, "pulau": "Kalimantan"},
    {"id": "banjarbaru", "nama": "Banjarbaru (Landasan Ulin)", "kotkab": "Kota Banjarbaru", "provinsi": "Kalimantan Selatan", "adm4": "63.72.02.1003", "lat": -3.4426, "lon": 114.7495, "pulau": "Kalimantan"},
    {"id": "samarinda", "nama": "Samarinda (Palaran)", "kotkab": "Kota Samarinda", "provinsi": "Kalimantan Timur", "adm4": "64.72.01.1001", "lat": -0.5736, "lon": 117.1636, "pulau": "Kalimantan"},
    {"id": "balikpapan", "nama": "Balikpapan (Balikpapan Timur)", "kotkab": "Kota Balikpapan", "provinsi": "Kalimantan Timur", "adm4": "64.71.01.1001", "lat": -1.2379, "lon": 116.9684, "pulau": "Kalimantan"},
    {"id": "tarakan", "nama": "Tarakan (Tarakan Barat)", "kotkab": "Kota Tarakan", "provinsi": "Kalimantan Utara", "adm4": "65.71.01.1001", "lat": 3.3144, "lon": 117.5791, "pulau": "Kalimantan"},

    # --- SULAWESI ---
    {"id": "manado", "nama": "Manado (Bunaken / Manado)", "kotkab": "Kota Manado", "provinsi": "Sulawesi Utara", "adm4": "71.71.01.1001", "lat": 1.5310, "lon": 124.8442, "pulau": "Sulawesi"},
    {"id": "gorontalo", "nama": "Gorontalo (Kota Barat)", "kotkab": "Kota Gorontalo", "provinsi": "Gorontalo", "adm4": "75.71.01.1001", "lat": 0.5335, "lon": 123.0413, "pulau": "Sulawesi"},
    {"id": "palu", "nama": "Palu (Palu Timur)", "kotkab": "Kota Palu", "provinsi": "Sulawesi Tengah", "adm4": "72.71.01.1001", "lat": -0.8917, "lon": 119.8707, "pulau": "Sulawesi"},
    {"id": "mamuju", "nama": "Mamuju (Binanga)", "kotkab": "Kab. Mamuju", "provinsi": "Sulawesi Barat", "adm4": "76.02.01.1001", "lat": -2.6778, "lon": 118.8872, "pulau": "Sulawesi"},
    {"id": "makassar", "nama": "Makassar (Mariso)", "kotkab": "Kota Makassar", "provinsi": "Sulawesi Selatan", "adm4": "73.71.01.1001", "lat": -5.1588, "lon": 119.4063, "pulau": "Sulawesi"},
    {"id": "parepare", "nama": "Parepare (Bacukiki)", "kotkab": "Kota Parepare", "provinsi": "Sulawesi Selatan", "adm4": "73.72.01.1001", "lat": -4.0270, "lon": 119.6445, "pulau": "Sulawesi"},
    {"id": "kendari", "nama": "Kendari (Mandonga)", "kotkab": "Kota Kendari", "provinsi": "Sulawesi Tenggara", "adm4": "74.71.01.1001", "lat": -3.9675, "lon": 122.5150, "pulau": "Sulawesi"},
    {"id": "baubau", "nama": "Baubau (Betoambari)", "kotkab": "Kota Baubau", "provinsi": "Sulawesi Tenggara", "adm4": "74.72.01.1001", "lat": -5.4770, "lon": 122.5960, "pulau": "Sulawesi"},

    # --- MALUKU & PAPUA ---
    {"id": "ternate", "nama": "Ternate (Pulau Ternate)", "kotkab": "Kota Ternate", "provinsi": "Maluku Utara", "adm4": "82.71.01.1001", "lat": 0.7893, "lon": 127.3624, "pulau": "Maluku & Papua"},
    {"id": "ambon", "nama": "Ambon (Nusaniwe)", "kotkab": "Kota Ambon", "provinsi": "Maluku", "adm4": "81.71.01.1001", "lat": -3.7131, "lon": 128.1636, "pulau": "Maluku & Papua"},
    {"id": "tual", "nama": "Tual (Pulau Dullah)", "kotkab": "Kota Tual", "provinsi": "Maluku", "adm4": "81.72.02.1001", "lat": -5.6358, "lon": 132.7423, "pulau": "Maluku & Papua"},
    {"id": "sorong", "nama": "Sorong (Sorong Kota)", "kotkab": "Kota Sorong", "provinsi": "Papua Barat Daya", "adm4": "92.71.01.1001", "lat": -0.8762, "lon": 131.2558, "pulau": "Maluku & Papua"},
    {"id": "manokwari", "nama": "Manokwari (Manokwari Barat)", "kotkab": "Kab. Manokwari", "provinsi": "Papua Barat", "adm4": "92.02.12.1001", "lat": -0.8615, "lon": 134.0620, "pulau": "Maluku & Papua"},
    {"id": "nabire", "nama": "Nabire (Papua Tengah)", "kotkab": "Kab. Nabire", "provinsi": "Papua Tengah", "adm4": "94.01.01.1001", "lat": -3.3667, "lon": 135.4964, "pulau": "Maluku & Papua"},
    {"id": "timika", "nama": "Timika (Mimika Baru)", "kotkab": "Kab. Mimika", "provinsi": "Papua Tengah", "adm4": "94.04.01.1001", "lat": -4.5468, "lon": 136.8833, "pulau": "Maluku & Papua"},
    {"id": "wamena", "nama": "Wamena (Jayawijaya)", "kotkab": "Kab. Jayawijaya", "provinsi": "Papua Pegunungan", "adm4": "95.01.01.1001", "lat": -4.0970, "lon": 138.9513, "pulau": "Maluku & Papua"},
    {"id": "jayapura", "nama": "Jayapura (Jayapura Utara)", "kotkab": "Kota Jayapura", "provinsi": "Papua", "adm4": "91.71.01.1001", "lat": -2.5337, "lon": 140.7181, "pulau": "Maluku & Papua"},
    {"id": "merauke", "nama": "Merauke (Mandala / Merauke)", "kotkab": "Kab. Merauke", "provinsi": "Papua Selatan", "adm4": "93.01.01.1001", "lat": -8.4932, "lon": 140.4018, "pulau": "Maluku & Papua"},
]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Menghitung jarak permukaan bumi (km) antara dua titik koordinat (lat, lon)."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def find_nearest_wilayah(lat: float, lon: float) -> tuple[dict, float]:
    """
    Mencari wilayah dalam dataset WILAYAH_INDONESIA yang paling dekat dengan
    titik (lat, lon) yang diklik pengguna di peta.
    Mengembalikan tuple: (dict_wilayah, jarak_km).
    """
    best_item = WILAYAH_INDONESIA[0]
    best_dist = float("inf")
    for item in WILAYAH_INDONESIA:
        dist = haversine_km(lat, lon, item["lat"], item["lon"])
        if dist < best_dist:
            best_dist = dist
            best_item = item
    return best_item, best_dist


def get_wilayah_by_adm4(adm4: str) -> dict | None:
    """Mencari wilayah berdasarkan kode adm4."""
    for item in WILAYAH_INDONESIA:
        if item["adm4"] == adm4:
            return item
    return None
