from datetime import date

import pandas as pd
import streamlit as st

import cekirdek as c
import ortak

vt, _ = ortak.veri()

st.title("Veri girişi", icon=":material/edit_note:")
st.caption("Eklediğiniz her kayıt taslak olarak saklanır ve yönetici onaylayınca sitede görünür.")

s1, s2, s3 = st.tabs(["Şirket ilişkisi", "Değerlendirme", "CSV ile ürün"])
with s1, st.form("iliski"):
    a, b = st.columns(2)
    m, s = a.text_input("Marka"), b.text_input("Şirket")
    t = st.selectbox("İlişki türü", ["Ana şirket", "Üretici", "İş ortağı", "Büyük ortak"])
    ac = st.text_input("Açıklama")
    a, b = st.columns(2)
    k, ta = a.text_input("Kaynak bağlantısı"), b.date_input("Kontrol tarihi", date.today())
    if st.form_submit_button("Taslak olarak kaydet", icon=":material/save:", type="primary"):
        try:
            c.iliski_ekle(vt, m, s, t, ac, k, ta)
            st.success("Taslak kaydedildi. Yönetici onayı bekliyor.")
        except ValueError as h:
            st.error(str(h))
with s2, st.form("deger"):
    a, b = st.columns(2)
    m, ka = a.text_input("Marka"), b.text_input("Kampanya")
    du = st.selectbox("Durum", [c.HEDEF, c.BITTI])
    g, y = st.text_area("Gerekçe (kampanyaya göre)"), st.text_area("Markanın açıklaması")
    a, b = st.columns(2)
    k, ta = a.text_input("Kaynak bağlantısı"), b.date_input("Kontrol tarihi", date.today())
    if st.form_submit_button("Taslak olarak kaydet", icon=":material/save:", type="primary"):
        try:
            c.degerlendirme_ekle(vt, m, ka, du, g, y, k, ta)
            st.success("Taslak kaydedildi. Yönetici onayı bekliyor.")
        except ValueError as h:
            st.error(str(h))
with s3:
    st.write("Beklenen sütunlar: id, gender, articleType, baseColour, usage, productDisplayName "
             "(Kaggle `styles.csv` biçimi).")
    dosya = st.file_uploader("CSV dosyası", type="csv")
    kaynak = st.text_input("Veri kaynağı ve lisansı")
    if dosya and st.button("Kontrol et ve aktar", icon=":material/upload:", type="primary"):
        try:
            ham = pd.read_csv(dosya, sep=None, engine="python", on_bad_lines="skip")
            temiz, rapor = c.temizle(ham)
            n, uyari = c.urunleri_yaz(vt, temiz, kaynak)
            st.success(f"{n} ürün taslak olarak eklendi.")
            st.table(pd.DataFrame(rapor.items(), columns=["Adım", "Satır"]))
            for x in uyari[:20]:
                st.warning(x)
        except (ValueError, KeyError) as h:
            st.error(f"Dosya aktarılamadı: {h}")
