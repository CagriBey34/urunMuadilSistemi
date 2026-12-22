"""Parola özeti ve oturum anahtarı (token). Yalnızca Python'un kendi kütüphaneleri kullanılır."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time

GIZLI = os.getenv("OTURUM_ANAHTARI", "gelistirme-anahtari-degistirin").encode()
SURE = 8 * 3600  # oturum 8 saat geçerli


def parola_ozeti(parola: str) -> str:
    tuz = secrets.token_hex(16)
    ozet = hashlib.pbkdf2_hmac("sha256", parola.encode(), tuz.encode(), 200_000).hex()
    return f"{tuz}${ozet}"


def parola_dogru(parola: str, kayitli: str) -> bool:
    tuz, ozet = kayitli.split("$", 1)
    yeni = hashlib.pbkdf2_hmac("sha256", parola.encode(), tuz.encode(), 200_000).hex()
    return hmac.compare_digest(yeni, ozet)


def _b64(veri: bytes) -> str:
    return base64.urlsafe_b64encode(veri).decode().rstrip("=")


def anahtar_uret(kullanici: dict) -> str:
    govde = _b64(json.dumps({"id": kullanici["id"], "ad": kullanici["ad"], "rol": kullanici["rol"],
                             "bitis": int(time.time()) + SURE}).encode())
    imza = _b64(hmac.new(GIZLI, govde.encode(), hashlib.sha256).digest())
    return f"{govde}.{imza}"


def anahtar_coz(anahtar: str) -> dict | None:
    try:
        govde, imza = anahtar.split(".", 1)
        beklenen = _b64(hmac.new(GIZLI, govde.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(imza, beklenen):
            return None
        veri = json.loads(base64.urlsafe_b64decode(govde + "=" * (-len(govde) % 4)))
        return veri if veri["bitis"] > time.time() else None
    except (ValueError, KeyError, json.JSONDecodeError):
        return None
