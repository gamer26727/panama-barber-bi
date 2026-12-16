# Panama Barber Dashboard Implementation Plan

**Tujuan** — Mengganti gambar dashboard dengan aplikasi Streamlit siap deploy.
**Arsitektur** — Snapshot SQLite, audit SQL, lalu visualisasi Streamlit dari snapshot.
**Teknologi** — Python, SQLite, Streamlit, Altair, PyMySQL.
**Desain** — [Desain dashboard](../specs/2026-12-16-dashboard.md).

1. Buat `scripts/schema.sql`, `scripts/build_simulation.py` dan `scripts/verify.py`. Audit 105 detail, 60 ID transaksi, 58 selesai, 58 pembayaran, 11 pengeluaran, 4 koreksi, nominal, volume, distribusi, dan KPI. Jalankan `python3 scripts/build_simulation.py` lalu `python3 scripts/verify.py` sebelum membuat dashboard.
2. Buat `scripts/export_mysql.py` untuk membaca empat fakta dan tujuh dimensi dari satu snapshot MySQL dan menulis berkas SQLite baru secara atomik. Jalankan `python3 scripts/export_mysql.py --help` dan uji jalur kegagalan koneksi tanpa mengganti snapshot.
3. Buat `app.py` dan `requirements.txt`. Gunakan join dimensi, jumlah ID unik, dan perhitungan KPI berdasarkan pilihan tanggal serta kategori. Uji melalui Streamlit AppTest untuk default, kategori Anak, periode tunggal dan periode tanpa data. Periksa bahwa grafik layanan memakai subtotal, sesi kosong aman, dan margin mengikuti cakupan pengeluaran.
4. Tulis `README.md` dengan langkah reproduksi, checklist, GitHub dan Community Cloud. Jalankan ulang audit dan smoke test HTTP sebelum serah terima.
