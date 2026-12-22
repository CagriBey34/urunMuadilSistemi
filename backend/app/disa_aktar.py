"""Sitede yapılan onayları, yeni kayıtları ve etiketleri veri/ klasöründeki CSV dosyalarına yazar.
Böylece değişiklikler GitHub'a gönderilebilir ve projeyi indiren herkes aynı durumu görür.
Çalıştırma (Docker içinde): python -m app.disa_aktar"""
from __future__ import annotations

import pandas as pd

from .kurulum import VERI
from .veritabani import baglanti, sorgu


def _yaz(satirlar: list[dict], sutunlar: list[str], dosya: str) -> int:
    df = pd.DataFrame(satirlar, columns=sutunlar)
    for s in df.columns:
        df[s] = df[s].map(lambda x: "" if x is None else (x.isoformat() if hasattr(x, "isoformat") else x))
    df.to_csv(VERI / dosya, sep="|", index=False)
    return len(df)


def disa_aktar() -> dict:
    with baglanti() as vt:
        sonuc = {}
        sonuc["sirket_iliskileri.csv"] = _yaz(sorgu(vt,
            "SELECT m.ad marka, s.ad sirket, i.iliski_turu, i.aciklama, i.kaynak, i.kontrol_tarihi, i.onay, "
            "i.onaylayan, i.onay_zamani, i.ekleyen, i.geri_notu FROM sirket_iliskileri i "
            "JOIN markalar m ON m.id=i.marka_id JOIN sirketler s ON s.id=i.sirket_id ORDER BY i.id"),
            ["marka", "sirket", "iliski_turu", "aciklama", "kaynak", "kontrol_tarihi", "onay", "onaylayan",
             "onay_zamani", "ekleyen", "geri_notu"], "sirket_iliskileri.csv")
        sonuc["boykot_kayitlari.csv"] = _yaz(sorgu(vt,
            "SELECT m.ad marka, b.kampanya, d.durum, d.gerekce, d.marka_yaniti, b.baglanti kaynak, d.kontrol_tarihi, "
            "d.onay, d.onaylayan, d.onay_zamani, d.ekleyen, d.geri_notu FROM degerlendirmeler d "
            "JOIN markalar m ON m.id=d.marka_id JOIN boykot_kaynaklari b ON b.id=d.kaynak_id ORDER BY d.id"),
            ["marka", "kampanya", "durum", "gerekce", "marka_yaniti", "kaynak", "kontrol_tarihi", "onay",
             "onaylayan", "onay_zamani", "ekleyen", "geri_notu"], "boykot_kayitlari.csv")
        sonuc["eklenen_urunler.csv"] = _yaz(sorgu(vt,
            "SELECT u.id, u.ad, m.ad marka, k.ad kategori, u.tur, u.renk, u.cinsiyet, u.kullanim, u.onay, "
            "u.ekleyen, u.onaylayan, u.onay_zamani FROM urunler u JOIN markalar m ON m.id=u.marka_id "
            "JOIN kategoriler k ON k.id=u.kategori_id WHERE u.aktarim_id IS NULL OR u.aktarim_id <> "
            "(SELECT MIN(id) FROM veri_aktarimlari) ORDER BY u.id"),
            ["id", "ad", "marka", "kategori", "tur", "renk", "cinsiyet", "kullanim", "onay", "ekleyen",
             "onaylayan", "onay_zamani"], "eklenen_urunler.csv")
        sonuc["etiketler.csv"] = _yaz(sorgu(vt, "SELECT urun_id, oneri_id, uygun FROM etiketler ORDER BY urun_id, oneri_id"),
                                      ["urun_id", "oneri_id", "uygun"], "etiketler.csv")
    return sonuc


if __name__ == "__main__":
    for dosya, n in disa_aktar().items():
        print(f"{dosya}: {n} satır")
