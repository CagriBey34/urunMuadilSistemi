"""İş kuralları: arama, durum hesaplama, muadil bulma, soru-cevap, veri girişi ve onay."""
from __future__ import annotations

import io
import re
from datetime import date, datetime

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .temizleme import MARKA_ESLEME, csv_kontrol, normalize
from .veritabani import calistir, sorgu, tek

HEDEF, BITTI = "Kampanya hedefi", "Kampanya sona erdi"
INCELE, BEKLIYOR, YOK = "İnceleme gerekli", "Onay bekliyor", "Kayıt bulunamadı"
DURUMLAR = [HEDEF, BITTI, INCELE, BEKLIYOR, YOK]
DURUM_ACIKLAMA = {
    HEDEF: "Bu marka, kayıtlı bir boykot kampanyasının hedefinde.",
    BITTI: "Bu marka bir kampanyanın hedefindeydi; kampanya sona erdi.",
    INCELE: "Onaylı kayıtlar birbiriyle çelişiyor; kesin bir şey söylenemiyor.",
    BEKLIYOR: "Bu marka için bir kayıt var ama henüz doğrulanmadı.",
    YOK: "Kayıtlarımızda bu marka için kampanya yok. Bu, kesin olarak boykot dışı demek değildir.",
}
ILISKI_TURLERI = ["Ana şirket", "Üretici", "İş ortağı", "Büyük ortak"]
ONAYLANABILIR = {"urunler", "sirket_iliskileri", "degerlendirmeler"}


def simdi() -> datetime:
    return datetime.now().replace(microsecond=0)


def _metin(x) -> str:
    return "" if x is None else str(x).strip()


def _tarih(x) -> str | None:
    if x is None or x == "":
        return None
    return x.isoformat() if isinstance(x, (date, datetime)) else str(x)


def kimlik(vt, tablo: str, ad: str) -> int:
    """Ada göre kayıt numarasını bulur; yoksa ekler (markalar, sirketler, kategoriler)."""
    var = tek(vt, f"SELECT id FROM {tablo} WHERE ad=%s", (ad,))
    return var["id"] if var else calistir(vt, f"INSERT INTO {tablo}(ad) VALUES(%s)", (ad,))


# --------------------------------------------------------------- DURUM
def durum_hesapla(kayitlar: list[dict]) -> str:
    onayli = {d["durum"] for d in kayitlar if d["onay"] == "onayli"}
    if len(onayli) > 1:
        return INCELE  # onaylı kayıtlar çelişiyor
    if onayli:
        return onayli.pop()
    return BEKLIYOR if any(d["onay"] == "taslak" for d in kayitlar) else YOK


def marka_durumlari(vt) -> dict[str, str]:
    gruplar: dict[str, list] = {r["ad"]: [] for r in sorgu(vt, "SELECT ad FROM markalar")}
    for d in sorgu(vt, "SELECT m.ad marka, d.durum, d.onay FROM degerlendirmeler d "
                       "JOIN markalar m ON m.id=d.marka_id"):
        gruplar[d["marka"]].append(d)
    return {m: durum_hesapla(l) for m, l in gruplar.items()}


def urunler(vt) -> pd.DataFrame:
    """Ziyaretçiye açık (onaylı) ürünler."""
    df = pd.DataFrame(sorgu(vt,
        "SELECT u.id, u.ad, m.ad marka, k.ad kategori, u.tur, u.renk, u.cinsiyet, u.kullanim "
        "FROM urunler u JOIN markalar m ON m.id=u.marka_id JOIN kategoriler k ON k.id=u.kategori_id "
        "WHERE u.onay='onayli' ORDER BY u.ad"),
        columns=["id", "ad", "marka", "kategori", "tur", "renk", "cinsiyet", "kullanim"])
    for sutun in ("renk", "cinsiyet", "kullanim"):
        df[sutun] = df[sutun].fillna("")  # boş alanlar "Veri yok" olarak gösterilir
    df["durum"] = df["marka"].map(marka_durumlari(vt))
    return df


# --------------------------------------------------------------- ARAMA
def ara(df: pd.DataFrame, sorgu_metni="", kategori=None, marka=None, durum=None) -> pd.DataFrame:
    """Aranan her kelime ürün bilgilerinin içinde geçmelidir. Filtreler birlikte uygulanır."""
    metin = (df["ad"] + " " + df["marka"] + " " + df["kategori"] + " " + df["tur"] + " " + df["renk"]
             + " " + df["cinsiyet"]).map(normalize)
    maske = pd.Series(True, index=df.index)
    for kelime in normalize(sorgu_metni or "").split():
        maske &= metin.str.contains(kelime, regex=False)
    for sutun, secim in (("kategori", kategori), ("marka", marka), ("durum", durum)):
        if secim:
            maske &= df[sutun].isin(secim)
    return df[maske]


# ------------------------------------------------------- ŞİRKET VE BOYKOT BİLGİSİ
def iliskiler(vt, marka: str) -> list[dict]:
    """Onaylı ve henüz onaylanmamış (taslak) bağlantılar. Taslaklar 'dogrulandi=False' ile işaretlenir."""
    satirlar = sorgu(vt,
        "SELECT i.id, s.ad sirket, i.iliski_turu, i.aciklama, i.kaynak, i.kontrol_tarihi, i.onay "
        "FROM sirket_iliskileri i JOIN sirketler s ON s.id=i.sirket_id JOIN markalar m ON m.id=i.marka_id "
        "WHERE m.ad=%s AND i.onay IN ('onayli','taslak') ORDER BY i.id", (marka,))
    for s in satirlar:
        s["kontrol_tarihi"] = _tarih(s["kontrol_tarihi"])
        s["dogrulandi"] = s.pop("onay") == "onayli"
    return satirlar


def iliskiler_turlere_gore(vt, marka: str) -> dict[str, list[dict]]:
    """Ana şirket, üretici, iş ortağı ve büyük ortak ayrı ayrı (kaydı olmayan tür boş liste)."""
    gruplar = {t: [] for t in ILISKI_TURLERI}
    for i in iliskiler(vt, marka):
        gruplar[i["iliski_turu"]].append(i)
    return gruplar


def degerlendirmeler(vt, marka: str) -> list[dict]:
    """Ziyaretçiye açık değerlendirmeler: yalnızca onaylılar."""
    satirlar = sorgu(vt,
        "SELECT d.id, b.kampanya, b.baglanti kaynak, d.durum, d.gerekce, d.marka_yaniti, d.kontrol_tarihi "
        "FROM degerlendirmeler d JOIN boykot_kaynaklari b ON b.id=d.kaynak_id JOIN markalar m ON m.id=d.marka_id "
        "WHERE m.ad=%s AND d.onay='onayli' ORDER BY d.id", (marka,))
    for s in satirlar:
        s["kontrol_tarihi"] = _tarih(s["kontrol_tarihi"])
    return satirlar


def ortak_ana_sirket(vt, marka: str, durumlar: dict | None = None) -> str | None:
    """Marka, kampanya hedefi olan BAŞKA bir markayla aynı ana şirkete mi ait?"""
    r = sorgu(vt,
        "SELECT m2.ad diger, s.ad sirket FROM sirket_iliskileri a JOIN markalar m ON m.id=a.marka_id "
        "JOIN sirket_iliskileri b ON b.sirket_id=a.sirket_id AND b.marka_id<>a.marka_id "
        "JOIN markalar m2 ON m2.id=b.marka_id JOIN sirketler s ON s.id=a.sirket_id "
        "WHERE m.ad=%s AND a.iliski_turu='Ana şirket' AND b.iliski_turu='Ana şirket' "
        "AND a.onay='onayli' AND b.onay='onayli'", (marka,))
    durumlar = durumlar or marka_durumlari(vt)
    for x in r:
        if durumlar.get(x["diger"]) == HEDEF:
            return f"Ana şirketi ({x['sirket']}), kampanya hedefi {x['diger']} ile aynı."
    return None


def urun_detay(vt, df: pd.DataFrame, urun_id: int) -> dict | None:
    satir = df[df["id"] == urun_id]
    if satir.empty:
        return None
    u = satir.iloc[0].to_dict()
    u["durum_aciklama"] = DURUM_ACIKLAMA[u["durum"]]
    u["iliskiler"] = iliskiler_turlere_gore(vt, u["marka"])
    u["degerlendirmeler"] = degerlendirmeler(vt, u["marka"])
    u["uyari"] = ortak_ana_sirket(vt, u["marka"])
    return u


# ------------------------------------------------------------ MUADİL BULMA
AGIRLIK = {"tur": 0.35, "kullanim": 0.15, "cinsiyet": 0.20, "renk": 0.10, "metin": 0.20}


def _ad_metni(satir) -> str:
    """Marka adı benzerliği etkilemesin diye üründen marka ve genel kelimeler çıkarılır."""
    ad = satir["ad"].lower()
    for m in [satir["marka"].lower()] + [k for k, v in MARKA_ESLEME.items() if v == satir["marka"]]:
        ad = re.sub(r"\b" + re.escape(m) + r"(?!\w)", " ", ad)
    return re.sub(r"\b(men|women|mens|womens|unisex|shoes?|t-?shirts?|tshirts?|s)\b", " ", ad)


def muadil_bul(df: pd.DataFrame, urun_id: int, adet=5, ayni_marka=False, hedefleri_gizle=False) -> pd.DataFrame:
    """Aynı kategorideki ürünleri 0-1 arası benzerlik puanına göre sıralar."""
    urun = df[df["id"] == urun_id].iloc[0]
    aday = df[(df["kategori"] == urun["kategori"]) & (df["id"] != urun_id)]
    if not ayni_marka:
        aday = aday[aday["marka"] != urun["marka"]]
    if hedefleri_gizle:
        aday = aday[aday["durum"] != HEDEF]
    if aday.empty:
        return aday.assign(puan=pd.Series(dtype=float))
    aday = aday.copy()
    metinler = [_ad_metni(urun)] + [_ad_metni(r) for _, r in aday.iterrows()]
    try:
        vek = TfidfVectorizer().fit_transform(metinler)
        metin_puani = cosine_similarity(vek[0], vek[1:])[0]
    except ValueError:  # hiç anlamlı kelime kalmadıysa
        metin_puani = 0.0
    cins = (aday["cinsiyet"] == urun["cinsiyet"]) | (aday["cinsiyet"] == "Unisex") | (urun["cinsiyet"] == "Unisex")
    aday["puan"] = (AGIRLIK["tur"] * (aday["tur"] == urun["tur"])
                    + AGIRLIK["kullanim"] * (aday["kullanim"] == urun["kullanim"])
                    + AGIRLIK["cinsiyet"] * cins
                    + AGIRLIK["renk"] * (aday["renk"] == urun["renk"])
                    + AGIRLIK["metin"] * metin_puani)
    return aday.sort_values(["puan", "id"], ascending=[False, True]).head(adet)


def muadil_listesi(vt, df, urun_id, ayni_marka=False, hedefleri_gizle=False) -> list[dict]:
    durumlar = marka_durumlari(vt)
    sonuc = []
    for r in muadil_bul(df, urun_id, ayni_marka=ayni_marka, hedefleri_gizle=hedefleri_gizle).to_dict("records"):
        sirket_var = bool(iliskiler(vt, r["marka"]))
        r["puan"] = round(float(r["puan"]), 4)
        r["sirket_bilgisi_var"] = sirket_var
        r["uyari"] = ortak_ana_sirket(vt, r["marka"], durumlar)
        sonuc.append(r)
    return sonuc


# ------------------------------------------------------------- KARŞILAŞTIRMA
def karsilastir(vt, df, a: int, b: int) -> list[dict] | None:
    def bilgi(i):
        satir = df[df["id"] == i]
        if satir.empty:
            return None
        u = satir.iloc[0]
        sirket = ", ".join(f"{k['sirket']} ({k['iliski_turu'].lower()})" for k in iliskiler(vt, u["marka"]))
        alanlar = {"Ürün": u["ad"], "Marka": u["marka"], "Kategori": u["kategori"], "Tür": u["tur"],
                   "Renk": u["renk"], "Cinsiyet": u["cinsiyet"], "Kullanım": u["kullanim"],
                   "Durum": u["durum"], "Şirket": sirket}
        return {k: (_metin(v) or "Veri yok") for k, v in alanlar.items()}

    x, y = bilgi(a), bilgi(b)
    if x is None or y is None:
        return None
    return [{"alan": k, "birinci": x[k], "ikinci": y[k]} for k in x]


# --------------------------------------------------------------- MARKALAR
def marka_listesi(vt, df) -> list[dict]:
    durumlar = marka_durumlari(vt)
    sonuc = []
    for marka, grup in df.groupby("marka"):
        kayit = iliskiler(vt, marka)
        sonuc.append({
            "marka": marka, "durum": durumlar[marka], "urun_sayisi": int(len(grup)),
            "sirket": ", ".join(f"{k['sirket']} ({k['iliski_turu'].lower()})" for k in kayit if k["dogrulandi"]),
            "kampanya": ", ".join(k["kampanya"] for k in degerlendirmeler(vt, marka)),
            "uyari": ortak_ana_sirket(vt, marka, durumlar),
        })
    sira = {d: i for i, d in enumerate(DURUMLAR)}
    return sorted(sonuc, key=lambda s: (sira[s["durum"]], s["uyari"] is None, s["marka"]))


# --------------------------------------------------------------- İSTATİSTİK
def istatistik(vt, df, kategori: str | None = None, durum: str | None = None) -> dict:
    v = df
    if kategori:
        v = v[v["kategori"] == kategori]
    if durum:
        v = v[v["durum"] == durum]
    if v.empty:
        return {"bos": True, "mesaj": "Bu seçim için kayıtlı ürün yok, bu yüzden grafik gösterilemiyor."}
    sirketli = sum(bool(iliskiler(vt, m)) for m in v["marka"].unique())

    def say(sutun, ilk=None):
        s = v[sutun].value_counts().head(ilk)
        return [{"ad": k, "adet": int(n)} for k, n in s.items()]

    durum_sayilari = v["durum"].value_counts()
    return {
        "bos": False,
        "urun": int(len(v)), "marka": int(v["marka"].nunique()), "sirket_kaydi_olan_marka": int(sirketli),
        "durumlar": [{"ad": d, "adet": int(durum_sayilari.get(d, 0))} for d in DURUMLAR],
        "turler": say("tur"), "markalar": say("marka", 10),
    }


# ------------------------------------------------------------- SORU-CEVAP
def soru_cevapla(vt, soru: str) -> dict:
    """Yalnızca veritabanındaki kayıtlardan cevap üretir (yapay zekâ kullanmaz).
    Soru ve ürün adları yalnızca veri olarak okunur; içlerindeki yazılar komut olarak çalıştırılmaz."""
    s = normalize(soru)
    if re.search(r"\b(?:(?:degistir|guncelle|onayla|ekle|kaldir)\w*|sil|yap)\b", s):
        return {"cevap": "Bu ekran yalnızca okur; kayıtları buradan değiştiremem.", "kaynaklar": []}
    if re.search(r"muadil|benzer|yerine", s):
        return {"cevap": "Muadil önerileri için ürünün sayfasındaki “Muadilleri göster” düğmesini kullanın. "
                         "Bu bölüm şirket ve kampanya sorularını cevaplar.", "kaynaklar": []}
    durumlar = marka_durumlari(vt)
    adlar = sorted(durumlar, key=len, reverse=True)
    marka = next((a for a in adlar if re.search(r"\b" + re.escape(normalize(a)) + r"\b", s)), None)
    if marka is None:
        if re.search(r"boykot|kampanya|hedef", s) and re.search(r"hangi|liste|neler|kimler", s):
            hedef = sorted(m for m, d in durumlar.items() if d == HEDEF)
            bitti = sorted(m for m, d in durumlar.items() if d == BITTI)
            cevap = ("Onaylı kayıtlara göre kampanya hedefi olan markalar: " + (", ".join(hedef) or "yok") + "."
                     + (" Kampanyası sona eren markalar: " + ", ".join(bitti) + "." if bitti else "")
                     + " Diğer markalar için kayıt yok; bu, kesin olarak boykot dışı oldukları anlamına gelmez.")
            kaynaklar = [k["kaynak"] for m in hedef + bitti for k in degerlendirmeler(vt, m)]
            return {"cevap": cevap, "kaynaklar": list(dict.fromkeys(kaynaklar))}
        return {"cevap": "Kayıtlarımda bu soruyla eşleşen bir marka yok, bu yüzden cevap veremiyorum.",
                "kaynaklar": []}
    if re.search(r"boykot|kampanya|hedef", s):
        durum, kayit = durumlar[marka], degerlendirmeler(vt, marka)
        cevap = f"{marka}: {durum}. {DURUM_ACIKLAMA[durum]}"
        for k in kayit:
            cevap += f"\n\n{k['kampanya']} ({k['durum']}): {k['gerekce'] or ''}"
            if k["marka_yaniti"]:
                cevap += f"\n\nMarkanın açıklaması: {k['marka_yaniti']}"
        return {"cevap": cevap, "kaynaklar": [k["kaynak"] for k in kayit if k["kaynak"]]}
    kayit = iliskiler(vt, marka)
    if not kayit:
        return {"cevap": f"{marka} için şirket kaydı yok (Veri yok).", "kaynaklar": []}
    satir = [f"{k['iliski_turu']}: {k['sirket']} ({k['aciklama'] or ''}; {k['kontrol_tarihi']} tarihli kayıt"
             + ("" if k["dogrulandi"] else ", henüz doğrulanmadı") + ")" for k in kayit]
    return {"cevap": f"{marka}\n\n" + "\n\n".join(satir),
            "kaynaklar": list(dict.fromkeys(k["kaynak"] for k in kayit))}


# ------------------------------------------------------------- VERİ GİRİŞİ
def _zorunlu(alanlar: dict, adlar: dict) -> None:
    eksik = [etiket for anahtar, etiket in adlar.items() if not _metin(alanlar.get(anahtar))]
    if eksik:
        raise ValueError("Şu alanlar boş bırakılamaz: " + ", ".join(eksik) + ".")


def urun_ekle(vt, alanlar: dict, ekleyen: str) -> int:
    _zorunlu(alanlar, {"id": "Ürün numarası", "ad": "Ürün adı", "marka": "Marka", "kategori": "Kategori",
                       "tur": "Tür"})
    try:
        uid = int(alanlar["id"])
    except (TypeError, ValueError):
        raise ValueError("Ürün numarası sayı olmalı.") from None
    var = tek(vt, "SELECT id FROM urunler WHERE id=%s OR (ad=%s AND renk<=>%s AND tur=%s)",
              (uid, _metin(alanlar["ad"]), _metin(alanlar.get("renk")) or None, _metin(alanlar["tur"])))
    if var:
        raise ValueError(f"Bu ürün zaten kayıtlı (no {var['id']}).")
    calistir(vt, "INSERT INTO urunler(id,ad,marka_id,kategori_id,tur,renk,cinsiyet,kullanim,onay,ekleyen) "
                 "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'taslak',%s)",
             (uid, _metin(alanlar["ad"]), kimlik(vt, "markalar", _metin(alanlar["marka"])),
              kimlik(vt, "kategoriler", _metin(alanlar["kategori"])), _metin(alanlar["tur"]),
              _metin(alanlar.get("renk")) or None, _metin(alanlar.get("cinsiyet")) or None,
              _metin(alanlar.get("kullanim")) or None, ekleyen))
    vt.commit()
    return uid


def iliski_ekle(vt, alanlar: dict, ekleyen: str, onay="taslak", onaylayan=None, onay_zamani=None) -> int:
    _zorunlu(alanlar, {"marka": "Marka", "sirket": "Şirket", "iliski_turu": "İlişki türü",
                       "kaynak": "Kaynak bağlantısı", "kontrol_tarihi": "Kontrol tarihi"})
    if alanlar["iliski_turu"] not in ILISKI_TURLERI:
        raise ValueError("Geçersiz ilişki türü.")
    m, s = kimlik(vt, "markalar", _metin(alanlar["marka"])), kimlik(vt, "sirketler", _metin(alanlar["sirket"]))
    if tek(vt, "SELECT id FROM sirket_iliskileri WHERE marka_id=%s AND sirket_id=%s AND iliski_turu=%s",
           (m, s, alanlar["iliski_turu"])):
        vt.rollback()
        raise ValueError("Bu şirket ilişkisi zaten kayıtlı.")
    yeni = calistir(vt,
        "INSERT INTO sirket_iliskileri(marka_id,sirket_id,iliski_turu,aciklama,kaynak,kontrol_tarihi,onay,"
        "ekleyen,onaylayan,onay_zamani) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (m, s, alanlar["iliski_turu"], _metin(alanlar.get("aciklama")) or None, _metin(alanlar["kaynak"]),
         _metin(alanlar["kontrol_tarihi"]), onay, ekleyen, onaylayan, onay_zamani))
    vt.commit()
    return yeni


def degerlendirme_ekle(vt, alanlar: dict, ekleyen: str, onay="taslak", onaylayan=None, onay_zamani=None) -> int:
    """Kaynak veya tarih eksik olsa da taslak kaydedilir; ama onaylanamaz (yayımlanamaz)."""
    _zorunlu(alanlar, {"marka": "Marka", "kampanya": "Kampanya", "durum": "Durum"})
    if alanlar["durum"] not in (HEDEF, BITTI):
        raise ValueError("Geçersiz durum.")
    m = kimlik(vt, "markalar", _metin(alanlar["marka"]))
    baglanti = _metin(alanlar.get("kaynak")) or None
    kaynak = tek(vt, "SELECT id FROM boykot_kaynaklari WHERE kampanya=%s AND baglanti<=>%s",
                 (_metin(alanlar["kampanya"]), baglanti))
    kaynak_id = kaynak["id"] if kaynak else calistir(
        vt, "INSERT INTO boykot_kaynaklari(kampanya,baglanti) VALUES(%s,%s)", (_metin(alanlar["kampanya"]), baglanti))
    if tek(vt, "SELECT id FROM degerlendirmeler WHERE marka_id=%s AND kaynak_id=%s AND durum=%s",
           (m, kaynak_id, alanlar["durum"])):
        vt.rollback()
        raise ValueError("Bu değerlendirme zaten kayıtlı.")
    yeni = calistir(vt,
        "INSERT INTO degerlendirmeler(marka_id,kaynak_id,durum,gerekce,marka_yaniti,kontrol_tarihi,onay,ekleyen,"
        "onaylayan,onay_zamani) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (m, kaynak_id, alanlar["durum"], _metin(alanlar.get("gerekce")) or None,
         _metin(alanlar.get("marka_yaniti")) or None, _metin(alanlar.get("kontrol_tarihi")) or None,
         onay, ekleyen, onaylayan, onay_zamani))
    vt.commit()
    return yeni


def csv_aktar(vt, icerik: bytes, dosya_adi: str, kaynak: str, lisans: str, aktaran: str) -> dict:
    """CSV'deki ürünleri kontrol eder; geçerlileri taslak olarak ekler, hatalıları ayrı listeler."""
    if not _metin(kaynak):
        raise ValueError("Veri kaynağı boş bırakılamaz.")
    try:
        ham = pd.read_csv(io.BytesIO(icerik), sep=None, engine="python", dtype=str, keep_default_na=True)
    except Exception as h:  # bozuk dosya
        raise ValueError(f"Dosya okunamadı: {h}") from None
    gecerli, hatalar = csv_kontrol(ham)
    aktarim = calistir(vt, "INSERT INTO veri_aktarimlari(kaynak,lisans,dosya_adi,aktaran,aktarim_zamani) "
                           "VALUES(%s,%s,%s,%s,%s)", (kaynak.strip(), _metin(lisans) or None, dosya_adi, aktaran, simdi()))
    eklenen = 0
    for u in gecerli.to_dict("records"):
        var = tek(vt, "SELECT id FROM urunler WHERE id=%s OR (ad=%s AND renk<=>%s AND tur=%s)",
                  (int(u["id"]), u["ad"], u["renk"], u["tur"]))
        if var:
            hatalar.append({"satir": int(u["satir"]), "neden": f"Mükerrer: ürün zaten kayıtlı (no {var['id']})"})
            continue
        calistir(vt, "INSERT INTO urunler(id,ad,marka_id,kategori_id,tur,renk,cinsiyet,kullanim,onay,aktarim_id,"
                     "ekleyen) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'taslak',%s,%s)",
                 (int(u["id"]), u["ad"], kimlik(vt, "markalar", u["marka"]), kimlik(vt, "kategoriler", u["kategori"]),
                  u["tur"], u["renk"], u["cinsiyet"], u["kullanim"], aktarim, aktaran))
        eklenen += 1
    calistir(vt, "UPDATE veri_aktarimlari SET eklenen=%s, hatali=%s WHERE id=%s", (eklenen, len(hatalar), aktarim))
    vt.commit()
    return {"aktarim_id": aktarim, "eklenen": eklenen,
            "hatalar": sorted(hatalar, key=lambda h: h["satir"])}


def veri_aktarimlari(vt) -> list[dict]:
    satirlar = sorgu(vt, "SELECT * FROM veri_aktarimlari ORDER BY id DESC")
    for s in satirlar:
        s["aktarim_zamani"] = _tarih(s["aktarim_zamani"])
    return satirlar


# -------------------------------------------------------------- ONAY SÜRECİ
BEKLEYEN_SQL = {
    "degerlendirmeler":
        "SELECT d.id, CONCAT(m.ad, ': ', d.durum, ' (', b.kampanya, ')') baslik, d.gerekce detay, "
        "b.baglanti kaynak, d.kontrol_tarihi, d.ekleyen, d.geri_notu FROM degerlendirmeler d "
        "JOIN markalar m ON m.id=d.marka_id JOIN boykot_kaynaklari b ON b.id=d.kaynak_id WHERE d.onay=%s",
    "sirket_iliskileri":
        "SELECT i.id, CONCAT(m.ad, ' → ', s.ad, ' (', i.iliski_turu, ')') baslik, i.aciklama detay, "
        "i.kaynak, i.kontrol_tarihi, i.ekleyen, i.geri_notu FROM sirket_iliskileri i "
        "JOIN markalar m ON m.id=i.marka_id JOIN sirketler s ON s.id=i.sirket_id WHERE i.onay=%s",
    "urunler":
        "SELECT u.id, u.ad baslik, CONCAT(k.ad, ' / ', u.tur) detay, NULL kaynak, NULL kontrol_tarihi, "
        "u.ekleyen, u.geri_notu FROM urunler u JOIN kategoriler k ON k.id=u.kategori_id WHERE u.onay=%s LIMIT 100",
}


def kayitlar(vt, durum: str) -> list[dict]:
    """durum: 'taslak' (onay bekleyen) veya 'geri_gonderildi'."""
    sonuc = []
    for tablo, sql in BEKLEYEN_SQL.items():
        for r in sorgu(vt, sql, (durum,)):
            r["tablo"] = tablo
            r["kontrol_tarihi"] = _tarih(r["kontrol_tarihi"])
            sonuc.append(r)
    return sonuc


def karar_ver(vt, tablo: str, kayit_id: int, kullanici: dict, islem: str, aciklama: str = "") -> None:
    """Onay, ret veya geri gönderme. Yalnızca yönetici yapabilir; kim ve ne zaman yaptığı saklanır."""
    if not kullanici or kullanici.get("rol") != "yonetici":
        raise PermissionError("Bu işlemi yalnızca yönetici yapabilir.")
    if tablo not in ONAYLANABILIR:
        raise ValueError("Geçersiz kayıt türü.")
    if islem not in ("onay", "ret", "geri_gonderme"):
        raise ValueError("Geçersiz işlem.")
    k = tek(vt, f"SELECT * FROM {tablo} WHERE id=%s", (kayit_id,))
    if k is None:
        raise ValueError("Kayıt bulunamadı.")
    if islem == "geri_gonderme" and not _metin(aciklama):
        raise ValueError("Geri gönderirken neyin düzeltilmesi gerektiğini yazın.")
    if islem == "onay" and tablo != "urunler":
        baglanti = k.get("kaynak") if tablo == "sirket_iliskileri" else (
            tek(vt, "SELECT baglanti FROM boykot_kaynaklari WHERE id=%s", (k["kaynak_id"],)) or {}).get("baglanti")
        if not _metin(baglanti) or not k.get("kontrol_tarihi"):
            raise ValueError("Kaynağı veya kontrol tarihi eksik kayıt onaylanamaz (yayımlanamaz).")
    yeni_durum = {"onay": "onayli", "ret": "ret", "geri_gonderme": "geri_gonderildi"}[islem]
    zaman = simdi()
    calistir(vt, f"UPDATE {tablo} SET onay=%s, onaylayan=%s, onay_zamani=%s, geri_notu=%s WHERE id=%s",
             (yeni_durum, kullanici["ad"], zaman, _metin(aciklama) or None if islem == "geri_gonderme" else None,
              kayit_id))
    calistir(vt, "INSERT INTO islem_kayitlari(tablo,kayit_id,islem,kisi,aciklama,zaman) VALUES(%s,%s,%s,%s,%s,%s)",
             (tablo, kayit_id, islem, kullanici["ad"], _metin(aciklama) or None, zaman))
    vt.commit()


def kayit_duzelt(vt, tablo: str, kayit_id: int, alanlar: dict, kullanici: dict) -> None:
    """Geri gönderilen kaydı düzeltip tekrar onaya gönderir (taslak yapar)."""
    if kullanici.get("rol") not in ("veri", "yonetici"):
        raise PermissionError("Bu işlem için veri girişi yetkisi gerekir.")
    k = tek(vt, f"SELECT * FROM {tablo} WHERE id=%s", (kayit_id,)) if tablo in ONAYLANABILIR else None
    if k is None or k["onay"] != "geri_gonderildi":
        raise ValueError("Yalnızca geri gönderilen kayıtlar düzeltilebilir.")
    if tablo == "sirket_iliskileri":
        _zorunlu(alanlar, {"kaynak": "Kaynak bağlantısı", "kontrol_tarihi": "Kontrol tarihi"})
        calistir(vt, "UPDATE sirket_iliskileri SET aciklama=%s, kaynak=%s, kontrol_tarihi=%s WHERE id=%s",
                 (_metin(alanlar.get("aciklama")) or None, _metin(alanlar["kaynak"]),
                  _metin(alanlar["kontrol_tarihi"]), kayit_id))
    elif tablo == "degerlendirmeler":
        baglanti = _metin(alanlar.get("kaynak")) or None
        kampanya = tek(vt, "SELECT kampanya FROM boykot_kaynaklari WHERE id=%s", (k["kaynak_id"],))["kampanya"]
        var = tek(vt, "SELECT id FROM boykot_kaynaklari WHERE kampanya=%s AND baglanti<=>%s", (kampanya, baglanti))
        kaynak_id = var["id"] if var else calistir(
            vt, "INSERT INTO boykot_kaynaklari(kampanya,baglanti) VALUES(%s,%s)", (kampanya, baglanti))
        calistir(vt, "UPDATE degerlendirmeler SET kaynak_id=%s, gerekce=%s, kontrol_tarihi=%s WHERE id=%s",
                 (kaynak_id, _metin(alanlar.get("gerekce")) or k["gerekce"],
                  _metin(alanlar.get("kontrol_tarihi")) or None, kayit_id))
    calistir(vt, f"UPDATE {tablo} SET onay='taslak', geri_notu=NULL WHERE id=%s", (kayit_id,))
    vt.commit()


def islem_gecmisi(vt, limit=50) -> list[dict]:
    satirlar = sorgu(vt, "SELECT * FROM islem_kayitlari ORDER BY zaman DESC, id DESC LIMIT %s", (limit,))
    for s in satirlar:
        s["zaman"] = _tarih(s["zaman"])
    return satirlar


# ------------------------------------------------------------ ÖNERİ KALİTESİ
def etiket_kaydet(vt, urun_id: int, secimler: dict[int, bool]) -> None:
    for oneri_id, uygun in secimler.items():
        calistir(vt, "REPLACE INTO etiketler(urun_id,oneri_id,uygun) VALUES(%s,%s,%s)",
                 (int(urun_id), int(oneri_id), int(bool(uygun))))
    vt.commit()


def precision_at_5(vt, df) -> tuple[float | None, int]:
    """Ekibin elle verdiği etiketlerden Precision@5. Yalnızca 5 önerisi de etiketli ürünler sayılır."""
    etiket = {(r["urun_id"], r["oneri_id"]): r["uygun"] for r in sorgu(vt, "SELECT * FROM etiketler")}
    puanlar = []
    for uid in {k[0] for k in etiket}:
        if uid not in set(df["id"]):
            continue
        ids = muadil_bul(df, uid)["id"].tolist()
        if len(ids) == 5 and all((uid, i) in etiket for i in ids):
            puanlar.append(sum(etiket[(uid, i)] for i in ids) / 5)
    return (sum(puanlar) / len(puanlar) if puanlar else None), len(puanlar)


# -------------------------------------------------------------------- ÖZET
def ozet(vt, df) -> dict:
    durumlar = df.drop_duplicates("marka")["durum"].value_counts()
    return {"urun": int(len(df)), "marka": int(df["marka"].nunique()),
            "hedef_marka": int(durumlar.get(HEDEF, 0)),
            "onayli_degerlendirme": int(tek(vt, "SELECT COUNT(*) n FROM degerlendirmeler WHERE onay='onayli'")["n"])}
