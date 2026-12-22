"""Veritabanını veri/ klasöründeki CSV dosyalarından kurar. Tablolar doluysa hiçbir şey yapmaz.
Elle çalıştırma: python -m app.kurulum  (--sifirla ile önce bütün tabloları siler)"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

from . import servis
from .guvenlik import parola_ozeti
from .temizleme import KATEGORILER, temizle
from .veritabani import baglanti, calistir, tablolari_olustur, tablolari_sil, tek

VERI = Path(os.getenv("VERI_KLASORU", Path(__file__).resolve().parents[2] / "veri"))
ILK_KAYNAK = "Fashion Product Images (Kaggle, P. Aggarwal) - Hugging Face nreimers/fashion-dataset kopyası"

# Deneme hesapları (test belgesindeki "yönetici ve normal kullanıcı için ayrı deneme hesapları")
DEMO_HESAPLAR = [
    ("yonetici", "Yönetici (demo)", "yonetici", "yonetici123"),
    ("veri", "Veri girişi (demo)", "veri", "veri123"),
    ("kullanici", "Kullanıcı (demo)", "kullanici", "kullanici123"),
]


def _oku(dosya: str) -> pd.DataFrame | None:
    yol = VERI / dosya
    if not yol.exists():
        return None
    return pd.read_csv(yol, sep="|", dtype=str, keep_default_na=False)


def _bos(x):
    return None if x is None or str(x).strip() == "" else x


def kur(vt, onaylari_uygula: bool = True) -> dict:
    """Bütün tabloları oluşturup CSV'lerden doldurur. onaylari_uygula=False ise kayıtlar taslak kalır."""
    tablolari_olustur(vt)
    if tek(vt, "SELECT COUNT(*) n FROM kategoriler")["n"]:
        return {"durum": "zaten kurulu"}

    for kat in KATEGORILER:
        servis.kimlik(vt, "kategoriler", kat)
    for kullanici_adi, ad, rol, parola in DEMO_HESAPLAR:
        calistir(vt, "INSERT INTO kullanicilar(kullanici_adi,ad,rol,parola_ozeti) VALUES(%s,%s,%s,%s)",
                 (kullanici_adi, ad, rol, parola_ozeti(parola)))

    # 1) Ham ürünler: temizlenip onaylı olarak eklenir; veri kaynağı kaydedilir.
    ham_yol = VERI / "ham_urunler.csv"
    ayrac = "|" if "|" in ham_yol.open(encoding="utf-8").readline() else ","
    ham = pd.read_csv(ham_yol, sep=ayrac, on_bad_lines="skip")
    temiz, rapor = temizle(ham)
    aktarim = calistir(vt, "INSERT INTO veri_aktarimlari(kaynak,lisans,dosya_adi,aktaran,aktarim_zamani,eklenen,"
                           "hatali) VALUES(%s,%s,%s,%s,%s,%s,%s)",
                       (ILK_KAYNAK, None, "ham_urunler.csv", "Proje ekibi", servis.simdi(), len(temiz),
                        rapor["Ham satır"] - len(temiz)))
    for u in temiz.to_dict("records"):
        calistir(vt, "INSERT INTO urunler(id,ad,marka_id,kategori_id,tur,renk,cinsiyet,kullanim,onay,aktarim_id,"
                     "ekleyen) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'onayli',%s,'Proje ekibi')",
                 (int(u["id"]), u["ad"], servis.kimlik(vt, "markalar", u["marka"]),
                  servis.kimlik(vt, "kategoriler", u["kategori"]), u["tur"], u["renk"], u["cinsiyet"],
                  u["kullanim"], aktarim))
    vt.commit()

    # 2) Sonradan eklenen ürünler (dışa aktarılmışsa)
    ekli = _oku("eklenen_urunler.csv")
    if ekli is not None:
        for u in ekli.to_dict("records"):
            onay = u["onay"] if onaylari_uygula else "taslak"
            calistir(vt, "INSERT IGNORE INTO urunler(id,ad,marka_id,kategori_id,tur,renk,cinsiyet,kullanim,onay,"
                         "ekleyen,onaylayan,onay_zamani) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                     (int(u["id"]), u["ad"], servis.kimlik(vt, "markalar", u["marka"]),
                      servis.kimlik(vt, "kategoriler", u["kategori"]), u["tur"], _bos(u["renk"]),
                      _bos(u["cinsiyet"]), _bos(u["kullanim"]), onay, _bos(u.get("ekleyen")),
                      _bos(u.get("onaylayan")) if onaylari_uygula else None,
                      _bos(u.get("onay_zamani")) if onaylari_uygula else None))
        vt.commit()

    # 3) Şirket ilişkileri ve boykot değerlendirmeleri (onay bilgileriyle birlikte)
    for dosya, ekle, tablo in (("sirket_iliskileri.csv", servis.iliski_ekle, "sirket_iliskileri"),
                               ("boykot_kayitlari.csv", servis.degerlendirme_ekle, "degerlendirmeler")):
        df = _oku(dosya)
        for r in ([] if df is None else df.to_dict("records")):
            onay = (r.get("onay") or "taslak") if onaylari_uygula else "taslak"
            kayit_id = ekle(vt, r, _bos(r.get("ekleyen")) or "Proje ekibi", onay=onay,
                            onaylayan=_bos(r.get("onaylayan")) if onay != "taslak" else None,
                            onay_zamani=_bos(r.get("onay_zamani")) if onay != "taslak" else None)
            if onay in ("onayli", "ret", "geri_gonderildi") and _bos(r.get("onaylayan")):
                islem = {"onayli": "onay", "ret": "ret", "geri_gonderildi": "geri_gonderme"}[onay]
                calistir(vt, "INSERT INTO islem_kayitlari(tablo,kayit_id,islem,kisi,aciklama,zaman) "
                             "VALUES(%s,%s,%s,%s,%s,%s)",
                         (tablo, kayit_id, islem, r["onaylayan"], _bos(r.get("geri_notu")),
                          _bos(r.get("onay_zamani")) or servis.simdi()))
                if onay == "geri_gonderildi":
                    calistir(vt, f"UPDATE {tablo} SET geri_notu=%s WHERE id=%s", (_bos(r.get("geri_notu")), kayit_id))
        vt.commit()

    # 4) Öneri kalitesi etiketleri
    etiket = _oku("etiketler.csv")
    if etiket is not None and onaylari_uygula:
        for r in etiket.to_dict("records"):
            calistir(vt, "REPLACE INTO etiketler VALUES(%s,%s,%s)", (int(r["urun_id"]), int(r["oneri_id"]),
                                                                    int(r["uygun"])))
        vt.commit()
    return {"durum": "kuruldu", "temizleme": rapor}


if __name__ == "__main__":
    with baglanti() as vt:
        if "--sifirla" in sys.argv:
            tablolari_sil(vt)
        print(kur(vt))
