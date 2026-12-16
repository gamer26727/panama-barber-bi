# Dashboard BI Panama Barber

Dashboard Streamlit untuk Tabel 3.29 laporan. Snapshot yang disertakan berisi simulasi Oktober–November 2026 dengan skema dari dump `panama_barber_dw`. Nominal per layanan, agregat bulanan dan KPI diverifikasi dengan SQL. Rincian transaksi dan tren harian dibentuk ulang untuk simulasi.

## 1. Rencana dan struktur proyek

Brainstorming menetapkan SQLite untuk menyimpan empat tabel fakta dan tujuh dimensi dalam satu berkas. Rencana ditulis sebelum implementasi menggunakan [Superpowers](https://github.com/obra/superpowers).

```text
app.py                               Dashboard Streamlit
requirements.txt                     Dependensi aplikasi
data/panama_barber_dw.sqlite          Snapshot simulasi
scripts/schema.sql                    Skema SQLite berbasis dump MySQL
scripts/build_simulation.py           Generator data simulasi
scripts/export_mysql.py               Ekspor DW MySQL ke SQLite
scripts/snapshot.py                   Penulisan snapshot secara atomik
scripts/verify.py                     Audit query terhadap angka laporan
tests/smoke_dashboard.py              Pemeriksaan dashboard dan filter
docs/superpowers/specs/               Desain dan definisi metrik
docs/superpowers/plans/               Rencana implementasi
```

## 2. Siapkan lingkungan

`requirements.txt` memasang dependensi dashboard. Jalankan dari folder proyek.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Hasil yang diharapkan dari perintah terakhir adalah `No broken requirements found`.

## 3. Siapkan dan audit data

Snapshot yang disertakan bisa langsung digunakan. Untuk membuat ulang berkasnya dari `scripts/schema.sql` dan generator, jalankan perintah berikut.

```bash
python scripts/build_simulation.py
python scripts/verify.py
```

Hasil yang diharapkan adalah `Lulus 13 pemeriksaan.` Jika ada perbedaan, skrip mencetak nilai aktual dan target lalu keluar dengan kode galat.

### Ekspor dari MySQL XAMPP

Jalankan MySQL melalui XAMPP dan gunakan DW yang telah diisi dari `panama_barber_mde`. Dump yang disertakan pengguna adalah skrip ETL yang membangun ulang tabel DW, jadi cek keberadaan sumber dan cadangan sebelum menjalankan ulang ETL pada basis data bersama. Gunakan `scripts/export_mysql.py` untuk menulis hasil ekspor ke berkas terpisah.

```bash
python -m pip install PyMySQL
python scripts/export_mysql.py --host 127.0.0.1 --port 3306 --user root \
  --database panama_barber_dw --output /tmp/panama_mysql.sqlite
python scripts/verify.py /tmp/panama_mysql.sqlite
```

Tambahkan `--password-prompt` untuk akun yang memakai kata sandi. Gunakan `--socket /Applications/XAMPP/xamppfiles/var/mysql/mysql.sock` jika XAMPP memakai soket Unix. Periksa angka dan isi dimensi sebelum mengganti snapshot publik. Ekspor ikut membawa nama pelanggan dan pegawai jika tersedia. Label **Data simulasi** di `app.py` berlaku untuk snapshot yang disertakan.

## 4. Jalankan dashboard

```bash
python -m streamlit run app.py
```

Buka [dashboard lokal](http://localhost:8501). Periksa enam kartu dan enam grafik, kemudian ubah kategori ke **Anak** untuk melihat Rp325.000. Untuk November dan semua kategori, total pendapatan menjadi Rp1.355.000. Dari terminal lain, cek server dan jalankan uji otomatis.

```bash
curl -fsS http://localhost:8501/_stcore/health
.venv/bin/python tests/smoke_dashboard.py
```

Filter tanggal mengikuti tanggal masing-masing fakta. Pilihan Dewasa/Anak berasal dari `dim_layanan`. Pendapatan memakai baris layanan pada kategori terpilih. Pembayaran dan koreksi memakai transaksi yang memiliki layanan pada kategori itu. Jika satu transaksi mencakup dua kategori, nominal pembayaran utuh dapat muncul di kedua pilihan. Pengeluaran tidak memiliki kategori pelanggan, sehingga margin hanya tersedia untuk **Semua**. Pertumbuhan boleh mengambil data pembanding dari bulan sebelumnya di luar filter. Rentang parsial dibandingkan dengan tanggal sepadan, sedangkan satu bulan penuh dibandingkan dengan bulan sebelumnya secara penuh.

## 5. Push ke GitHub dan deploy

Buat repositori kosong di GitHub. Jalankan perintah berikut dari folder proyek dan ganti `AKUN` dengan pemilik repositori.

```bash
git init -b main
git add .gitignore app.py requirements.txt README.md data scripts tests docs
git status --short
git commit -m "Tambahkan dashboard BI Panama Barber"
git remote add origin https://github.com/AKUN/panama-barber-bi.git
git push -u origin main
```

Periksa `app.py`, `requirements.txt`, dan `data/panama_barber_dw.sqlite` pada branch `main` di GitHub. Gunakan snapshot simulasi yang disertakan untuk repositori tugas. Masuk ke Community Cloud, pilih **Create app**, lalu pilih GitHub sebagai sumber. Isi repositori, branch `main`, dan main file path `app.py`. Pilih Python 3.12 di **Advanced settings**, lalu deploy. Aplikasi membaca SQLite dari repositori dan tidak membutuhkan kredensial MySQL. [Panduan deploy Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app)

Jika aplikasi sudah terpasang dengan Python 3.14, push `requirements.txt` terbaru ke branch yang dipakai aplikasi. Streamlit Cloud otomatis memasang ulang dependensi. Untuk Python 3.14, file ini memilih Streamlit 1.52.2 dan Altair 6.0.0 agar impor Altair dapat berjalan pada versi Python tersebut.

Buka URL `streamlit.app` yang diberikan. Jalankan checklist dengan rentang 1 Oktober–30 November 2026 dan kategori **Semua**, lalu coba kedua filter. Gunakan URL tersebut sebagai tautan dashboard pada bagian 3.9.3 laporan.

## Checklist verifikasi

| Pemeriksaan | Hasil yang harus tampil atau lulus audit |
|---|---|
| Volume fakta | 105 detail layanan, 60 transaksi unik, 58 Selesai, 58 pembayaran, 11 pengeluaran, 4 koreksi |
| Pendapatan | Rp2.510.000 total. Oktober Rp1.155.000 dan November Rp1.355.000 |
| Pengeluaran November | Rp520.000 |
| QRIS | 35 transaksi, Rp1.512.000, 60,34% dari transaksi pembayaran |
| Cash | 23 transaksi, Rp998.000, 39,66% dari transaksi pembayaran |
| Potong Rambut Dewasa | Rp1.575.000 dari 45 layanan |
| Potong Rambut Anak | Rp325.000 dari 13 layanan |
| Keramas Dewasa | Rp220.000 dari 22 layanan |
| Hair Tonic Dewasa | Rp210.000 dari 14 layanan |
| Perapian Rambut Dewasa | Rp180.000 dari 9 layanan |
| Kategori | Dewasa 87,05% dan Anak 12,95% dari pendapatan |
| Hari dan jam puncak | Sabtu 17 transaksi dan pukul 16.00 sebanyak 11 transaksi |
| Koreksi | Metode pembayaran 2, kategori layanan 1, nominal 1 |
| Pertumbuhan pendapatan | 17,32% dari Oktober ke November. Target ≥ 5% tercapai |
| Margin operasional November | 61,62%. Target ≥ 50% tercapai |
| Kesalahan metode pembayaran | 3,45% atau 2 dari 58. Target ≤ 1% belum tercapai |
| Kesalahan kategori layanan | 1,72% atau 1 dari 58. Target ≤ 1% belum tercapai |
| Rekonsiliasi | 98,28% atau 57 dari 58. Target 100% belum tercapai |
