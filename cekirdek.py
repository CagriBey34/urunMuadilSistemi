"""Projenin çekirdeği: temizleme, veritabanı, arama, muadil bulma, soru-cevap.
Ekran kodu app.py içindedir; burada hiç ekran kodu yoktur, bu yüzden test edilebilir."""
from __future__ import annotations

import re
import sqlite3
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KOK = Path(__file__).parent
VT_YOLU = KOK / "muadil.db"

# ---------------------------------------------------------------- 1. TEMİZLEME
TURLER = {  # veri setindeki tür -> (bizim kategori, Türkçe tür)
    "Casual Shoes": ("Ayakkabı", "Günlük ayakkabı"),
    "Sports Shoes": ("Ayakkabı", "Spor ayakkabı"),
    "Formal Shoes": ("Ayakkabı", "Klasik ayakkabı"),
    "Tshirts": ("Tişört", "Tişört"),
    "Jeans": ("Pantolon", "Kot pantolon"),
    "Trousers": ("Pantolon", "Kumaş pantolon"),
    "Track Pants": ("Pantolon", "Eşofman altı"),
}
RENKLER = {
    "Black": "Siyah", "White": "Beyaz", "Grey": "Gri", "Charcoal": "Antrasit", "Silver": "Gümüş",
    "Blue": "Mavi", "Navy Blue": "Lacivert", "Red": "Kırmızı", "Maroon": "Bordo", "Pink": "Pembe",
    "Purple": "Mor", "Lavender": "Lila", "Green": "Yeşil", "Olive": "Haki yeşil", "Khaki": "Haki",
    "Yellow": "Sarı", "Brown": "Kahverengi", "Tan": "Taba", "Beige": "Bej",
}
CINSIYET = {"Men": "Erkek", "Women": "Kadın", "Unisex": "Unisex"}
KULLANIM = {"Casual": "Günlük", "Sports": "Spor", "Formal": "Resmî"}

# Uzun adlar önce denenir; yoksa "Lee Cooper" yanlışlıkla "Lee" sayılır.
MARKA_ESLEME = {
    "united colors of benetton": "Benetton", "ucb": "Benetton", "adidas": "Adidas", "fila": "Fila",
    "puma": "Puma", "nike": "Nike", "reebok": "Reebok", "lee cooper": "Lee Cooper", "lee": "Lee",
    "wrangler": "Wrangler", "vans": "Vans", "denizen": "Denizen", "only": "Only", "gas": "Gas",
    "arrow sport": "Arrow", "arrow": "Arrow", "kalenji": "Kalenji", "converse": "Converse",
}
_AYRAC = re.compile(r"\s+(?:men|women|unisex|mens|womens)(?:'s)?\b", re.I)
_COCUK = re.compile(r"\b(?:kids?|boys?|girls?|kidswear|infant)\b", re.I)


def normalize(metin: str) -> str:
    """Türkçe harf ve büyük/küçük farkını kaldırır: 'TİŞÖRT' ve 'tişört' aynı olur."""
    metin = str(metin).replace("İ", "i").replace("I", "ı").lower()
    return " ".join(metin.translate(str.maketrans("ıçğöşüâî", "icgosuai")).split())


def marka_bul(ad: str) -> str:
    kucuk = ad.lower().strip()
    for anahtar in sorted(MARKA_ESLEME, key=len, reverse=True):
        if re.match(re.escape(anahtar) + r"\b", kucuk):
            return MARKA_ESLEME[anahtar]
    parca = _AYRAC.split(ad, maxsplit=1)
    return parca[0].strip() if len(parca) > 1 else "Bilinmiyor"


def temizle(ham: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Ham veriyi temizler; her adımda kaç satır elendiğini rapor eder."""
    rapor = {"Ham satır": len(ham)}
    df = ham[ham["articleType"].isin(TURLER)].copy()
    rapor["Kapsam dışı tür"] = len(ham) - len(df)

    n = len(df)
    df = df.dropna(subset=["id", "productDisplayName", "baseColour", "gender", "usage"])
    rapor["Eksik alan"] = n - len(df)

    n = len(df)
    df = df[df["gender"].isin(CINSIYET) & ~df["productDisplayName"].str.contains(_COCUK)]
    rapor["Çocuk ürünü"] = n - len(df)

    n = len(df)
    yanlis = df["productDisplayName"].str.contains(r"\bshorts?\b", case=False, regex=True)
    df = df[~yanlis]
    rapor["Yanlış etiket (pantolon yazan şort)"] = n - len(df)

    n = len(df)
    df = df.drop_duplicates(subset=["productDisplayName", "baseColour", "articleType"])
    rapor["Tekrar eden ürün"] = n - len(df)

    sonuc = pd.DataFrame({
        "id": df["id"].astype(int),
        "ad": df["productDisplayName"].str.strip(),
        "marka": df["productDisplayName"].map(marka_bul),
        "kategori": df["articleType"].map(lambda t: TURLER[t][0]),
        "tur": df["articleType"].map(lambda t: TURLER[t][1]),
        "renk": df["baseColour"].map(lambda r: RENKLER.get(r, r)),
        "cinsiyet": df["gender"].map(CINSIYET),
        "kullanim": df["usage"].map(lambda k: KULLANIM.get(k, k)),
    }).reset_index(drop=True)
    rapor["Temiz satır"] = len(sonuc)
    return sonuc, rapor


# --------------------------------------------------------------- 2. VERİTABANI
SEMA = """
CREATE TABLE IF NOT EXISTS markalar(id INTEGER PRIMARY KEY, ad TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS sirketler(id INTEGER PRIMARY KEY, ad TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS urunler(
  id INTEGER PRIMARY KEY, ad TEXT NOT NULL, marka_id INTEGER NOT NULL REFERENCES markalar(id),
  kategori TEXT NOT NULL, tur TEXT NOT NULL, renk TEXT, cinsiyet TEXT, kullanim TEXT,
  onay TEXT NOT NULL DEFAULT 'taslak', veri_kaynagi TEXT, aktarim_zamani TEXT,
  onaylayan TEXT, onay_zamani TEXT);
CREATE TABLE IF NOT EXISTS iliskiler(
  id INTEGER PRIMARY KEY, marka_id INTEGER NOT NULL REFERENCES markalar(id),
  sirket_id INTEGER NOT NULL REFERENCES sirketler(id), iliski_turu TEXT NOT NULL,
  aciklama TEXT, kaynak TEXT, kontrol_tarihi TEXT, onay TEXT NOT NULL DEFAULT 'taslak',
  onaylayan TEXT, onay_zamani TEXT, UNIQUE(marka_id, sirket_id, iliski_turu));
CREATE TABLE IF NOT EXISTS degerlendirmeler(
  id INTEGER PRIMARY KEY, marka_id INTEGER NOT NULL REFERENCES markalar(id),
  kampanya TEXT NOT NULL, durum TEXT NOT NULL, gerekce TEXT, marka_yaniti TEXT,
  kaynak TEXT, kontrol_tarihi TEXT, onay TEXT NOT NULL DEFAULT 'taslak',
  onaylayan TEXT, onay_zamani TEXT, UNIQUE(marka_id, kampanya, durum, kaynak));
CREATE TABLE IF NOT EXISTS etiketler(
  urun_id INTEGER, oneri_id INTEGER, uygun INTEGER, PRIMARY KEY(urun_id, oneri_id));
"""
HEDEF, BITTI = "Kampanya hedefi", "Kampanya sona erdi"
INCELE, BEKLIYOR, YOK = "İnceleme gerekli", "Onay bekliyor", "Kayıt bulunamadı"
ONAYLANABILIR = ("urunler", "iliskiler", "degerlendirmeler")


def baglan(yol=VT_YOLU) -> sqlite3.Connection:
    vt = sqlite3.connect(str(yol), check_same_thread=False)
    vt.row_factory = sqlite3.Row
    vt.execute("PRAGMA foreign_keys=ON")
    vt.executescript(SEMA)
    return vt


def _kimlik(vt, tablo: str, ad: str) -> int:
    vt.execute(f"INSERT OR IGNORE INTO {tablo}(ad) VALUES(?)", (ad,))
    return vt.execute(f"SELECT id FROM {tablo} WHERE ad=?", (ad,)).fetchone()[0]


def _simdi() -> str:
    return datetime.now().isoformat(timespec="seconds")


def urunleri_yaz(vt, df: pd.DataFrame, kaynak: str, onay="taslak") -> tuple[int, list[str]]:
    """Ürünleri ekler. Aynı numara ya da aynı ad+renk+tür varsa eklemez, uyarı döndürür."""
    if not kaynak.strip():
        raise ValueError("Veri kaynağı boş olamaz.")
    eklenen, uyarilar = 0, []
    for u in df.to_dict("records"):
        var = vt.execute("SELECT id FROM urunler WHERE id=? OR (ad=? AND renk=? AND tur=?)",
                         (int(u["id"]), u["ad"], u["renk"], u["tur"])).fetchone()
        if var:
            uyarilar.append(f"{u['ad']}: zaten kayıtlı (no {var[0]})")
            continue
        vt.execute("INSERT INTO urunler(id,ad,marka_id,kategori,tur,renk,cinsiyet,kullanim,onay,"
                   "veri_kaynagi,aktarim_zamani) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                   (int(u["id"]), u["ad"], _kimlik(vt, "markalar", u["marka"]), u["kategori"], u["tur"],
                    u["renk"], u["cinsiyet"], u["kullanim"], onay, kaynak, _simdi()))
        eklenen += 1
    vt.commit()
    return eklenen, uyarilar


def iliski_ekle(vt, marka, sirket, iliski_turu, aciklama, kaynak, kontrol_tarihi) -> None:
    if not all(str(x or "").strip() for x in (marka, sirket, iliski_turu, kaynak, kontrol_tarihi)):
        raise ValueError("Marka, şirket, ilişki türü, kaynak ve tarih zorunludur.")
    try:
        vt.execute("INSERT INTO iliskiler(marka_id,sirket_id,iliski_turu,aciklama,kaynak,kontrol_tarihi)"
                   " VALUES(?,?,?,?,?,?)", (_kimlik(vt, "markalar", marka), _kimlik(vt, "sirketler", sirket),
                                            iliski_turu, aciklama, kaynak, str(kontrol_tarihi)))
        vt.commit()
    except sqlite3.IntegrityError:
        vt.rollback()
        raise ValueError("Bu ilişki zaten kayıtlı.") from None


def degerlendirme_ekle(vt, marka, kampanya, durum, gerekce, marka_yaniti, kaynak, kontrol_tarihi) -> None:
    """Kaynak eksik olsa da taslak kaydedilir; ama onaylanamaz (bkz. onayla)."""
    if durum not in (HEDEF, BITTI):
        raise ValueError("Geçersiz durum.")
    if not str(marka or "").strip() or not str(kampanya or "").strip():
        raise ValueError("Marka ve kampanya zorunludur.")
    try:
        vt.execute("INSERT INTO degerlendirmeler(marka_id,kampanya,durum,gerekce,marka_yaniti,kaynak,"
                   "kontrol_tarihi) VALUES(?,?,?,?,?,?,?)",
                   (_kimlik(vt, "markalar", marka), kampanya, durum, gerekce, marka_yaniti, kaynak,
                    str(kontrol_tarihi or "")))
        vt.commit()
    except sqlite3.IntegrityError:
        vt.rollback()
        raise ValueError("Bu değerlendirme zaten kayıtlı.") from None


def karar_ver(vt, tablo, kayit_id, rol, kisi, onay=True) -> None:
    """Onay ya da ret. Yalnızca yönetici yapabilir; kim ve ne zaman yaptığı saklanır."""
    if rol != "Yönetici":
        raise PermissionError("Bu işlemi yalnızca yönetici yapabilir.")
    if tablo not in ONAYLANABILIR:
        raise ValueError("Geçersiz tablo.")
    if not str(kisi or "").strip():
        raise ValueError("Onaylayan kişinin adı gerekli.")
    k = vt.execute(f"SELECT * FROM {tablo} WHERE id=?", (kayit_id,)).fetchone()
    if k is None:
        raise ValueError("Kayıt yok.")
    if onay and tablo != "urunler" and not (str(k["kaynak"] or "").strip()
                                           and str(k["kontrol_tarihi"] or "").strip()):
        raise ValueError("Kaynağı veya tarihi eksik kayıt onaylanamaz.")
    vt.execute(f"UPDATE {tablo} SET onay=?, onaylayan=?, onay_zamani=? WHERE id=?",
               ("onayli" if onay else "ret", kisi.strip(), _simdi(), kayit_id))
    vt.commit()


def veritabanini_kur(yol=VT_YOLU, ham_dosya=None) -> dict:
    """CSV dosyalarından veritabanını sıfırdan kurar."""
    Path(yol).unlink(missing_ok=True)
    vt = baglan(yol)
    ham_dosya = Path(ham_dosya or KOK / "veri" / "ham_urunler.csv")
    ayrac = "|" if "|" in ham_dosya.open(encoding="utf-8").readline() else ","
    ham = pd.read_csv(ham_dosya, sep=ayrac, on_bad_lines="skip")
    temiz, rapor = temizle(ham)
    urunleri_yaz(vt, temiz, "Fashion Product Images (Kaggle, P. Aggarwal)", onay="onayli")
    for s in pd.read_csv(KOK / "veri" / "sirket_iliskileri.csv", sep="|").to_dict("records"):
        iliski_ekle(vt, s["marka"], s["sirket"], s["iliski_turu"], s["aciklama"], s["kaynak"], s["kontrol_tarihi"])
    for b in pd.read_csv(KOK / "veri" / "boykot_kayitlari.csv", sep="|").to_dict("records"):
        degerlendirme_ekle(vt, b["marka"], b["kampanya"], b["durum"], b["gerekce"], b["marka_yaniti"],
                           b["kaynak"], b["kontrol_tarihi"])
    vt.close()
    return rapor


# ------------------------------------------------------------ 3. SORGU VE ARAMA
def durum_hesapla(degerlendirmeler: list) -> str:
    onayli = {d["durum"] for d in degerlendirmeler if d["onay"] == "onayli"}
    if len(onayli) > 1:
        return INCELE  # onaylı kayıtlar çelişiyor
    if onayli:
        return onayli.pop()
    return BEKLIYOR if any(d["onay"] == "taslak" for d in degerlendirmeler) else YOK


def marka_durumlari(vt) -> dict[str, str]:
    gruplar: dict[str, list] = {r["ad"]: [] for r in vt.execute("SELECT ad FROM markalar")}
    for d in vt.execute("SELECT m.ad marka, d.durum, d.onay FROM degerlendirmeler d JOIN markalar m ON m.id=d.marka_id"):
        gruplar[d["marka"]].append(d)
    return {m: durum_hesapla(l) for m, l in gruplar.items()}


def urunler(vt) -> pd.DataFrame:
    df = pd.read_sql_query(
        "SELECT u.id,u.ad,m.ad marka,u.kategori,u.tur,u.renk,u.cinsiyet,u.kullanim "
        "FROM urunler u JOIN markalar m ON m.id=u.marka_id WHERE u.onay='onayli' ORDER BY u.ad", vt)
    df["durum"] = df["marka"].map(marka_durumlari(vt))
    return df


def iliskiler(vt, marka) -> list[dict]:
    return [dict(r) for r in vt.execute(
        "SELECT i.*, s.ad sirket FROM iliskiler i JOIN sirketler s ON s.id=i.sirket_id "
        "JOIN markalar m ON m.id=i.marka_id WHERE m.ad=? AND i.onay<>'ret' ORDER BY i.id", (marka,))]


def degerlendirmeler(vt, marka) -> list[dict]:
    """Kullanıcıya açık kayıtlar: yalnızca onaylılar."""
    return [dict(r) for r in vt.execute(
        "SELECT d.* FROM degerlendirmeler d JOIN markalar m ON m.id=d.marka_id "
        "WHERE m.ad=? AND d.onay='onayli'", (marka,))]


def ara(df: pd.DataFrame, sorgu="", kategori=None, marka=None, durum=None) -> pd.DataFrame:
    """Aranan her kelime ürün bilgilerinin içinde geçmelidir."""
    metin = (df["ad"] + " " + df["marka"] + " " + df["kategori"] + " " + df["tur"] + " " + df["renk"]
             + " " + df["cinsiyet"]).map(normalize)
    maske = pd.Series(True, index=df.index)
    for kelime in normalize(sorgu).split():
        maske &= metin.str.contains(kelime, regex=False)
    for sutun, secim in (("kategori", kategori), ("marka", marka), ("durum", durum)):
        if secim:
            maske &= df[sutun].isin(secim)
    return df[maske]


# ------------------------------------------------------------ 4. MUADİL BULMA
AGIRLIK = {"tur": 0.35, "kullanim": 0.15, "cinsiyet": 0.20, "renk": 0.10, "metin": 0.20}


def _metin(satir) -> str:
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
    metinler = [_metin(urun)] + [_metin(r) for _, r in aday.iterrows()]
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


def ortak_ana_sirket(vt, marka) -> str | None:
    """Marka, kampanya hedefi olan BAŞKA bir markayla aynı ana şirkete mi ait?"""
    r = vt.execute(
        "SELECT m2.ad, s.ad FROM iliskiler a JOIN markalar m ON m.id=a.marka_id "
        "JOIN iliskiler b ON b.sirket_id=a.sirket_id AND b.marka_id<>a.marka_id "
        "JOIN markalar m2 ON m2.id=b.marka_id JOIN sirketler s ON s.id=a.sirket_id "
        "WHERE m.ad=? AND a.iliski_turu='Ana şirket' AND b.iliski_turu='Ana şirket' "
        "AND a.onay='onayli' AND b.onay='onayli'", (marka,)).fetchall()
    durumlar = marka_durumlari(vt)
    for diger, sirket in r:
        if durumlar[diger] == HEDEF:
            return f"Ana şirketi ({sirket}), kampanya hedefi {diger} ile aynı."
    return None


def etiket_kaydet(vt, urun_id, oneri_id, uygun: bool) -> None:
    vt.execute("INSERT OR REPLACE INTO etiketler VALUES(?,?,?)", (int(urun_id), int(oneri_id), int(uygun)))
    vt.commit()


def precision_at_5(vt, df) -> tuple[float | None, int]:
    """Ekibin elle verdiği etiketlerden Precision@5. Yalnızca 5 önerisi de etiketli ürünler sayılır."""
    etiket = {(r[0], r[1]): r[2] for r in vt.execute("SELECT * FROM etiketler")}
    puanlar = []
    for uid in {k[0] for k in etiket}:
        if uid not in set(df["id"]):
            continue
        ids = muadil_bul(df, uid)["id"].tolist()
        if len(ids) == 5 and all((uid, i) in etiket for i in ids):
            puanlar.append(sum(etiket[(uid, i)] for i in ids) / 5)
    return (sum(puanlar) / len(puanlar) if puanlar else None), len(puanlar)


# -------------------------------------------------------------- 5. SORU-CEVAP
def soru_cevapla(vt, soru: str) -> tuple[str, list[str]]:
    """Yalnızca kayıtlardan cevap üretir (LLM kullanmaz). (cevap, kaynaklar) döndürür."""
    s = normalize(soru)
    if re.search(r"\b(?:(?:degistir|guncelle|onayla|ekle|kaldir)\w*|sil|yap)\b", s):
        return "Bu ekran yalnızca okur; kayıtları buradan değiştiremem.", []
    adlar = sorted((r["ad"] for r in vt.execute("SELECT ad FROM markalar")), key=len, reverse=True)
    marka = next((a for a in adlar if re.search(r"\b" + re.escape(normalize(a)) + r"\b", s)), None)
    if marka is None:
        return "Kayıtlarımda bu soruyla eşleşen bir marka yok, bu yüzden cevap veremiyorum.", []
    if "boykot" in s or "kampanya" in s or "hedef" in s:
        durum, kayit = marka_durumlari(vt)[marka], degerlendirmeler(vt, marka)
        cevap = f"{marka}: {durum}."
        if durum == YOK:
            cevap += " Bu, markanın kesin olarak boykot dışı olduğu anlamına gelmez."
        for k in kayit:
            cevap += f"\n\n{k['kampanya']} ({k['durum']}): {k['gerekce']}"
            if k["marka_yaniti"]:
                cevap += f"\n\nMarkanın açıklaması: {k['marka_yaniti']}"
        return cevap, [k["kaynak"] for k in kayit]
    kayit = iliskiler(vt, marka)
    if not kayit:
        return f"{marka} için şirket kaydı yok (Veri yok).", []
    satir = [f"{k['iliski_turu']}: {k['sirket']} ({k['aciklama']}; {k['kontrol_tarihi']} tarihli kayıt"
             + ("" if k["onay"] == "onayli" else ", henüz doğrulanmadı") + ")" for k in kayit]
    return f"{marka}\n\n" + "\n\n".join(satir), list(dict.fromkeys(k["kaynak"] for k in kayit))
