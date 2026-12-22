#!/bin/bash
cd "$(dirname "$0")" || exit 1

# Python 3.11 veya üstü gerekir (macOS'teki hazır python3 çoğu zaman 3.9'dur).
PY=""
for aday in python3.13 python3.12 python3.11 python3; do
  if command -v "$aday" >/dev/null && "$aday" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    PY="$aday"; break
  fi
done
[ -n "$PY" ] || { echo "Python 3.11 veya üstü bulunamadı. python.org/downloads adresinden kurun."; exit 1; }

[ -x ortam/bin/python ] || "$PY" -m venv ortam || exit 1
echo "Gerekli paketler kuruluyor (ilk açılışta birkaç dakika sürebilir)..."
ortam/bin/python -m pip install -q --upgrade pip
ortam/bin/python -m pip install -q -r requirements.txt || exit 1
ortam/bin/python -m streamlit run app.py "$@"
