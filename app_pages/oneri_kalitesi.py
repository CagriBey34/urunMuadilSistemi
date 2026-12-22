import streamlit as st

import cekirdek as c
import ortak

vt, df = ortak.veri()

st.title("Öneri kalitesi", icon=":material/fact_check:")
st.caption("Bir ürün seçin ve önerilen beş üründen gerçekten muadil sayılabilecekleri işaretleyin. "
           "Precision@5, uygun bulunan önerilerin oranıdır.")

p, n = c.precision_at_5(vt, df)
with st.grid(2, min_column_width=160):
    st.metric("Precision@5", "Henüz ölçülmedi" if p is None else f"{p:.2f}", border=True)
    st.metric("Etiketlenen ürün", n, border=True)

adlar = df.set_index("id")["ad"].to_dict()
uid = st.selectbox("Ürün", df["id"].tolist(), format_func=adlar.get, key="etiket")
oneri = c.muadil_bul(df, uid)
if len(oneri) < 5:
    st.info("Bu ürün için beş öneri yok.")
    st.stop()

with st.form("etiketle"):
    st.write("Hangileri gerçekten muadil?")
    secim = {r["id"]: st.checkbox(f"{r['ad']} ({r['renk']}, {r['cinsiyet']}, benzerlik %{round(r['puan'] * 100)})",
                                  key=f"e{uid}_{r['id']}") for _, r in oneri.iterrows()}
    if st.form_submit_button("Kaydet", icon=":material/save:", type="primary"):
        for i, uygun in secim.items():
            c.etiket_kaydet(vt, uid, i, uygun)
        st.rerun()
    st.caption("İşaretlenmeyenler “uygun değil” sayılır.")
