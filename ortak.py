"""Sayfaların ortak kullandığı küçük ekran yardımcıları."""
import streamlit as st

import cekirdek as c

# Her durum için: rozet rengi, simge ve herkesin anlayacağı kısa açıklama.
DURUM = {
    c.HEDEF: ("red", ":material/block:", "Bu marka, kayıtlı bir boykot kampanyasının hedefinde."),
    c.BITTI: ("blue", ":material/history:", "Bu marka bir kampanyanın hedefindeydi; kampanya sona erdi."),
    c.INCELE: ("orange", ":material/warning:", "Onaylı kayıtlar birbiriyle çelişiyor; kesin bir şey söylenemiyor."),
    c.BEKLIYOR: ("yellow", ":material/schedule:", "Bu marka için bir kayıt var ama henüz doğrulanmadı."),
    c.YOK: ("gray", ":material/help:",
            "Kayıtlarımızda bu marka için kampanya yok. Bu, kesin olarak boykot dışı demek değildir."),
}

TABLO = {"ad": "Ürün", "marka": "Marka", "kategori": "Kategori", "tur": "Tür", "renk": "Renk",
         "cinsiyet": "Cinsiyet", "kullanim": "Kullanım", "durum": "Durum", "puan": "Benzerlik"}


def veri():
    """Veritabanı bağlantısı ve onaylı ürün tablosu."""
    if not c.VT_YOLU.exists():
        c.veritabanini_kur()
    vt = c.baglan()
    return vt, c.urunler(vt)


def rozet(durum: str) -> None:
    renk, simge, _ = DURUM[durum]
    st.badge(durum, icon=simge, color=renk)


def rozet_md(durum: str) -> str:
    renk, _, _ = DURUM[durum]
    return f":{renk}-badge[{durum}]"


def aciklama(durum: str) -> str:
    return DURUM[durum][2]
