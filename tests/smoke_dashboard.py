"""Verifikasi tampilan default dan respons filter melalui Streamlit AppTest."""
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
assert not app.exception, app.exception
assert [metric.value for metric in app.metric] == [
    "Rp2.510.000", "17,32%", "61,62%", "3,45%", "1,72%", "98,28%",
]
assert len(app.get("arrow_vega_lite_chart")) == 6
assert app.dataframe[0].value["Persentase transaksi"].tolist() == ["60,34%", "39,66%"]
assert sum("· Tercapai" in caption.value for caption in app.caption) == 2
assert sum("· Belum tercapai" in caption.value for caption in app.caption) == 3

app.selectbox[0].select("Anak").run()
assert not app.exception and app.metric[0].value == "Rp325.000"
assert app.metric[2].value == "—"

app.selectbox[0].select("Semua")
app.date_input[0].set_value((date(2026, 11, 1), date(2026, 11, 30))).run()
assert not app.exception and app.metric[0].value == "Rp1.355.000"
assert app.metric[1].value == "17,32%"

app.selectbox[0].select("Anak")
app.date_input[0].set_value((date(2026, 10, 1), date(2026, 10, 1))).run()
assert not app.exception and app.metric[0].value == "Rp0"
print("AppTest lulus: default, Anak, November, dan tanggal tanpa transaksi Anak.")
