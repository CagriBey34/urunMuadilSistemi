import streamlit as st

import cekirdek as c
import ortak

vt, df = ortak.veri()

st.title("Muadil bul", icon=":material/search:")
st.caption("Ürününüzü arayın, listeden üzerine tıklayın. Altta durumunu ve benzer ürünleri göreceksiniz.")

if "gelen_sorgu" in st.session_state:  # ana sayfadaki arama kutusundan gelindiyse
    st.session_state["arama"] = st.session_state.pop("gelen_sorgu")

sorgu = st.text_input("Ürün ara", key="arama", placeholder="Örnek: siyah spor ayakkabı, Puma tişört")
kat = st.pills("Kategori", sorted(df["kategori"].unique()), selection_mode="multi")
with st.expander("Daha fazla filtre", icon=":material/filter_list:"):
    a, b = st.columns(2)
    mar = a.multiselect("Marka", sorted(df["marka"].unique()))
    dur = b.multiselect("Durum", list(ortak.DURUM))

sonuc = c.ara(df, sorgu, kat, mar, dur)
if sonuc.empty:
    st.info("Aramanıza uyan ürün bulunamadı. Daha kısa bir kelime deneyin veya filtreleri kaldırın.",
            icon=":material/search_off:")
    st.stop()

st.write(f"**{len(sonuc)} ürün bulundu.** Detay için bir satıra tıklayın.")
secim = st.dataframe(
    sonuc[["ad", "marka", "tur", "renk", "cinsiyet", "durum"]].rename(columns=ortak.TABLO),
    hide_index=True, on_select="rerun", selection_mode="single-row", height=280,
    key=f"sonuc_{hash((sorgu, tuple(kat), tuple(mar), tuple(dur)))}",  # filtre değişince seçim sıfırlansın
    alt="Aramaya uyan ürünler. Bir satır seçince ürünün durumu ve muadilleri gösterilir.")

if not secim.selection.rows or secim.selection.rows[0] >= len(sonuc):
    st.info("Listeden bir ürüne tıklayın.", icon=":material/touch_app:")
    st.stop()

u = sonuc.iloc[secim.selection.rows[0]]

# --------------------------------------------------------------- Seçilen ürün
st.space("small")
with st.container(border=True):
    st.subheader(u["ad"])
    ortak.rozet(u["durum"])
    st.write(ortak.aciklama(u["durum"]))
    st.markdown(f":gray[Marka:] **{u['marka']}** · :gray[Tür:] {u['tur']} · :gray[Renk:] {u['renk']} · "
                f":gray[Cinsiyet:] {u['cinsiyet']} · :gray[Kullanım:] {u['kullanim']}")
    ortak_not = c.ortak_ana_sirket(vt, u["marka"])
    if ortak_not:
        st.warning(ortak_not, icon=":material/account_tree:")

    sirket, kampanya = st.columns(2)
    with sirket.expander("Hangi şirkete ait?", icon=":material/business:"):
        kayit = c.iliskiler(vt, u["marka"])
        if not kayit:
            st.write("Bu marka için şirket bilgisi yok.")
        for k in kayit:
            onay = ":green-badge[Doğrulandı]" if k["onay"] == "onayli" else ":yellow-badge[Henüz doğrulanmadı]"
            st.markdown(f"**{k['iliski_turu']}: {k['sirket']}** {onay}  \n{k['aciklama']}  \n"
                        f"[Kaynağı aç]({k['kaynak']}) · {k['kontrol_tarihi']} tarihinde kontrol edildi")
    with kampanya.expander("Neden bu durum?", icon=":material/article:"):
        kayit = c.degerlendirmeler(vt, u["marka"])
        if not kayit:
            st.write("Bu marka için kampanya kaydı yok.")
        for k in kayit:
            st.markdown(f"**{k['kampanya']}** {ortak.rozet_md(k['durum'])}")
            st.write(k["gerekce"])
            if k["marka_yaniti"]:
                st.markdown(f"*Markanın açıklaması:* {k['marka_yaniti']}")
            st.markdown(f"[Kaynağı aç]({k['kaynak']}) · {k['kontrol_tarihi']} tarihinde kontrol edildi")

# ------------------------------------------------------------------- Muadiller
st.subheader("Benzer ürünler (muadiller)")
a, b = st.columns(2)
gizle = a.toggle("Kampanya hedefi markaları gösterme")
ayni = b.toggle("Aynı markadan ürünleri de göster")
oneri = c.muadil_bul(df, int(u["id"]), ayni_marka=ayni, hedefleri_gizle=gizle)
if oneri.empty:
    st.info("Bu ürün için muadil bulunamadı.")
    st.stop()

st.caption("Benzerlik; tür, cinsiyet, ürün adı, kullanım alanı ve renk karşılaştırılarak hesaplanır.")
for _, r in oneri.iterrows():
    with st.container(border=True):
        sol, sag = st.columns([3, 1], vertical_alignment="center")
        with sol:
            st.markdown(f"**{r['ad']}**  \n{r['marka']} · {r['tur']} · {r['renk']} · {r['cinsiyet']}")
            st.markdown(ortak.rozet_md(r["durum"]))
            notu = c.ortak_ana_sirket(vt, r["marka"])
            if notu:
                st.caption(f":material/account_tree: {notu}")
        with sag:
            st.metric("Benzerlik", f"%{round(r['puan'] * 100)}")
            st.progress(float(r["puan"]))
