# Ürün Muadil Sistemi

Ayakkabı, tişört ve pantolonlar için iki şey yapan bir web uygulaması:

1. Ürünün markasının hangi şirkete ait olduğunu (ana şirket, üretici, iş ortağı, büyük ortak) ve boykot kampanyalarındaki durumunu **kaynağıyla ve kontrol tarihiyle** gösterir.
2. Başka markalardan **benzer ürünler (muadiller)** önerir ve her öneri için bir benzerlik yüzdesi verir.

Kampanya ve şirket bilgileri önce taslak olarak girilir. Bir yönetici kaynağı kontrol edip onaylamadan ziyaretçiye "doğrulandı" olarak gösterilmez. Soru-cevap bölümü yapay zekâ kullanmaz; cevaplar yalnızca veritabanındaki onaylı kayıtlardan üretilir.

## Teknolojiler

| Katman | Teknoloji |
|---|---|
| Arayüz | React 19 + Vite, grafikler için Recharts |
| Arka uç | Python 3.12, FastAPI |
| Veritabanı | MySQL 8.4 |
| Veri işleme | pandas, scikit-learn (TF-IDF + kosinüs benzerliği) |
| Çalıştırma | Docker Compose (üç kapsayıcı: db, backend, frontend) |

## Kurulum ve çalıştırma

**Gereken tek program:** [Docker Desktop](https://www.docker.com/products/docker-desktop). Kurduktan sonra uygulamayı açın ve hazır olmasını bekleyin. Python, Node.js veya MySQL kurmanız gerekmez.

1. Bu sayfada **Code → Download ZIP** ile projeyi indirip bir klasöre açın (ya da `git clone` ile indirin).
2. Sistemi başlatın:
   - **Windows:** `baslat_windows.bat` dosyasına çift tıklayın.
   - **Mac:** Terminal'i açın, `bash ` yazın (sonunda bir boşlukla), `baslat_mac.sh` dosyasını Terminal penceresine sürükleyip Enter'a basın.
   - **Elle:** Proje klasöründe `docker compose up --build -d`
3. Tarayıcı kendiliğinden açılır. Açılmazsa [http://localhost:8642](http://localhost:8642) adresine gidin.

İlk açılışta Docker gerekli dosyaları indirdiği için 3-5 dakika sürebilir. Sonraki açılışlar hızlıdır. Veritabanı ilk açılışta `veri/` klasöründeki CSV dosyalarından otomatik kurulur.

**Durdurmak:** Docker Desktop'ta `urun-muadil` satırındaki durdur düğmesine basın ya da proje klasöründe `docker compose down` yazın. Veritabanı silinmez.

**Sıfırdan kurmak:** `docker compose down -v` ve ardından yeniden başlatın. Veritabanı CSV dosyalarından yeniden oluşturulur.

**8642 numaralı kapı doluysa** başka bir kapı seçebilirsiniz: `SITE_PORTU=9000 docker compose up --build -d` → http://localhost:9000

## Demo hesapları

Sağ üstteki **Ekip girişi** ile giriş yapılır. Ziyaretçiler giriş yapmadan arama, ürün detayı, muadil, karşılaştırma, soru-cevap ve istatistik sayfalarını kullanabilir.

| Kullanıcı adı | Parola | Rol | Görebildiği ek sayfalar |
|---|---|---|---|
| `yonetici` | `yonetici123` | Yönetici | Veri girişi, Yönetim (onay / geri gönder / reddet), Öneri kalitesi |
| `veri` | `veri123` | Veri girişi sorumlusu | Veri girişi, Öneri kalitesi |
| `kullanici` | `kullanici123` | Normal kullanıcı | Yok (yetki testleri için) |

## Sayfalar

| Sayfa | Ne yapar |
|---|---|
| **Ana sayfa** | Sitenin ne işe yaradığını anlatır; arama kutusu buradadır. |
| **Ürün ara** | Ad, marka, renk veya türe göre arama; kategori, marka ve değerlendirme durumuna göre süzme. |
| **Ürün detayı** | Şirket bağlantıları (4 tür), boykot kayıtları, kaynaklar ve "Muadilleri göster". |
| **Markalar** | Bütün markaların durumu tek tabloda. |
| **Karşılaştır** | İki ürünü yan yana gösterir. |
| **Soru sor** | "Lee hangi şirkete ait?" gibi soruları yalnızca onaylı kayıtlardan cevaplar. |
| **İstatistik** | Değerlendirme durumu, tür ve markaya göre grafikler. |
| **Veri girişi** | Ürün, şirket ilişkisi, değerlendirme ve CSV ile toplu ürün ekleme; geri gönderilen kayıtları düzeltme. |
| **Yönetim** | Bekleyen kayıtları kaynağıyla inceleme, onaylama, geri gönderme, reddetme; işlem geçmişi. |
| **Öneri kalitesi** | Muadil önerilerini uygun / uygun değil diye işaretleme ve Precision@5 hesabı. |

## Testler

Test belgesindeki senaryolar (TC-01 … TC-25) ayrı bir test veritabanında (`muadil_test`) çalışır, gerçek veriye dokunmaz.

```bash
bash testleri_calistir_mac.sh          # Windows: testleri_calistir_windows.bat
# ya da: docker compose --profile test run --rm --build test
```

## Sitede yapılan değişiklikleri kaydetmek

Sitede yapılan onaylar, eklenen kayıtlar ve işaretlemeler MySQL veritabanında tutulur. Bunları `veri/` klasöründeki CSV dosyalarına yazmak için (örneğin GitHub'a göndermeden önce):

```bash
bash verileri_kaydet_mac.sh            # Windows: verileri_kaydet_windows.bat
```

## Dosyalar

| Dosya / klasör | İçerik |
|---|---|
| `docker-compose.yml` | Üç kapsayıcının tanımı |
| `backend/app/veritabani.py` | MySQL bağlantısı ve tablo tanımları |
| `backend/app/temizleme.py` | Ham verinin temizlenmesi, CSV kontrolü |
| `backend/app/servis.py` | Arama, durum hesabı, muadil bulma, soru-cevap, onay akışı |
| `backend/app/main.py` | API uç noktaları |
| `backend/app/guvenlik.py` | Parola özeti ve oturum anahtarı |
| `backend/app/kurulum.py` | İlk açılışta veritabanını CSV'lerden kurar |
| `backend/app/disa_aktar.py` | Veritabanındaki kayıtları CSV'lere yazar |
| `backend/tests/` | Test senaryoları |
| `frontend/src/` | React arayüzü (sayfalar `sayfalar/` klasöründe) |
| `veri/` | Ham ürünler, marka-şirket kayıtları, kampanya kayıtları ve etiketler |
| `db/init.sql` | Test veritabanını oluşturur |

## Veri kaynağı

Ürünler, Kaggle'daki *Fashion Product Images* veri setinin (P. Aggarwal; Hugging Face `nreimers/fashion-dataset` kopyası) bir bölümünden alınmıştır. Ürünler 2010'ların bir kataloğuna aittir; bugün satışta olmayabilir. Marka-şirket ve kampanya kayıtları, her biri kaynak bağlantısı ve kontrol tarihiyle elle girilmiştir.
