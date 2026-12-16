"""Ekspor tabel fakta dan dimensi MySQL ke snapshot SQLite."""
import argparse
from getpass import getpass
from pathlib import Path
import sqlite3

from snapshot import write_snapshot

TABLES = (
    "dim_waktu", "dim_layanan", "dim_pegawai", "dim_pelanggan",
    "dim_metode_pembayaran", "dim_jenis_pengeluaran", "dim_jenis_koreksi",
    "fact_penjualan_layanan", "fact_pembayaran", "fact_pengeluaran", "fact_koreksi",
)


def export(source, output):
    def load(target):
        with source.cursor() as cursor:
            cursor.execute("SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            cursor.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY")
            for table in TABLES:
                columns = [row[1] for row in target.execute(f"PRAGMA table_info({table})")]
                fields = ", ".join(columns)
                values = ", ".join("?" for _ in columns)
                cursor.execute(f"SELECT {fields} FROM {table} ORDER BY {columns[0]}")
                while True:
                    rows = cursor.fetchmany(1000)
                    if not rows:
                        break
                    target.executemany(f"INSERT INTO {table} ({fields}) VALUES ({values})", (
                        tuple(value if value is None else str(value) for value in row)
                        for row in rows
                    ))
    write_snapshot(output, load)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--socket")
    parser.add_argument("--user", default="root")
    parser.add_argument("--database", default="panama_barber_dw")
    parser.add_argument("--password-prompt", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    import pymysql
    try:
        source = pymysql.connect(host=args.host, port=args.port, user=args.user,
                                 unix_socket=args.socket, database=args.database,
                                 password=getpass("Kata sandi MySQL: ") if args.password_prompt else "",
                                 connect_timeout=5, charset="utf8mb4",
                                 cursorclass=pymysql.cursors.SSCursor)
        try:
            export(source, args.output)
        finally:
            source.close()
    except (pymysql.MySQLError, sqlite3.Error, OSError) as error:
        parser.exit(1, f"Ekspor gagal: {error}\n")
    print(args.output)


if __name__ == "__main__":
    main()
