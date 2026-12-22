import streamlit as st

import cekirdek as c
import ortak

vt, _ = ortak.veri()
rol = st.session_state.get("rol", "Kullanıcı")

st.title("Onay bekleyen kayıtlar", icon=":material/verified:")
st.caption("Onaylamadan önce kaynağı açıp bilginin doğru olduğunu kontrol edin.")
kisi = st.text_input("Onaylayan kişinin adı")

bekleyen = 0
for tab, sql in {
    "degerlendirmeler": "SELECT d.id, m.ad||': '||d.durum||' ('||d.kampanya||')' baslik, d.gerekce detay, d.kaynak "
                        "FROM degerlendirmeler d JOIN markalar m ON m.id=d.marka_id WHERE d.onay='taslak'",
    "iliskiler": "SELECT i.id, m.ad||' → '||s.ad||' ('||i.iliski_turu||')' baslik, i.aciklama detay, i.kaynak "
                 "FROM iliskiler i JOIN markalar m ON m.id=i.marka_id JOIN sirketler s ON s.id=i.sirket_id WHERE i.onay='taslak'",
    "urunler": "SELECT id, ad baslik, tur detay, NULL kaynak FROM urunler WHERE onay='taslak' LIMIT 50",
}.items():
    for r in vt.execute(sql).fetchall():
        bekleyen += 1
        with st.container(border=True):
            st.markdown(f"**{r['baslik']}**")
            st.write(r["detay"] or "")
            with st.container(horizontal=True):
                if r["kaynak"]:
                    st.link_button("Kaynağı aç", r["kaynak"], icon=":material/open_in_new:")
                for etiket, simge, onay in (("Onayla", ":material/check:", True), ("Reddet", ":material/close:", False)):
                    if st.button(etiket, icon=simge, key=f"{tab}{r['id']}{onay}", type="primary" if onay else "secondary"):
                        try:
                            c.karar_ver(vt, tab, r["id"], rol, kisi, onay)
                            st.rerun()
                        except (ValueError, PermissionError) as h:
                            st.error(str(h))
if not bekleyen:
    st.success("Bekleyen kayıt yok.", icon=":material/task_alt:")
