import altair as alt
import streamlit as st

import cekirdek as c
import ortak

vt, df = ortak.veri()

st.title("İstatistik", icon=":material/bar_chart:")
st.caption("Veritabanındaki ürünlerin kategori, durum, tür ve markaya göre dağılımı.")

kat = st.segmented_control("Kategori", ["Tümü"] + sorted(df["kategori"].unique()), default="Tümü", required=True)
v = df if kat == "Tümü" else df[df["kategori"] == kat]
if v.empty:
    st.info("Bu seçim için veri yok.")
    st.stop()

with st.grid(3, min_column_width=160):
    st.metric("Ürün", len(v), border=True)
    st.metric("Marka", v["marka"].nunique(), border=True)
    st.metric("Şirket kaydı olan marka", sum(bool(c.iliskiler(vt, m)) for m in v["marka"].unique()), border=True)


def cubuk(sutun, baslik, ilk=None):
    s = v[sutun].value_counts().head(ilk).rename_axis("ad").reset_index(name="adet")
    temel = alt.Chart(s, title=baslik).encode(
        y=alt.Y("ad:N", sort="-x", title=None, axis=alt.Axis(labelLimit=200)),
        x=alt.X("adet:Q", title="Ürün sayısı", axis=alt.Axis(tickMinStep=1, grid=False)))
    en_cok = s.iloc[0]
    st.altair_chart(temel.mark_bar(color="#0F6B5C") + temel.mark_text(align="left", dx=4).encode(text="adet:Q"),
                    alt=f"{baslik}. En çok: {en_cok['ad']} ({en_cok['adet']} ürün).")


cubuk("durum", "Değerlendirme durumuna göre ürünler")
a, b = st.columns(2)
with a:
    cubuk("tur", "Türe göre ürünler")
with b:
    cubuk("marka", "En çok ürünü olan 10 marka", 10)
