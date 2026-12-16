"""Bandingkan snapshot SQLite dengan hasil dalam laporan."""
import argparse
import sqlite3
from pathlib import Path


def verify(db):
    checks = [
        ("Detail penjualan", "SELECT COUNT(*) FROM fact_penjualan_layanan", [(105,)]),
        ("Transaksi", "SELECT COUNT(DISTINCT id_transaksi) FROM fact_penjualan_layanan", [(60,)]),
        ("Selesai dan pendapatan", "SELECT COUNT(DISTINCT id_transaksi), SUM(subtotal) FROM selesai",
         [(58, 2510000)]),
        ("Pendapatan bulanan", """
           SELECT bulan, SUM(subtotal) FROM selesai JOIN dim_waktu USING(date_key)
           GROUP BY bulan ORDER BY bulan
        """, [(10, 1155000), (11, 1355000)]),
        ("Pembayaran", "SELECT COUNT(*), SUM(is_rekonsiliasi_sesuai) FROM fact_pembayaran", [(58, 57)]),
        ("Komposisi metode", """
           SELECT nama_metode, COUNT(DISTINCT id_transaksi), SUM(nominal_pembayaran),
                  ROUND(COUNT(DISTINCT id_transaksi)*100.0/(SELECT COUNT(DISTINCT id_transaksi)
                        FROM fact_pembayaran WHERE status_transaksi='Selesai'),2)
           FROM fact_pembayaran JOIN dim_metode_pembayaran USING(metode_key)
           WHERE status_transaksi='Selesai' GROUP BY nama_metode ORDER BY nama_metode
        """, [("Cash", 23, 998000, 39.66), ("QRIS", 35, 1512000, 60.34)]),
        ("Pengeluaran", """
           SELECT COUNT(*), SUM(CASE WHEN bulan=11 THEN nominal_pengeluaran ELSE 0 END)
           FROM fact_pengeluaran JOIN dim_waktu USING(date_key)
        """, [(11, 520000)]),
        ("Layanan", """
           SELECT nama_layanan, kategori_pelanggan, SUM(subtotal), SUM(jumlah)
           FROM selesai JOIN dim_layanan USING(layanan_key)
           GROUP BY 1,2 ORDER BY 3 DESC
        """, [("Potong Rambut", "Dewasa", 1575000, 45), ("Potong Rambut", "Anak", 325000, 13),
              ("Keramas", "Dewasa", 220000, 22), ("Hair Tonic", "Dewasa", 210000, 14),
              ("Perapian Rambut", "Dewasa", 180000, 9)]),
        ("Kategori", """
           SELECT kategori_pelanggan, ROUND(SUM(subtotal) * 100.0 /
                  (SELECT SUM(subtotal) FROM selesai), 2)
           FROM selesai JOIN dim_layanan USING(layanan_key) GROUP BY 1 ORDER BY 1
        """, [("Anak", 12.95), ("Dewasa", 87.05)]),
        ("Hari tersibuk", """
           SELECT nama_hari, COUNT(DISTINCT id_transaksi)
           FROM selesai JOIN dim_waktu USING(date_key) GROUP BY 1 ORDER BY 2 DESC LIMIT 1
        """, [("Sabtu", 17)]),
        ("Jam tersibuk", """
           SELECT jam_transaksi, COUNT(DISTINCT id_transaksi)
           FROM selesai GROUP BY 1 ORDER BY 2 DESC LIMIT 1
        """, [(16, 11)]),
        ("Koreksi", """
           SELECT kelompok_kesalahan, SUM(jumlah_koreksi)
           FROM fact_koreksi JOIN dim_jenis_koreksi USING(jenis_koreksi_key)
           GROUP BY 1 ORDER BY 1
        """, [("Kategori Layanan", 1), ("Metode Pembayaran", 2), ("Nominal", 1)]),
        ("KPI", """
           WITH bulan AS (
               SELECT bulan, SUM(subtotal) AS omzet FROM selesai
               JOIN dim_waktu USING(date_key) GROUP BY bulan
           ), koreksi AS (
               SELECT kelompok_kesalahan AS jenis, SUM(jumlah_koreksi) AS n
               FROM fact_koreksi JOIN dim_jenis_koreksi USING(jenis_koreksi_key)
               GROUP BY jenis
           ), basis AS (
               SELECT (SELECT omzet FROM bulan WHERE bulan = 10) AS okt,
                      (SELECT omzet FROM bulan WHERE bulan = 11) AS nov,
                      (SELECT SUM(nominal_pengeluaran) FROM fact_pengeluaran
                       JOIN dim_waktu USING(date_key) WHERE bulan = 11) AS biaya,
                      (SELECT COUNT(DISTINCT id_transaksi) FROM selesai) AS transaksi
           )
           SELECT ROUND(100.0*(nov-okt)/okt,2), ROUND(100.0*(nov-biaya)/nov,2),
                  ROUND(100.0*(SELECT n FROM koreksi WHERE jenis='Metode Pembayaran')/transaksi,2),
                  ROUND(100.0*(SELECT n FROM koreksi WHERE jenis='Kategori Layanan')/transaksi,2),
                  (SELECT ROUND(100.0*AVG(is_rekonsiliasi_sesuai),2) FROM fact_pembayaran)
           FROM basis
        """, [(17.32, 61.62, 3.45, 1.72, 98.28)]),
    ]
    db.execute("CREATE TEMP VIEW selesai AS SELECT * FROM fact_penjualan_layanan WHERE status_transaksi='Selesai'")
    failures = []
    for name, query, expected in checks:
        rows = db.execute(query).fetchall()
        print(f"{name}: {rows}")
        if rows != expected:
            failures.append(f"{name}: target {expected}")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Lulus {len(checks)} pemeriksaan.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, nargs="?", default=Path("data/panama_barber_dw.sqlite"))
    args = parser.parse_args()
    with sqlite3.connect(args.snapshot.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        verify(connection)
