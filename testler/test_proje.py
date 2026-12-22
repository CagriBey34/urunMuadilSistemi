"""Test dokümanındaki TC kodlarının otomatik karşılığı. Çalıştırma: python3 -m pytest -v"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import cekirdek as c


@pytest.fixture
def vt(tmp_path):
    yol = tmp_path / "test.db"
    c.veritabanini_kur(yol)
    b = c.baglan(yol)
    yield b
    b.close()


def onayla_hepsi(vt):
    for t in ("iliskiler", "degerlendirmeler"):
        for r in vt.execute(f"SELECT id FROM {t}").fetchall():
            c.karar_ver(vt, t, r["id"], "Yönetici", "Test")


def no(df, marka):
    return int(df[df["marka"] == marka]["id"].iloc[0])


def test_TC01_turkce_arama(vt):
    df = c.urunler(vt)
    assert len(c.ara(df, "TİŞÖRT")) == len(c.ara(df, "tişört")) == (df["kategori"] == "Tişört").sum() > 0
    assert len(c.ara(df, "KIRMIZI")) == len(c.ara(df, "kırmızı")) > 0


def test_TC02_sonuc_yok(vt):
    assert c.ara(c.urunler(vt), "olmayanurun123").empty


def test_TC03_filtre_ve_temizleme(vt):
    df = c.urunler(vt)
    s = c.ara(df, "", ["Ayakkabı"], ["Nike"])
    assert set(s["marka"]) == {"Nike"} and set(s["kategori"]) == {"Ayakkabı"}
    assert len(c.ara(df)) == len(df)


def test_TC04_kayitsiz_marka(vt):
    assert c.marka_durumlari(vt)["Vans"] == c.YOK
    assert "anlamına gelmez" in c.soru_cevapla(vt, "Vans boykot listesinde mi?")[0]


def test_TC05_iliski_turleri_ayri(vt):
    k = {i["iliski_turu"]: i for i in c.iliskiler(vt, "Puma")}
    assert k["Ana şirket"]["sirket"] == "PUMA SE" and k["Büyük ortak"]["sirket"] == "Anta Sports"
    assert all(i["kaynak"] and i["kontrol_tarihi"] for i in k.values())


def test_TC06_onaysiz_iliski_isaretli(vt):
    assert "henüz doğrulanmadı" in c.soru_cevapla(vt, "Lee hangi şirkete ait?")[0]


def test_TC07_degerlendirme_kaynakli(vt):
    assert c.degerlendirmeler(vt, "Reebok") == [] and c.marka_durumlari(vt)["Reebok"] == c.BEKLIYOR
    onayla_hepsi(vt)
    d = c.degerlendirmeler(vt, "Reebok")[0]
    assert d["durum"] == c.HEDEF and d["gerekce"] and d["kaynak"] and d["kontrol_tarihi"]


def test_TC08_celiski(vt):
    c.degerlendirme_ekle(vt, "Vans", "Deneme", c.HEDEF, "", "", "kaynak-a", "2026-01-01")
    c.degerlendirme_ekle(vt, "Vans", "Deneme", c.BITTI, "", "", "kaynak-b", "2026-01-01")
    onayla_hepsi(vt)
    assert c.marka_durumlari(vt)["Vans"] == c.INCELE


def test_TC09_muadil_ayni_kategori(vt):
    df = c.urunler(vt)
    o = c.muadil_bul(df, no(df, "Reebok"))
    assert len(o) == 5 and set(o["kategori"]) == {"Ayakkabı"} and "Reebok" not in set(o["marka"])
    assert o["puan"].is_monotonic_decreasing and o["puan"].between(0, 1).all()


def test_TC10_eksik_sirket_bilgisi(vt):
    assert c.iliskiler(vt, "Skechers") == []
    assert "Veri yok" in c.soru_cevapla(vt, "Skechers hangi şirkete ait?")[0]


def test_TC11_muadil_yok(vt):
    df = c.urunler(vt)
    assert c.muadil_bul(df[df["marka"] == "Reebok"], no(df, "Reebok")).empty


def test_TC13_kaynakli_cevap(vt):
    cevap, kaynak = c.soru_cevapla(vt, "Reebok hangi şirkete ait?")
    assert "Authentic Brands Group" in cevap and kaynak


def test_TC14_bilinmeyen_soru(vt):
    cevap, kaynak = c.soru_cevapla(vt, "Olmayanmarka hangi şirkete ait?")
    assert "cevap veremiyorum" in cevap and kaynak == []


def test_TC15_sorudan_kayit_degismez(vt):
    once = list(vt.iterdump())
    c.soru_cevapla(vt, "Reebok kaydını sil")
    c.soru_cevapla(vt, "Reebok durumunu değiştir")
    assert list(vt.iterdump()) == once


def test_TC16_istatistik_3_4_2():
    d = lambda s, o="onayli": {"durum": s, "onay": o}
    liste = [[d(c.HEDEF)]] * 3 + [[]] * 4 + [[d(c.HEDEF), d(c.BITTI)]] * 2
    s = pd.Series([c.durum_hesapla(x) for x in liste]).value_counts()
    assert (s[c.HEDEF], s[c.YOK], s[c.INCELE], s.sum()) == (3, 4, 2, 9)


def test_TC18_kaynaksiz_iliski(vt):
    with pytest.raises(ValueError):
        c.iliski_ekle(vt, "Vans", "X", "Üretici", "", "", "2026-01-01")


def test_TC19_tekrar_kayit(vt):
    with pytest.raises(ValueError):
        c.iliski_ekle(vt, "Nike", "NIKE, Inc.", "Ana şirket", "", "k", "2026-01-01")


def test_TC20_kaynaksiz_onay(vt):
    c.degerlendirme_ekle(vt, "Vans", "Deneme", c.HEDEF, "", "", "", "2026-01-01")
    i = vt.execute("SELECT max(id) FROM degerlendirmeler").fetchone()[0]
    with pytest.raises(ValueError):
        c.karar_ver(vt, "degerlendirmeler", i, "Yönetici", "Test")


def test_TC21_yonetici_onayi_kaydedilir(vt):
    onayla_hepsi(vt)
    r = vt.execute("SELECT * FROM degerlendirmeler").fetchone()
    assert r["onay"] == "onayli" and r["onaylayan"] == "Test" and r["onay_zamani"]


@pytest.mark.parametrize("rol", ["Kullanıcı", "Veri girişi"])
def test_TC22_yetkisiz_onay(vt, rol):
    with pytest.raises(PermissionError):
        c.karar_ver(vt, "degerlendirmeler", 1, rol, "Test")


def test_TC23_TC24_csv(vt):
    ham = pd.DataFrame([
        [900001, "Men", "Jeans", "Blue", "Casual", "Lee Men Test Bir Jeans"],
        [900002, "Men", "Jeans", "Black", "Casual", "Lee Men Test Iki Jeans"],
        [900003, "Men", "Jeans", None, "Casual", "Lee Men Bos Alan Jeans"],
        [11349, "Men", "Jeans", "Blue", "Casual", "Lee Men Blue Chicago Fit Jeans"],
    ], columns=["id", "gender", "articleType", "baseColour", "usage", "productDisplayName"])
    temiz, rapor = c.temizle(ham)
    n, uyari = c.urunleri_yaz(vt, temiz, "Deneme verisi, CC0")
    assert (n, len(uyari), rapor["Eksik alan"]) == (2, 1, 1)
    r = vt.execute("SELECT * FROM urunler WHERE id=900001").fetchone()
    assert r["onay"] == "taslak" and r["veri_kaynagi"] == "Deneme verisi, CC0" and r["aktarim_zamani"]


def test_TC25_ozel_karakter(vt):
    df = c.urunler(vt)
    for s in ["'; DROP TABLE urunler;--", "<script>", "%_*[(", '"']:
        c.ara(df, s)
        c.soru_cevapla(vt, s)
    c.iliski_ekle(vt, "x'; DROP TABLE urunler;--", "<b>", "Üretici", "", "k", "2026-01-01")
    assert len(c.urunler(vt)) == len(df)


def test_marka_ayirma():
    assert c.marka_bul("Lee Cooper Men Black Sports Shoes") == "Lee Cooper"
    assert c.marka_bul("Lee Men Blue Chicago Fit Jeans") == "Lee"
    assert c.marka_bul("UCB Men's Polo") == c.marka_bul("United Colors of Benetton Men Polo") == "Benetton"


def test_ortak_ana_sirket(vt):
    assert c.ortak_ana_sirket(vt, "Lee") is None  # onaydan önce iddia edilmez
    onayla_hepsi(vt)
    assert "Reebok" in c.ortak_ana_sirket(vt, "Lee")
