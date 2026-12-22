"""Ürün Muadil Sistemi - giriş noktası. Çalıştırma: python3 -m streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="Ürün Muadil Sistemi", page_icon=":material/swap_horiz:", layout="wide")

with st.sidebar:
    st.subheader("Ekip girişi")
    rol = st.segmented_control("Rol (demo)", ["Kullanıcı", "Veri girişi", "Yönetici"],
                               default="Kullanıcı", key="rol", required=True)
    st.caption("Ziyaretçiyseniz burayı değiştirmeniz gerekmez. Demo sürümünde şifreli giriş "
               "yoktur; ekip üyeleri rolünü buradan seçer.")

sayfalar = {
    "": [
        st.Page("app_pages/ana_sayfa.py", title="Ana sayfa", icon=":material/home:", default=True,
                help="Sitenin ne işe yaradığını ve nasıl kullanılacağını anlatır."),
        st.Page("app_pages/muadil_bul.py", title="Muadil bul", icon=":material/search:",
                help="Bir ürün arayın, durumunu ve başka markalardan benzer ürünleri görün."),
        st.Page("app_pages/karsilastir.py", title="Karşılaştır", icon=":material/compare_arrows:",
                help="İki ürünü yan yana karşılaştırın."),
        st.Page("app_pages/soru_sor.py", title="Soru sor", icon=":material/chat:",
                help="Bir markanın hangi şirkete ait olduğunu veya kampanya durumunu sorun."),
    ],
    "Proje": [
        st.Page("app_pages/istatistik.py", title="İstatistik", icon=":material/bar_chart:",
                help="Veritabanındaki ürün ve markaların özeti."),
    ],
}
if rol != "Kullanıcı":
    sayfalar["Ekip"] = [st.Page("app_pages/veri_girisi.py", title="Veri girişi", icon=":material/edit_note:",
                                help="Yeni şirket ilişkisi, değerlendirme veya ürün ekleyin."),
                      st.Page("app_pages/oneri_kalitesi.py", title="Öneri kalitesi", icon=":material/fact_check:",
                              help="Önerilen muadillerin ne kadar isabetli olduğunu ölçün (Precision@5).")]
    if rol == "Yönetici":
        sayfalar["Ekip"].append(st.Page("app_pages/yonetim.py", title="Yönetim", icon=":material/verified:",
                                        help="Onay bekleyen kayıtları kontrol edip onaylayın."))

st.navigation(sayfalar, position="top").run()
