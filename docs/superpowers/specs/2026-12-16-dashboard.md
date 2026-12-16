# Desain dashboard Panama Barber

Gunakan SQLite dengan empat fakta dan tujuh dimensi dari skema dump MySQL. Dibandingkan CSV, satu berkas SQLite menyimpan semua tabel dan memungkinkan audit dengan SQL. Simulasi dibuat langsung di tingkat DW karena sumber MDE tidak tersedia. Ekspor MySQL terpisah menghasilkan format yang sama.

Pendapatan memakai subtotal baris Selesai. Grafik aktivitas menghitung ID unik transaksi Selesai. Pangsa metode memakai jumlah transaksi, dengan nominal ditampilkan terpisah. Pertumbuhan membandingkan bulan terakhir pada filter dengan bulan sebelumnya pada rentang tanggal sepadan. Margin memakai pendapatan dan pengeluaran pada bagian bulan terakhir yang dipilih dan hanya berlaku untuk semua kategori. Filter kategori memakai dim_layanan dan menjangkau pembayaran serta koreksi melalui ID transaksi utuh. Koreksi memakai tanggal kejadian. Status KPI memakai nilai sebelum pembulatan.

Dashboard menggunakan enam kartu dan enam grafik, kontrol tanggal dan kategori, serta label data simulasi. GitHub membawa snapshot tanpa koneksi MySQL untuk Streamlit Community Cloud.
