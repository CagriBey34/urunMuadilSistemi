import pandas as pd
import streamlit as st

import cekirdek as c
import ortak

vt, df = ortak.veri()

st.title("İki ürünü karşılaştır", icon=":material/compare_arrows:")
st.caption("İki ürün seçin; özellikleri ve markalarının durumu yan yana gösterilir.")

ids = df["id"].tolist()
adlar = df.set_index("id")["ad"].to_dict()
a, b = st.columns(2)
i1 = a.selectbox("Birinci ürün", ids, index=0, format_func=adlar.get)
i2 = b.selectbox("İkinci ürün", ids, index=min(1, len(ids) - 1), format_func=adlar.get)


def bilgi(i):
    u = df[df["id"] == i].iloc[0]
    sirket = ", ".join(f"{k['sirket']} ({k['iliski_turu'].lower()})" for k in c.iliskiler(vt, u["marka"]))
    d = {ortak.TABLO[s]: u[s] or "Veri yok" for s in ["marka", "tur", "renk", "cinsiyet", "kullanim", "durum"]}
    return {**d, "Şirket": sirket or "Veri yok"}


for kol, i in ((a, i1), (b, i2)):
    with kol.container(border=True):
        st.markdown(f"**{adlar[i]}**")
        durum = df.loc[df["id"] == i, "durum"].iloc[0]
        ortak.rozet(durum)
        st.caption(ortak.aciklama(durum))

st.table(pd.DataFrame({"Birinci ürün": bilgi(i1), "İkinci ürün": bilgi(i2)}))
