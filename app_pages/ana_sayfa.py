import streamlit as st

import cekirdek as c
import ortak

vt, df = ortak.veri()

st.title("Ürün Muadil Sistemi", icon=":material/swap_horiz:")
st.markdown("#### Aldığınız ürünün markası bir boykot kampanyasında mı? "
            "Değilse ya da emin değilseniz, başka markadan benzerini bulun.")
st.write("Bu site ayakkabı, tişört ve pantolonlar için iki şey yapar: markanın boykot kampanyalarındaki "
         "durumunu **kaynağıyla birlikte** gösterir ve başka markalardan **benzer ürünler (muadiller)** önerir.")

with st.form("hizli_arama", border=False):
    a, b = st.columns([5, 1], vertical_alignment="bottom")
    sorgu = a.text_input("Ürün ara", placeholder="Örnek: siyah spor ayakkabı, Puma tişört, kot pantolon")
    if b.form_submit_button("Ara", icon=":material/search:", type="primary", width="stretch"):
        st.session_state["gelen_sorgu"] = sorgu
        st.switch_page("app_pages/muadil_bul.py")

st.subheader("Nasıl kullanılır?")
adimlar = [
    (":material/search:", "1. Ürününüzü bulun", "Ürün adı, marka, renk veya tür yazın. Listeden ürüne tıklayın."),
    (":material/info:", "2. Durumuna bakın", "Markanın kampanya durumunu, hangi şirkete ait olduğunu ve kaynakları görün."),
    (":material/swap_horiz:", "3. Muadilini seçin", "Başka markalardan en çok benzeyen beş ürünü, benzerlik oranıyla görün."),
]
with st.grid(3, min_column_width=220):
    for simge, baslik, metin in adimlar:
        with st.card(baslik, icon=simge):
            st.write(metin)

st.subheader("Renkler ne anlama geliyor?")
for durum in ortak.DURUM:
    a, b = st.columns([1, 3], vertical_alignment="center")
    with a:
        ortak.rozet(durum)
    b.write(ortak.aciklama(durum))

onayli = vt.execute("SELECT count(*) FROM degerlendirmeler WHERE onay='onayli'").fetchone()[0]
if not onayli:
    st.warning("Henüz onaylanmış kampanya kaydı yok. Ekip kayıtları onaylayana kadar markalar "
               "“Kayıt bulunamadı” veya “Onay bekliyor” olarak görünür.", icon=":material/pending:")

st.subheader("Veritabanında neler var?")
with st.grid(3, min_column_width=160):
    st.metric("Ürün", len(df), border=True)
    st.metric("Marka", df["marka"].nunique(), border=True)
    st.metric("Kampanya hedefi marka", df.loc[df["durum"] == c.HEDEF, "marka"].nunique(), border=True)

st.info("Bir kampanya ya da şirket bilgisi, ekip kaynağını kontrol edip onayladıktan sonra burada "
        "gösterilir. Kaynağı açıp kendiniz de okuyabilirsiniz. Ürünler 2010'ların bir kataloğundandır; bugün satışta olmayabilir. "
        "Benzerlik puanı elle seçilmiş kurallarla hesaplanır, kesin sonuç değildir.",
        title="Bilmeniz gerekenler", icon=":material/lightbulb:")
