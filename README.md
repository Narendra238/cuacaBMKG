# Dashboard Prakiraan Cuaca BMKG Indonesia

Dashboard interaktif berbasis **Python** dan **Streamlit** untuk memantau prakiraan cuaca seluruh wilayah Indonesia dari Sabang sampai Merauke hingga tingkat desa/kelurahan (`adm4`) menggunakan layanan Data Terbuka publik **BMKG (Badan Meteorologi, Klimatologi, dan Geofisika)**.

Proyek ini bersifat **Open Source (Non-Paten)** dan dikembangkan oleh **Muhammad Narendra Hawari**. Siapa pun dipersilakan dengan senang hati untuk mengakses, mempelajari, menggunakan, maupun mengembangkan kode di dalam repositori ini.

## Akses Demo Langsung (Live Web App)

Anda dapat langsung mencoba dan mengakses dashboard ini melalui browser tanpa perlu instalasi di:

- **Live Dashboard**: [https://cuacaindonesiabagiannaren.streamlit.app/](https://cuacaindonesiabagiannaren.streamlit.app/)

---

## Fitur Utama

1. **Peta Interaktif Indonesia**

   - Menggunakan Folium dengan dua pilihan tema peta dasar: *OpenStreetMap (Terang)* dan *Esri World Imagery (Satelit)*.
   - Mendukung klik bebas di titik koordinat mana saja pada peta untuk mendeteksi wilayah desa/kelurahan terdekat dan langsung memuat prakiraan cuacanya.
2. **Database Lengkap 83.762 Wilayah Desa/Kelurahan (38 Provinsi, Sabang - Merauke)**

   - Mencakup seluruh kode wilayah administrasi tingkat I (Provinsi), tingkat II (Kabupaten/Kota), tingkat III (Kecamatan), hingga tingkat IV (Desa/Kelurahan / `adm4`).
   - Dilengkapi fitur pencarian cepat berdasarkan nama desa, kecamatan, kabupaten/kota (misalnya mengetik `karangpucung`, `sabang`, atau `merauke`), serta navigasi filter berjenjang.
3. **Visualisasi & Animasi Kondisi Cuaca Dinamis**

   - Menampilkan latar animasi kondisi cuaca berbasis HTML5 Canvas dan CSS3 (hujan ringan, hujan lebat, kilatan petir, pergerakan awan yang mengikuti kecepatan angin, kabut, serta siklus langit siang/malam) sesuai data prakiraan BMKG.
   - Tersedia fitur **Putar Time-Lapse** untuk melihat perubahan kondisi cuaca secara berurutan.
4. **Jadwal Prakiraan Per 3 Jam & Grafik Tren**

   - Menampilkan jadwal prakiraan cuaca per 3 jam untuk 3 hari ke depan.
   - Grafik interaktif menggunakan Plotly untuk memantau tren suhu udara (°C), kelembapan (%), curah hujan (mm), kecepatan angin (km/jam), dan tutupan awan (%).
   - Tersedia tabel data lengkap yang dapat diunduh langsung dalam format **CSV**.
5. **Sistem Caching Hemat Request**

   - Menerapkan `@st.cache_data(ttl=3600)` (penyimpanan sementara 1 jam per wilayah) agar tidak membebani server BMKG dan mencegah pemblokiran IP (*rate-limit*).

---

## Struktur File Proyek

```text
cuacaBMKG/
├── app.py                  # Aplikasi utama dashboard Streamlit
├── wilayah_data.py         # Modul indeks pencarian 83.762 wilayah & reverse geocoding klik peta
├── weather_animations.py   # Komponen visualisasi & animasi kondisi cuaca (HTML5 Canvas/CSS)
├── wilayah_full.csv        # Database kode wilayah administrasi Indonesia (adm1 - adm4)
├── requirements.txt        # Daftar pustaka Python yang dibutuhkan
├── run_dashboard.bat       # Pintasan untuk menjalankan dashboard di Windows
├── LICENSE                 # Lisensi Open Source (MIT / Non-Paten)
└── README.md               # Dokumentasi proyek
```

---

## Cara Mengakses & Menjalankan di Komputer Lokal

Ikuti langkah-langkah berikut untuk menjalankan dashboard ini di komputer Anda:

### 1. Prasyarat

Pastikan komputer Anda sudah terinstal **Python 3.10 atau versi yang lebih baru** serta **Git**.

### 2. Clone Repositori

Buka terminal (Command Prompt / PowerShell / Terminal) lalu jalankan:

```bash
git clone https://github.com/Narendra238/cuacaBMKG.git
cd cuacaBMKG
```

*(Atau unduh repositori ini sebagai file ZIP lalu ekstrak ke folder komputer Anda).*

### 3. Buat Virtual Environment (Opsional namun Disarankan)

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Instal Dependensi

```bash
pip install -r requirements.txt
```

### 5. Jalankan Dashboard Streamlit

```bash
streamlit run app.py
```

Atau bagi pengguna Windows, Anda cukup klik dua kali pada file **`run_dashboard.bat`**.
Setelah server berjalan, buka browser dan akses alamat:

```text
http://localhost:8501
```

---

## Sumber Data & Ketentuan Penggunaan API BMKG

Data prakiraan cuaca pada aplikasi ini bersumber secara resmi dari layanan terbuka BMKG:

- **Endpoint**: `https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={kode_wilayah_adm4}`
- **Portal Data Terbuka**: [https://data.bmkg.go.id](https://data.bmkg.go.id)

Sesuai dengan ketentuan layanan publik BMKG:

- Penggunaan endpoint `/publik/` ini ditujukan untuk keperluan **edukasi, riset, pribadi, dan non-komersial**.
- Wajib mencantumkan atribusi sumber data **BMKG (Badan Meteorologi, Klimatologi, dan Geofisika)**.

---

## Lisensi & Kepemilikan

- **Pemilik & Pengembang**: **Muhammad Narendra Hawari**
- **Status Lisensi**: **Open Source — MIT License (Non-Paten)**

Repositori ini dibuat tanpa paten tertutup. Siapa pun dengan senang hati diperbolehkan secara bebas untuk mengakses, menggunakan, mempelajari, memodifikasi, dan menyebarluaskan proyek ini untuk tujuan belajar maupun pengembangan bersama. Lihat file [LICENSE](LICENSE) untuk detail selengkapnya.
