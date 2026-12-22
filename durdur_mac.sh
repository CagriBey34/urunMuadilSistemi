#!/bin/bash
# Sistemi durdurur. Veritabanı silinmez, bir sonraki açılışta kaldığı yerden devam eder.
cd "$(dirname "$0")" || exit 1
docker compose down
