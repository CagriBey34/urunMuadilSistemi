import re

import streamlit as st

import cekirdek as c
import ortak

vt, _ = ortak.veri()

st.title("Soru sor", icon=":material/chat:")
st.caption("Bir marka hakkında soru yazın. Cevap yalnızca veritabanındaki kayıtlardan kurulur; "
           "yapay zekâ modeli kullanılmaz.")

ornekler = ["Lee hangi şirkete ait?", "Puma boykot kampanyasında mı?", "Adidas hangi şirkete ait?"]
ornek = st.pills("Örnek sorular", ornekler)
soru = st.text_input("Sorunuz", value=ornek or "", placeholder="Örnek: Lee hangi şirkete ait?")

if soru and re.search(r"muadil|benzer|yerine", soru.lower()):
    st.info("Muadil önerileri için “Muadil bul” sayfasını kullanın; bu sayfa şirket ve kampanya "
            "sorularını cevaplar.", icon=":material/swap_horiz:")
    st.page_link("app_pages/muadil_bul.py", label="Muadil bul sayfasına git", icon=":material/search:")
elif soru:
    cevap, kaynaklar = c.soru_cevapla(vt, soru)
    with st.container(border=True):
        st.markdown(cevap)
        durum = next((d for d in ortak.DURUM if cevap.rstrip(".").endswith(d)), None)
        if durum:
            st.caption(ortak.aciklama(durum))
        for k in kaynaklar:
            st.markdown(f":material/link: [Kaynak]({k})")
