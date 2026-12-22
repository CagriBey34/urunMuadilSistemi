#!/bin/bash
# Sitede yapılan onayları, eklenen kayıtları ve etiketleri veri/ klasöründeki CSV dosyalarına yazar.
# Böylece GitHub'a gönderildiğinde başkaları da aynı veriyi görür.
cd "$(dirname "$0")" || exit 1
docker compose exec backend python -m app.disa_aktar
