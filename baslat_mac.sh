#!/bin/bash
# Ürün Muadil Sistemi'ni Docker ile başlatır ve tarayıcıda açar.
cd "$(dirname "$0")" || exit 1
ADRES="http://localhost:${SITE_PORTU:-8642}"

if ! command -v docker >/dev/null; then
  echo "Docker bulunamadı. Docker Desktop'ı kurun: https://www.docker.com/products/docker-desktop"
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "Docker çalışmıyor. Docker Desktop uygulamasını açın, simgesi hazır olunca bu dosyayı tekrar çalıştırın."
  exit 1
fi

echo "Sistem başlatılıyor. İlk açılışta indirme ve kurulum 3-5 dakika sürebilir..."
docker compose up --build -d || exit 1

echo "Site hazırlanıyor..."
for i in $(seq 1 90); do
  if curl -fs "$ADRES/api/ozet" >/dev/null 2>&1; then
    echo "Hazır: $ADRES"
    open "$ADRES"
    echo "Kapatmak için: Docker Desktop'ta urun-muadil satırındaki durdur düğmesine basın ya da docker compose down yazın."
    exit 0
  fi
  sleep 2
done
echo "Site 3 dakikada açılmadı. Ayrıntı için: docker compose logs backend"
exit 1
