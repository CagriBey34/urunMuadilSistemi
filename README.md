# Ürün Muadil Sistemi

Ayakkabı, tişört ve pantolonlar için iki şey yapan bir web uygulaması:

1. Ürünün markasının boykot kampanyalarındaki durumunu ve hangi şirkete ait olduğunu **kaynağıyla birlikte** gösterir.
2. Başka markalardan **benzer ürünler (muadiller)** önerir ve her öneri için bir benzerlik yüzdesi verir.

Kampanya ve şirket bilgileri önce taslak olarak girilir. Bir yönetici kaynağı kontrol edip onaylamadan ziyaretçiye gösterilmez.

## Kurulum ve çalıştırma

**Gerekenler:** Python 3.11 veya üstü ([python.org/downloads](https://www.python.org/downloads/)) ve ilk açılışta internet bağlantısı.

1. Bu sayfada **Code → Download ZIP** ile projeyi indirip bir klasöre açın (ya da `git clone` ile indirin).
2. Uygulamayı başlatın:
   - **Windows:** `baslat_windows.bat` dosyasına çift tıklayın.
     Python'u kurarken **"Add python.exe to PATH"** kutusunu işaretlemiş olmanız gerekir.
   - **Mac:** Terminal'i açın, `bash ` yazın (sonunda bir boşlukla), `baslat_mac.sh` dosyasını Terminal penceresine sürükleyip Enter'a basın.
3. Tarayıcı kendiliğinden açılır. Açılmazsa [http://localhost:8501](http://localhost:8501) adresine gidin.

İlk açılışta gerekli paketler kurulduğu için birkaç dakika sürebilir. Sonraki açılışlar hızlıdır. Terminal bir e-posta adresi sorarsa boş bırakıp Enter'a basın.

**Elle kurmak isterseniz:**

```bash
python3 -m venv ortam
ortam/bin/python -m pip install -r requirements.txt      # Windows: ortam\Scripts\python ...
ortam/bin/python -m streamlit run app.py
```

## Kullanım

| Sayfa | Ne yapar |
|---|---|
| **Ana sayfa** | Sitenin ne işe yaradığını anlatır; arama kutusu buradadır. |
| **Muadil bul** | Ürünü arayın, listeden tıklayın: durumu, şirket bilgisi, kaynaklar ve 5 benzer ürün. |
| **Karşılaştır** | İki ürünü yan yana gösterir. |
| **Soru sor** | "Lee hangi şirkete ait?" gibi soruları yalnızca kayıtlardan cevaplar. |
| **İstatistik** | Ürün ve markaların dağılımı. |

Ekip sayfaları (Veri girişi, Öneri kalitesi, Yönetim), sol kenar çubuğundaki **Ekip girişi** bölümünden rol seçilince menüde görünür. Demo sürümünde şifreli giriş yoktur.

## Testler

```bash
ortam/bin/python -m pytest -v        # Windows: ortam\Scripts\python -m pytest -v
```

## Dosyalar

| Dosya | İçerik |
|---|---|
| `cekirdek.py` | Temizleme, veritabanı, arama, muadil bulma, soru-cevap |
| `app.py` | Giriş noktası ve menü |
| `app_pages/` | Her sayfanın ekranı |
| `ortak.py` | Sayfaların ortak kullandığı durum rozetleri ve açıklamaları |
| `muadil.db` | SQLite veritabanı. Silinirse ilk açılışta `veri/` klasöründeki CSV'lerden yeniden kurulur (bu durumda onaylar ve etiketler de silinir). |
| `veri/` | Ham ürünler, marka-şirket kayıtları ve kampanya kayıtları (kaynaklarıyla) |
| `testler/test_proje.py` | Otomatik testler |

## Veri kaynağı

Fashion Product Images (Kaggle, P. Aggarwal), Hugging Face'teki `nreimers/fashion-dataset` kopyasının ilk 500 satırından ayakkabı, tişört ve pantolonlar. Ürünler 2010'ların kataloğundandır; bugün satışta olmayabilir.
