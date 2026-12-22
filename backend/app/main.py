"""FastAPI uygulaması: React arayüzünün kullandığı API."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from pydantic import BaseModel

from . import servis
from .guvenlik import anahtar_coz, anahtar_uret, parola_dogru
from .kurulum import kur
from .veritabani import baglan, tek


@asynccontextmanager
async def baslangic(_app):
    vt = baglan()
    try:
        kur(vt)  # ilk açılışta tabloları oluşturup CSV'lerden doldurur
    finally:
        vt.close()
    yield


app = FastAPI(title="Ürün Muadil Sistemi API", lifespan=baslangic)


def veritabani():
    vt = baglan()
    try:
        yield vt
    finally:
        vt.close()


VT = Annotated[object, Depends(veritabani)]


def kullanici(authorization: Annotated[str | None, Header()] = None) -> dict | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return anahtar_coz(authorization.removeprefix("Bearer "))


def yetki(*roller):
    def kontrol(k: Annotated[dict | None, Depends(kullanici)]) -> dict:
        if k is None:
            raise HTTPException(401, "Bu işlem için giriş yapmalısınız.")
        if k["rol"] not in roller:
            raise HTTPException(403, "Bu işlem için yetkiniz yok.")
        return k
    return kontrol


def _hata(h: Exception):
    if isinstance(h, PermissionError):
        raise HTTPException(403, str(h))
    raise HTTPException(400, str(h))


# ------------------------------------------------------------------ HERKESE AÇIK
@app.get("/api/ozet")
def ozet(vt: VT):
    return servis.ozet(vt, servis.urunler(vt))


@app.get("/api/secenekler")
def secenekler(vt: VT):
    df = servis.urunler(vt)
    return {"kategoriler": sorted(df["kategori"].unique().tolist()), "markalar": sorted(df["marka"].unique().tolist()),
            "durumlar": servis.DURUMLAR, "durum_aciklama": servis.DURUM_ACIKLAMA,
            "iliski_turleri": servis.ILISKI_TURLERI}


@app.get("/api/urunler")
def urun_ara(vt: VT, q: str = "", kategori: Annotated[list[str], Query()] = [],
             marka: Annotated[list[str], Query()] = [], durum: Annotated[list[str], Query()] = []):
    sonuc = servis.ara(servis.urunler(vt), q, kategori, marka, durum)
    return {"adet": len(sonuc), "urunler": sonuc.to_dict("records"),
            "mesaj": None if len(sonuc) else "Ürün bulunamadı. Daha kısa bir kelime deneyin veya filtreleri temizleyin."}


@app.get("/api/urunler/{urun_id}")
def urun(urun_id: int, vt: VT):
    u = servis.urun_detay(vt, servis.urunler(vt), urun_id)
    if u is None:
        raise HTTPException(404, "Ürün bulunamadı.")
    return u


@app.get("/api/urunler/{urun_id}/muadiller")
def muadiller(urun_id: int, vt: VT, ayni_marka: bool = False, hedefleri_gizle: bool = False):
    df = servis.urunler(vt)
    if df[df["id"] == urun_id].empty:
        raise HTTPException(404, "Ürün bulunamadı.")
    liste = servis.muadil_listesi(vt, df, urun_id, ayni_marka, hedefleri_gizle)
    return {"muadiller": liste, "mesaj": None if liste else "Muadil bulunamadı."}


@app.get("/api/karsilastir")
def karsilastir(a: int, b: int, vt: VT):
    sonuc = servis.karsilastir(vt, servis.urunler(vt), a, b)
    if sonuc is None:
        raise HTTPException(404, "Ürün bulunamadı.")
    return {"satirlar": sonuc}


@app.get("/api/markalar")
def markalar(vt: VT):
    return {"markalar": servis.marka_listesi(vt, servis.urunler(vt))}


@app.get("/api/istatistik")
def istatistik(vt: VT, kategori: str | None = None, durum: str | None = None):
    return servis.istatistik(vt, servis.urunler(vt), kategori or None, durum or None)


class Soru(BaseModel):
    soru: str


@app.post("/api/soru")
def soru(govde: Soru, vt: VT):
    return servis.soru_cevapla(vt, govde.soru)


# ------------------------------------------------------------------------ GİRİŞ
class Giris(BaseModel):
    kullanici_adi: str
    parola: str


@app.post("/api/giris")
def giris(govde: Giris, vt: VT):
    k = tek(vt, "SELECT * FROM kullanicilar WHERE kullanici_adi=%s", (govde.kullanici_adi.strip(),))
    if k is None or not parola_dogru(govde.parola, k["parola_ozeti"]):
        raise HTTPException(401, "Kullanıcı adı veya parola yanlış.")
    return {"anahtar": anahtar_uret(k), "ad": k["ad"], "rol": k["rol"]}


@app.get("/api/ben")
def ben(k: Annotated[dict | None, Depends(kullanici)]):
    if k is None:
        raise HTTPException(401, "Giriş yapılmadı.")
    return k


# ------------------------------------------------------------------ VERİ GİRİŞİ
VeriYetkisi = Annotated[dict, Depends(yetki("veri", "yonetici"))]
YoneticiYetkisi = Annotated[dict, Depends(yetki("yonetici"))]


@app.post("/api/veri/urun")
def urun_ekle(govde: dict, vt: VT, k: VeriYetkisi):
    try:
        return {"id": servis.urun_ekle(vt, govde, k["ad"]), "mesaj": "Taslak kaydedildi. Yönetici onayı bekliyor."}
    except ValueError as h:
        _hata(h)


@app.post("/api/veri/iliski")
def iliski_ekle(govde: dict, vt: VT, k: VeriYetkisi):
    try:
        return {"id": servis.iliski_ekle(vt, govde, k["ad"]), "mesaj": "Taslak kaydedildi. Yönetici onayı bekliyor."}
    except ValueError as h:
        _hata(h)


@app.post("/api/veri/degerlendirme")
def degerlendirme_ekle(govde: dict, vt: VT, k: VeriYetkisi):
    try:
        yeni = servis.degerlendirme_ekle(vt, govde, k["ad"])
        uyari = None if (str(govde.get("kaynak") or "").strip() and str(govde.get("kontrol_tarihi") or "").strip()) \
            else "Kaynak veya kontrol tarihi eksik: bu kayıt tamamlanmadan onaylanamaz (yayımlanamaz)."
        return {"id": yeni, "mesaj": "Taslak kaydedildi. Yönetici onayı bekliyor.", "uyari": uyari}
    except ValueError as h:
        _hata(h)


@app.post("/api/veri/csv")
async def csv_yukle(vt: VT, k: VeriYetkisi, dosya: UploadFile = File(...), kaynak: str = Form(""),
                    lisans: str = Form("")):
    try:
        return servis.csv_aktar(vt, await dosya.read(), dosya.filename or "dosya.csv", kaynak, lisans, k["ad"])
    except ValueError as h:
        _hata(h)


@app.get("/api/veri/aktarimlar")
def aktarimlar(vt: VT, k: VeriYetkisi):
    return {"aktarimlar": servis.veri_aktarimlari(vt)}


@app.get("/api/veri/geri-gonderilenler")
def geri_gonderilenler(vt: VT, k: VeriYetkisi):
    return {"kayitlar": servis.kayitlar(vt, "geri_gonderildi")}


@app.put("/api/veri/kayit/{tablo}/{kayit_id}")
def kayit_duzelt(tablo: str, kayit_id: int, govde: dict, vt: VT, k: VeriYetkisi):
    try:
        servis.kayit_duzelt(vt, tablo, kayit_id, govde, k)
        return {"mesaj": "Kayıt düzeltildi ve tekrar onaya gönderildi."}
    except (ValueError, PermissionError) as h:
        _hata(h)


# -------------------------------------------------------------------- YÖNETİM
@app.get("/api/yonetim/bekleyenler")
def bekleyenler(vt: VT, k: YoneticiYetkisi):
    return {"kayitlar": servis.kayitlar(vt, "taslak")}


class Karar(BaseModel):
    tablo: str
    kayit_id: int
    islem: str
    aciklama: str = ""


@app.post("/api/yonetim/karar")
def karar(govde: Karar, vt: VT, k: Annotated[dict, Depends(yetki("kullanici", "veri", "yonetici"))]):
    # Rol denetimi servis.karar_ver içinde yapılır: yönetici değilse işlem reddedilir (403).
    try:
        servis.karar_ver(vt, govde.tablo, govde.kayit_id, k, govde.islem, govde.aciklama)
        return {"mesaj": "İşlem kaydedildi."}
    except (ValueError, PermissionError) as h:
        _hata(h)


@app.get("/api/yonetim/gecmis")
def gecmis(vt: VT, k: YoneticiYetkisi):
    return {"islemler": servis.islem_gecmisi(vt)}


# ------------------------------------------------------------- ÖNERİ KALİTESİ
@app.get("/api/kalite")
def kalite(vt: VT, k: VeriYetkisi):
    p, n = servis.precision_at_5(vt, servis.urunler(vt))
    return {"precision_at_5": p, "etiketlenen_urun": n}


class Etiket(BaseModel):
    urun_id: int
    secimler: dict[int, bool]


@app.post("/api/kalite/etiket")
def etiket(govde: Etiket, vt: VT, k: VeriYetkisi):
    servis.etiket_kaydet(vt, govde.urun_id, govde.secimler)
    return {"mesaj": "Etiketler kaydedildi."}
