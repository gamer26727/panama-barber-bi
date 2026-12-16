from pathlib import Path
import sqlite3

import altair as alt
import pandas as pd
import streamlit as st

SNAPSHOT = Path(__file__).resolve().parent / "data" / "panama_barber_dw.sqlite"
BLUE = "#24629a"
LIGHT_BLUE = "#92b7d5"
DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
NUMBER_EXPR = "replace(format(datum.value, ',.0f'), regexp(',', 'g'), '.')"
RUPIAH_AXIS = alt.Axis(labelExpr=f"'Rp' + {NUMBER_EXPR}")
DATE_AXIS = alt.Axis(labelExpr=f"date(datum.value) + ' ' + {MONTHS!r}[month(datum.value)]")


def rupiah(value):
    return f"Rp{value:,.0f}".replace(",", ".")


def percent(value):
    return f"{value:.2f}%".replace(".", ",")


def period_label(timestamp):
    return f"{MONTHS[timestamp.month - 1]} {timestamp.year}"


def ratio(numerator, denominator):
    return 100 * numerator / denominator if denominator else None


@st.cache_data
def load_data(snapshot, modified_ns):
    with sqlite3.connect(snapshot.as_uri() + "?mode=ro", uri=True) as db:
        queries = [
            """SELECT w.tanggal, w.nama_hari, s.id_transaksi, s.jam_transaksi, s.jumlah,
                      s.subtotal, s.status_transaksi, l.nama_layanan, l.kategori_pelanggan
               FROM fact_penjualan_layanan s JOIN dim_waktu w USING(date_key)
               JOIN dim_layanan l USING(layanan_key)""",
            """SELECT w.tanggal, p.id_transaksi, m.nama_metode, p.nominal_pembayaran,
                      p.is_rekonsiliasi_sesuai
               FROM fact_pembayaran p JOIN dim_waktu w USING(date_key)
               JOIN dim_metode_pembayaran m USING(metode_key)
               WHERE p.status_transaksi = 'Selesai'""",
            """SELECT w.tanggal, p.nominal_pengeluaran FROM fact_pengeluaran p
               JOIN dim_waktu w USING(date_key)""",
            """SELECT w.tanggal, k.id_transaksi, j.kelompok_kesalahan, k.jumlah_koreksi
               FROM fact_koreksi k JOIN dim_waktu w USING(date_key)
               JOIN dim_jenis_koreksi j USING(jenis_koreksi_key)""",
        ]
        return tuple(pd.read_sql_query(query, db, parse_dates=["tanggal"]) for query in queries)


def within(frame, start, end):
    return frame[frame["tanggal"].between(start, end)]


def metric(column, label, value, target, passed):
    column.metric(label, "—" if value is None else percent(value), border=True)
    status = "Tercapai" if passed else "Belum tercapai"
    column.caption(f"Target {target} · {status}" if value is not None else f"Target {target} · Tidak tersedia")


def show_chart(column, title, chart):
    column.markdown(f"**{title}**")
    column.altair_chart(
        chart.configure_view(stroke=None).configure_axis(
            labelFontSize=11, titleFontSize=11, titleFontWeight="normal", gridColor="#e8ebef",
        ),
        use_container_width=True,
    )


def count_bars(frame, field, title, sort=None, height=205):
    return alt.Chart(frame).mark_bar(color=BLUE).encode(
        x=alt.X(f"{field}:N", title=title, sort=sort, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("transaksi:Q", title="Transaksi", axis=alt.Axis(tickMinStep=1)),
        tooltip=[alt.Tooltip(f"{field}:N", title=title), alt.Tooltip("transaksi:Q", title="Transaksi")],
    ).properties(height=height)


st.set_page_config(page_title="BI Panama Barber", layout="wide")
st.title("Dashboard BI Panama Barber")
st.caption("Data simulasi · panama_barber_dw")

sales, payments, expenses, corrections = load_data(SNAPSHOT, SNAPSHOT.stat().st_mtime_ns)
dates = pd.concat([frame["tanggal"] for frame in (sales, payments, expenses, corrections)]).dropna()
if dates.empty:
    st.info("Snapshot belum berisi data.")
    st.stop()
# Kerangka bulan penuh memudahkan perbandingan meskipun akhir bulan sepi.
first_date = dates.min().replace(day=1).date()
last_date = (dates.max() + pd.offsets.MonthEnd(0)).date()

date_column, category_column = st.columns(2)
dates_selected = date_column.date_input("Rentang tanggal", (first_date, last_date),
                                       min_value=first_date, max_value=last_date, format="DD/MM/YYYY")
category = category_column.selectbox("Kategori pelanggan", ["Semua", "Dewasa", "Anak"])
if len(dates_selected) != 2:
    st.info("Pilih tanggal mulai dan tanggal akhir.")
    st.stop()
start, end = map(pd.Timestamp, dates_selected)

if category != "Semua":
    sales = sales[sales["kategori_pelanggan"].eq(category)]
    ids = sales["id_transaksi"]
    payments = payments[payments["id_transaksi"].isin(ids)]
    corrections = corrections[corrections["id_transaksi"].isin(ids)]

completed = sales[sales["status_transaksi"].eq("Selesai")]
sales = within(completed, start, end)
payments = within(payments, start, end)
corrections = within(corrections, start, end)
revenue = sales["subtotal"].sum()
transaction_count = sales["id_transaksi"].nunique()

month_start = end.replace(day=1)
current_start = max(start, month_start)
previous_start = current_start - pd.DateOffset(months=1)
previous_end = end - pd.DateOffset(months=1)
if end.is_month_end:
    previous_end += pd.offsets.MonthEnd(0)
current_revenue = within(completed, current_start, end)["subtotal"].sum()
previous_revenue = within(completed, previous_start, previous_end)["subtotal"].sum()
growth = ratio(current_revenue - previous_revenue, previous_revenue)
expense = within(expenses, current_start, end)["nominal_pengeluaran"].sum()
margin = ratio(current_revenue - expense, current_revenue) if category == "Semua" else None
correction_totals = corrections.groupby("kelompok_kesalahan")["jumlah_koreksi"].sum()
payment_error = ratio(correction_totals.get("Metode Pembayaran", 0), transaction_count)
service_error = ratio(correction_totals.get("Kategori Layanan", 0), transaction_count)
reconciled = payments.groupby("id_transaksi")["is_rekonsiliasi_sesuai"].min()
reconciliation = ratio(reconciled.sum(), len(reconciled))

cards = st.columns(3)
cards[0].metric("Total pendapatan", rupiah(revenue), border=True)
cards[0].caption(f"{transaction_count} transaksi Selesai")
metric(cards[1], "Pertumbuhan pendapatan", growth, "≥ 5%", growth is not None and growth >= 5)
metric(cards[2], "Margin operasional", margin, "≥ 50%", margin is not None and margin >= 50)
period = period_label(end)
st.caption(f"Pertumbuhan membandingkan {period} dengan {period_label(previous_end)}. "
           f"Margin memakai pengeluaran {period} untuk semua kategori.")
cards = st.columns(3)
metric(cards[0], "Kesalahan metode pembayaran", payment_error, "≤ 1%",
       payment_error is not None and payment_error <= 1)
metric(cards[1], "Kesalahan kategori layanan", service_error, "≤ 1%",
       service_error is not None and service_error <= 1)
metric(cards[2], "Rekonsiliasi pembayaran", reconciliation, "100%", reconciliation == 100)

trend_column, service_column = st.columns(2)
daily = sales.groupby("tanggal")["subtotal"].sum().reindex(pd.date_range(start, end), fill_value=0)
daily = daily.rename_axis("tanggal").reset_index(name="pendapatan")
daily["nominal"] = daily["pendapatan"].map(rupiah)
daily["hari"] = daily["tanggal"].dt.strftime("%d/%m/%Y")
show_chart(trend_column, "Tren pendapatan harian", alt.Chart(daily).mark_line(
    color=BLUE, point=len(daily) <= 62
).encode(
    x=alt.X("tanggal:T", title="Tanggal", axis=DATE_AXIS),
    y=alt.Y("pendapatan:Q", title="Pendapatan", axis=RUPIAH_AXIS),
    tooltip=[alt.Tooltip("hari:N", title="Tanggal"), alt.Tooltip("nominal:N", title="Pendapatan")],
).properties(height=220))

services = sales.groupby(["nama_layanan", "kategori_pelanggan"], as_index=False).agg(
    pendapatan=("subtotal", "sum"), jumlah=("jumlah", "sum"),
)
services["layanan"] = services["nama_layanan"] + " " + services["kategori_pelanggan"]
services["nominal"] = services["pendapatan"].map(rupiah)
show_chart(service_column, "Pendapatan per layanan dan kategori", alt.Chart(services).mark_bar().encode(
    x=alt.X("pendapatan:Q", title="Pendapatan", axis=RUPIAH_AXIS),
    y=alt.Y("layanan:N", title=None, sort="-x", axis=alt.Axis(labelLimit=190)),
    color=alt.Color("kategori_pelanggan:N", title="Kategori", scale=alt.Scale(
        domain=["Dewasa", "Anak"], range=[BLUE, LIGHT_BLUE],
    ), legend=alt.Legend(orient="bottom")),
    tooltip=[alt.Tooltip("layanan:N", title="Layanan"), alt.Tooltip("nominal:N", title="Pendapatan"),
             alt.Tooltip("jumlah:Q", title="Jumlah layanan")],
).properties(height=220))
if revenue:
    category_shares = services.groupby("kategori_pelanggan")["pendapatan"].sum()
    service_column.caption(" · ".join(
        f"{name} {percent(ratio(amount, revenue))}" for name, amount in category_shares.items()
    ))

method_column, correction_column = st.columns(2)
methods = payments.groupby("nama_metode").agg(
    transaksi=("id_transaksi", "nunique"), nominal=("nominal_pembayaran", "sum"),
).reindex(["QRIS", "Cash"], fill_value=0).reset_index()
method_total = payments["id_transaksi"].nunique()
methods["Persentase transaksi"] = methods["transaksi"].map(
    lambda count: "—" if not method_total else percent(ratio(count, method_total))
)
methods["Nominal"] = methods["nominal"].map(rupiah)
show_chart(method_column, "Komposisi pembayaran Cash dan QRIS",
           count_bars(methods, "nama_metode", "Metode", ["QRIS", "Cash"]))
method_column.dataframe(methods.rename(columns={"nama_metode": "Metode", "transaksi": "Transaksi"})[
    ["Metode", "Transaksi", "Nominal", "Persentase transaksi"]
], hide_index=True, width="stretch")
method_column.caption("Nominal pembayaran mengikuti transaksi utuh pada kategori yang dipilih.")

kinds = correction_totals.reindex(correction_totals.index.union(
    ["Metode Pembayaran", "Kategori Layanan", "Nominal"]
), fill_value=0).reset_index()
show_chart(correction_column, "Koreksi per jenis kesalahan", alt.Chart(kinds).mark_bar(color=BLUE).encode(
    x=alt.X("jumlah_koreksi:Q", title="Jumlah koreksi", axis=alt.Axis(tickMinStep=1)),
    y=alt.Y("kelompok_kesalahan:N", title=None, sort="-x"),
    tooltip=[alt.Tooltip("kelompok_kesalahan:N", title="Jenis koreksi"),
             alt.Tooltip("jumlah_koreksi:Q", title="Jumlah koreksi")],
).properties(height=205))

day_column, hour_column = st.columns(2)
days = sales.groupby("nama_hari")["id_transaksi"].nunique().reindex(DAYS, fill_value=0)
days = days.reset_index(name="transaksi")
hours = sales.groupby("jam_transaksi")["id_transaksi"].nunique()
if not hours.empty:
    hours = hours.reindex(range(int(hours.index.min()), int(hours.index.max()) + 1), fill_value=0)
hours = hours.reset_index(name="transaksi")
hours["jam"] = hours["jam_transaksi"].map(lambda hour: f"{hour:02d}.00")
show_chart(day_column, "Transaksi per hari", count_bars(days, "nama_hari", "Hari", DAYS))
show_chart(hour_column, "Transaksi per jam", count_bars(hours, "jam", "Jam", hours["jam"].tolist()))
