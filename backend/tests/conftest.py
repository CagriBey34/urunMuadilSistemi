"""Testler ayrı bir MySQL test veritabanında (muadil_test) çalışır; her test temiz kurulumla başlar.
Test belgesindeki gibi kayıtlar başlangıçta taslaktır; testler gerektiğinde onaylar."""
import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DB_NAME", "muadil_test")

from app import servis  # noqa: E402
from app.kurulum import kur  # noqa: E402
from app.main import app  # noqa: E402
from app.veritabani import baglan, tablolari_sil  # noqa: E402

assert os.environ["DB_NAME"].endswith("_test"), "Testler yalnızca test veritabanında çalıştırılmalı"


@pytest.fixture
def vt():
    b = baglan()
    tablolari_sil(b)
    kur(b, onaylari_uygula=False)
    yield b
    b.close()


@pytest.fixture
def istemci(vt):
    return TestClient(app)


def giris(istemci, kullanici_adi, parola):
    r = istemci.post("/api/giris", json={"kullanici_adi": kullanici_adi, "parola": parola})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['anahtar']}"}


@pytest.fixture
def yonetici(istemci):
    return giris(istemci, "yonetici", "yonetici123")


@pytest.fixture
def veri_girisi(istemci):
    return giris(istemci, "veri", "veri123")


@pytest.fixture
def normal_kullanici(istemci):
    return giris(istemci, "kullanici", "kullanici123")


YONETICI = {"id": 1, "ad": "Test yöneticisi", "rol": "yonetici"}


def hepsini_onayla(vt):
    for k in servis.kayitlar(vt, "taslak"):
        if k["tablo"] != "urunler":
            servis.karar_ver(vt, k["tablo"], k["id"], YONETICI, "onay")
