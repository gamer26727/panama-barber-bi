"""Bangun snapshot DW simulasi Oktober–November 2026."""
import argparse
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from snapshot import write_snapshot

SERVICES = [
    ("Potong Rambut", "Dewasa", 35000),
    ("Potong Rambut", "Anak", 25000),
    ("Keramas", "Dewasa", 10000),
    ("Hair Tonic", "Dewasa", 15000),
    ("Perapian Rambut", "Dewasa", 20000),
]
DAYS = "Senin Selasa Rabu Kamis Jumat Sabtu Minggu".split()
EXTRAS = [
    "35", "45", "4", "35", "", "", "5", "", "3", "", "34", "45", "34",
    "", "3", "3", "34", "3", "", "4", "", "3", "34", "34", "", "3", "3",
    "", "4", "35", "34", "", "3", "3", "", "35", "4", "5", "3", "4",
    "", "", "345", "", "3",
]
# Posisi berbasis nol untuk bundel Selesai.
QRIS = {2, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20,
        21, 22, 24, 25, 26, 27, 28, 31, 32, 33, 34, 36, 38, 39, 40, 41, 43, 45}
OCTOBER = {14, 3, 25, 48, 24, 9, 1, 39, 44, 4, 46, 5, 41, 50, 54, 42,
           20, 15, 57, 8, 17, 36, 18, 16, 13, 10, 21}


def load(db):
    start = date(2026, 10, 1)
    calendar = [start + timedelta(days=i) for i in range(61)]
    for day in calendar:
        db.execute("INSERT INTO dim_waktu VALUES (?,?,?,?,?,?,?,?)", (
            int(day.strftime("%Y%m%d")), day.isoformat(), DAYS[day.weekday()],
            (day.day - 1) // 7 + 1, day.month,
            "Oktober" if day.month == 10 else "November", day.year, day.weekday() >= 5,
        ))
    for key, (name, category, price) in enumerate(SERVICES, 1):
        db.execute("INSERT INTO dim_layanan VALUES (?,?,?,?,?,?,?,?)",
                   (key, key, name, category, price, start.isoformat(), None, 1))
    db.execute("INSERT INTO dim_pegawai VALUES (1,1,'Pegawai Simulasi','Kasir',1)")
    db.execute("INSERT INTO dim_pelanggan VALUES (0,NULL,'Pelanggan Umum','Umum')")
    db.execute("INSERT INTO dim_metode_pembayaran VALUES (1,'Cash'), (2,'QRIS')")
    db.execute("INSERT INTO dim_jenis_pengeluaran VALUES (1,'Operasional')")
    db.executemany("INSERT INTO dim_jenis_koreksi VALUES (?,?,?)", [
        (1, "metode_pembayaran", "Metode Pembayaran"),
        (2, "kategori_pelanggan", "Kategori Layanan"),
        (3, "nominal", "Nominal"),
    ])

    rng = random.Random(2026)
    weekdays = list(Counter(dict(enumerate([8, 5, 4, 5, 6, 17, 13]))).elements())
    hours = list(Counter(dict(enumerate([3, 4, 3, 5, 6, 8, 11, 8, 6, 4], 10))).elements())
    rng.shuffle(weekdays)
    rng.shuffle(hours)
    for index, bundle in enumerate(["1" + extra for extra in EXTRAS] + ["2"] * 13 + ["1", "2"]):
        done = index < 58
        month = 10 if index in OCTOBER or index == 58 else 11
        weekday = weekdays[index] if done else 0
        day = rng.choice([day for day in calendar if day.month == month and day.weekday() == weekday])
        date_key = int(day.strftime("%Y%m%d"))
        status = "Selesai" if done else "Batal"
        total = 0
        for service in map(int, bundle):
            price = SERVICES[service - 1][2]
            # Dua penyesuaian harga Hair Tonic dalam bulan yang sama.
            if service == 4:
                price += {1: -2000, 10: 2000}.get(index, 0)
            total += price
            db.execute("""
                INSERT INTO fact_penjualan_layanan
                (date_key, layanan_key, pegawai_key, pelanggan_key, id_transaksi,
                 jam_transaksi, status_transaksi, jumlah, harga_satuan, subtotal)
                VALUES (?,?,1,0,?,?,?,1,?,?)
            """, (date_key, service, index + 1, hours[index] if done else 12, status, price, price))
        if done:
            recorded_total = total + 3000 if index == 10 else total
            db.execute("""
                INSERT INTO fact_pembayaran VALUES (NULL,?,?,1,0,?,?,?,?,?)
            """, (date_key, 2 if index in QRIS else 1, index + 1, status,
                  total, recorded_total, int(total == recorded_total)))
        if index in (1, 4, 9, 10):
            kind = {1: 1, 4: 1, 9: 2, 10: 3}[index]
            db.execute("INSERT INTO fact_koreksi VALUES (NULL,?,1,?,?,1)",
                       (date_key, kind, index + 1))
    for month, amounts in [(10, [60000, 100000, 85000, 75000, 50000]),
                           (11, [100000, 120000, 80000, 65000, 75000, 80000])]:
        db.executemany("INSERT INTO fact_pengeluaran VALUES (NULL,?,1,1,?)", [
            (20260000 + month * 100 + day * 4, amount)
            for day, amount in enumerate(amounts, 1)
        ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/panama_barber_dw.sqlite"))
    args = parser.parse_args()
    write_snapshot(args.output, load)
    print(args.output)
