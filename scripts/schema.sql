CREATE TABLE dim_waktu (
  date_key       INTEGER PRIMARY KEY,            -- format YYYYMMDD
  tanggal        DATE NOT NULL,
  nama_hari      VARCHAR(10) NOT NULL,
  minggu_ke      INTEGER NOT NULL,           -- minggu ke- dalam bulan
  bulan          INTEGER NOT NULL,
  nama_bulan     VARCHAR(15) NOT NULL,
  tahun          INTEGER NOT NULL,
  is_akhir_pekan INTEGER NOT NULL
);

CREATE TABLE dim_layanan (
  layanan_key        INTEGER PRIMARY KEY,
  id_layanan         INTEGER NOT NULL,
  nama_layanan       VARCHAR(100) NOT NULL,
  kategori_pelanggan TEXT NOT NULL,
  harga_berlaku      DECIMAL(12,2) NOT NULL,
  berlaku_mulai      DATE NOT NULL,
  berlaku_sampai     DATE NULL,
  is_current         INTEGER NOT NULL DEFAULT 1   -- SCD tipe 2
);

CREATE TABLE dim_pegawai (
  pegawai_key  INTEGER PRIMARY KEY,
  id_pegawai   INTEGER NOT NULL,
  nama_pegawai VARCHAR(100) NOT NULL,
  jabatan      VARCHAR(20) NOT NULL,
  tugas_kasir  INTEGER NOT NULL
);

CREATE TABLE dim_pelanggan (
  pelanggan_key    INTEGER PRIMARY KEY,             -- 0 = Pelanggan Umum
  id_pelanggan     INTEGER NULL,
  nama_pelanggan   VARCHAR(100) NOT NULL,
  status_identitas TEXT NOT NULL
);

CREATE TABLE dim_metode_pembayaran (
  metode_key  INTEGER PRIMARY KEY,
  nama_metode VARCHAR(10) NOT NULL
);

CREATE TABLE dim_jenis_pengeluaran (
  jenis_pengeluaran_key  INTEGER PRIMARY KEY,
  nama_jenis_pengeluaran VARCHAR(100) NOT NULL
);

CREATE TABLE dim_jenis_koreksi (
  jenis_koreksi_key  INTEGER PRIMARY KEY,
  kolom_diubah       VARCHAR(100) NOT NULL,
  kelompok_kesalahan VARCHAR(30) NOT NULL
);

CREATE TABLE fact_penjualan_layanan (
  penjualan_id     INTEGER PRIMARY KEY,
  date_key         INTEGER NOT NULL,
  layanan_key      INTEGER NOT NULL,
  pegawai_key      INTEGER NOT NULL,
  pelanggan_key    INTEGER NOT NULL,
  id_transaksi     INTEGER NOT NULL,      -- degenerate dimension
  jam_transaksi    INTEGER NOT NULL,
  status_transaksi VARCHAR(12) NOT NULL,
  jumlah           INTEGER NOT NULL,
  harga_satuan     DECIMAL(12,2) NOT NULL,
  subtotal         DECIMAL(12,2) NOT NULL,
  FOREIGN KEY (date_key)      REFERENCES dim_waktu(date_key),
  FOREIGN KEY (layanan_key)   REFERENCES dim_layanan(layanan_key),
  FOREIGN KEY (pegawai_key)   REFERENCES dim_pegawai(pegawai_key),
  FOREIGN KEY (pelanggan_key) REFERENCES dim_pelanggan(pelanggan_key)
);

CREATE TABLE fact_pembayaran (
  pembayaran_id          INTEGER PRIMARY KEY,
  date_key               INTEGER NOT NULL,
  metode_key             INTEGER NOT NULL,
  pegawai_key            INTEGER NOT NULL,
  pelanggan_key          INTEGER NOT NULL,
  id_transaksi           INTEGER NOT NULL,
  status_transaksi       VARCHAR(12) NOT NULL,
  nominal_pembayaran     DECIMAL(12,2) NOT NULL,
  total_transaksi        DECIMAL(12,2) NOT NULL,
  is_rekonsiliasi_sesuai INTEGER NOT NULL,
  FOREIGN KEY (date_key)      REFERENCES dim_waktu(date_key),
  FOREIGN KEY (metode_key)    REFERENCES dim_metode_pembayaran(metode_key),
  FOREIGN KEY (pegawai_key)   REFERENCES dim_pegawai(pegawai_key),
  FOREIGN KEY (pelanggan_key) REFERENCES dim_pelanggan(pelanggan_key)
);

CREATE TABLE fact_pengeluaran (
  pengeluaran_id        INTEGER PRIMARY KEY,
  date_key              INTEGER NOT NULL,
  jenis_pengeluaran_key INTEGER NOT NULL,
  pegawai_key           INTEGER NOT NULL,
  nominal_pengeluaran   DECIMAL(12,2) NOT NULL,
  FOREIGN KEY (date_key)              REFERENCES dim_waktu(date_key),
  FOREIGN KEY (jenis_pengeluaran_key) REFERENCES dim_jenis_pengeluaran(jenis_pengeluaran_key),
  FOREIGN KEY (pegawai_key)           REFERENCES dim_pegawai(pegawai_key)
);

CREATE TABLE fact_koreksi (
  koreksi_id        INTEGER PRIMARY KEY,
  date_key          INTEGER NOT NULL,
  pegawai_key       INTEGER NOT NULL,
  jenis_koreksi_key INTEGER NOT NULL,
  id_transaksi      INTEGER NOT NULL,
  jumlah_koreksi    INTEGER NOT NULL DEFAULT 1,
  FOREIGN KEY (date_key)          REFERENCES dim_waktu(date_key),
  FOREIGN KEY (pegawai_key)       REFERENCES dim_pegawai(pegawai_key),
  FOREIGN KEY (jenis_koreksi_key) REFERENCES dim_jenis_koreksi(jenis_koreksi_key)
);
