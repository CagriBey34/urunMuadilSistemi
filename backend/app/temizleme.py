"""Ham ürün verisinin temizlenmesi ve CSV satırlarının kontrolü."""
from __future__ import annotations

import re

import pandas as pd

TURLER = {  # veri setindeki tür -> (kategori, Türkçe tür)
    "Casual Shoes": ("Ayakkabı", "Günlük ayakkabı"),
    "Sports Shoes": ("Ayakkabı", "Spor ayakkabı"),
    "Formal Shoes": ("Ayakkabı", "Klasik ayakkabı"),
    "Tshirts": ("Tişört", "Tişört"),
    "Jeans": ("Pantolon", "Kot pantolon"),
    "Trousers": ("Pantolon", "Kumaş pantolon"),
    "Track Pants": ("Pantolon", "Eşofman altı"),
}
KATEGORILER = ["Ayakkabı", "Tişört", "Pantolon"]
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
_SORT = re.compile(r"\bshorts?\b", re.I)
ZORUNLU = ["id", "gender", "articleType", "baseColour", "usage", "productDisplayName"]


def normalize(metin) -> str:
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


def _donustur(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "id": df["id"].astype(int),
        "ad": df["productDisplayName"].str.strip(),
        "marka": df["productDisplayName"].map(marka_bul),
        "kategori": df["articleType"].map(lambda t: TURLER[t][0]),
        "tur": df["articleType"].map(lambda t: TURLER[t][1]),
        "renk": df["baseColour"].map(lambda r: RENKLER.get(r, r)),
        "cinsiyet": df["gender"].map(CINSIYET),
        "kullanim": df["usage"].map(lambda k: KULLANIM.get(k, k)),
    }).reset_index(drop=True)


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
    df = df[~df["productDisplayName"].str.contains(_SORT)]
    rapor["Yanlış etiket (pantolon yazan şort)"] = n - len(df)

    n = len(df)
    df = df.drop_duplicates(subset=["productDisplayName", "baseColour", "articleType"])
    rapor["Tekrar eden ürün"] = n - len(df)

    sonuc = _donustur(df)
    rapor["Temiz satır"] = len(sonuc)
    return sonuc, rapor


def csv_kontrol(ham: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Yüklenen CSV'yi satır satır kontrol eder. (geçerli ürünler, hatalı satırlar) döndürür.
    Satır numarası, başlık satırı 1 sayılarak verilir (Excel'deki satır numarası)."""
    eksik_sutun = [s for s in ZORUNLU if s not in ham.columns]
    if eksik_sutun:
        raise ValueError("Dosyada şu sütunlar yok: " + ", ".join(eksik_sutun))
    hatalar, gecerli, gorulen, satir_nolari = [], [], set(), []
    for i, satir in ham.iterrows():
        no = int(i) + 2
        bos = [s for s in ZORUNLU if pd.isna(satir[s]) or not str(satir[s]).strip()]
        if bos:
            hatalar.append({"satir": no, "neden": "Boş alan: " + ", ".join(bos)})
            continue
        if satir["articleType"] not in TURLER:
            hatalar.append({"satir": no, "neden": f"Kapsam dışı tür: {satir['articleType']}"})
            continue
        if satir["gender"] not in CINSIYET or _COCUK.search(str(satir["productDisplayName"])):
            hatalar.append({"satir": no, "neden": "Çocuk ürünü veya geçersiz cinsiyet"})
            continue
        if _SORT.search(str(satir["productDisplayName"])):
            hatalar.append({"satir": no, "neden": "Yanlış etiket: adında 'short' geçiyor"})
            continue
        try:
            uid = int(satir["id"])
        except (TypeError, ValueError):
            hatalar.append({"satir": no, "neden": f"Geçersiz ürün numarası: {satir['id']}"})
            continue
        anahtar = (normalize(satir["productDisplayName"]), satir["baseColour"], satir["articleType"])
        if uid in {g[0] for g in gorulen} or anahtar in {g[1] for g in gorulen}:
            hatalar.append({"satir": no, "neden": "Mükerrer satır (dosyada daha önce geçiyor)"})
            continue
        gorulen.add((uid, anahtar))
        gecerli.append(satir)
        satir_nolari.append(no)
    if not gecerli:
        return pd.DataFrame(columns=["id", "ad", "marka", "kategori", "tur", "renk", "cinsiyet", "kullanim",
                                     "satir"]), hatalar
    df = _donustur(pd.DataFrame(gecerli))
    df["satir"] = satir_nolari
    return df, hatalar
