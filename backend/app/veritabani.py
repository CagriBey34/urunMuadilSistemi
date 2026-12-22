"""MySQL bağlantısı ve tablo yapısı."""
from __future__ import annotations

import os
import time
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

AYAR = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "muadil"),
    "password": os.getenv("DB_PASSWORD", "muadil"),
    "database": os.getenv("DB_NAME", "muadil"),
}

# Plandaki tablolar: ürünler, kategoriler, markalar, şirketler, şirket bağlantıları,
# boykot kaynakları ve değerlendirmeler. Ek olarak hesaplar, işlem kayıtları, veri aktarımları.
SEMA = [
    """CREATE TABLE IF NOT EXISTS kategoriler(
        id INT AUTO_INCREMENT PRIMARY KEY,
        ad VARCHAR(100) NOT NULL UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS markalar(
        id INT AUTO_INCREMENT PRIMARY KEY,
        ad VARCHAR(150) NOT NULL UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS sirketler(
        id INT AUTO_INCREMENT PRIMARY KEY,
        ad VARCHAR(200) NOT NULL UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS kullanicilar(
        id INT AUTO_INCREMENT PRIMARY KEY,
        kullanici_adi VARCHAR(50) NOT NULL UNIQUE,
        ad VARCHAR(100) NOT NULL,
        rol ENUM('kullanici','veri','yonetici') NOT NULL,
        parola_ozeti VARCHAR(200) NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS veri_aktarimlari(
        id INT AUTO_INCREMENT PRIMARY KEY,
        kaynak VARCHAR(300) NOT NULL,
        lisans VARCHAR(300),
        dosya_adi VARCHAR(200),
        aktaran VARCHAR(100),
        aktarim_zamani DATETIME NOT NULL,
        eklenen INT NOT NULL DEFAULT 0,
        hatali INT NOT NULL DEFAULT 0)""",
    """CREATE TABLE IF NOT EXISTS urunler(
        id INT PRIMARY KEY,
        ad VARCHAR(300) NOT NULL,
        marka_id INT NOT NULL,
        kategori_id INT NOT NULL,
        tur VARCHAR(100) NOT NULL,
        renk VARCHAR(50),
        cinsiyet VARCHAR(30),
        kullanim VARCHAR(50),
        onay VARCHAR(20) NOT NULL DEFAULT 'taslak',
        aktarim_id INT,
        ekleyen VARCHAR(100),
        onaylayan VARCHAR(100),
        onay_zamani DATETIME,
        geri_notu TEXT,
        UNIQUE KEY tekrar (ad(200), renk, tur),
        FOREIGN KEY (marka_id) REFERENCES markalar(id),
        FOREIGN KEY (kategori_id) REFERENCES kategoriler(id),
        FOREIGN KEY (aktarim_id) REFERENCES veri_aktarimlari(id))""",
    """CREATE TABLE IF NOT EXISTS sirket_iliskileri(
        id INT AUTO_INCREMENT PRIMARY KEY,
        marka_id INT NOT NULL,
        sirket_id INT NOT NULL,
        iliski_turu ENUM('Ana şirket','Üretici','İş ortağı','Büyük ortak') NOT NULL,
        aciklama TEXT,
        kaynak VARCHAR(500) NOT NULL,
        kontrol_tarihi DATE NOT NULL,
        onay VARCHAR(20) NOT NULL DEFAULT 'taslak',
        ekleyen VARCHAR(100),
        onaylayan VARCHAR(100),
        onay_zamani DATETIME,
        geri_notu TEXT,
        UNIQUE KEY tekrar (marka_id, sirket_id, iliski_turu),
        FOREIGN KEY (marka_id) REFERENCES markalar(id),
        FOREIGN KEY (sirket_id) REFERENCES sirketler(id))""",
    """CREATE TABLE IF NOT EXISTS boykot_kaynaklari(
        id INT AUTO_INCREMENT PRIMARY KEY,
        kampanya VARCHAR(200) NOT NULL,
        baglanti VARCHAR(500),
        UNIQUE KEY tekrar (kampanya, baglanti(300)))""",
    """CREATE TABLE IF NOT EXISTS degerlendirmeler(
        id INT AUTO_INCREMENT PRIMARY KEY,
        marka_id INT NOT NULL,
        kaynak_id INT NOT NULL,
        durum ENUM('Kampanya hedefi','Kampanya sona erdi') NOT NULL,
        gerekce TEXT,
        marka_yaniti TEXT,
        kontrol_tarihi DATE,
        onay VARCHAR(20) NOT NULL DEFAULT 'taslak',
        ekleyen VARCHAR(100),
        onaylayan VARCHAR(100),
        onay_zamani DATETIME,
        geri_notu TEXT,
        UNIQUE KEY tekrar (marka_id, kaynak_id, durum),
        FOREIGN KEY (marka_id) REFERENCES markalar(id),
        FOREIGN KEY (kaynak_id) REFERENCES boykot_kaynaklari(id))""",
    """CREATE TABLE IF NOT EXISTS islem_kayitlari(
        id INT AUTO_INCREMENT PRIMARY KEY,
        tablo VARCHAR(50) NOT NULL,
        kayit_id INT NOT NULL,
        islem ENUM('onay','ret','geri_gonderme') NOT NULL,
        kisi VARCHAR(100) NOT NULL,
        aciklama TEXT,
        zaman DATETIME NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS etiketler(
        urun_id INT NOT NULL,
        oneri_id INT NOT NULL,
        uygun TINYINT(1) NOT NULL,
        PRIMARY KEY (urun_id, oneri_id))""",
]
TABLOLAR = ["etiketler", "islem_kayitlari", "degerlendirmeler", "boykot_kaynaklari", "sirket_iliskileri",
            "urunler", "veri_aktarimlari", "kullanicilar", "sirketler", "markalar", "kategoriler"]


def baglan(veritabani: str | None = None, deneme: int = 60) -> pymysql.connections.Connection:
    """Veritabanı hazır olana kadar bekler (Docker'da MySQL birkaç saniye geç açılır)."""
    ayar = {**AYAR, "database": veritabani or AYAR["database"]}
    for i in range(deneme):
        try:
            return pymysql.connect(**ayar, charset="utf8mb4", cursorclass=DictCursor, autocommit=False)
        except pymysql.err.OperationalError:
            if i == deneme - 1:
                raise
            time.sleep(2)
    raise RuntimeError("Veritabanına bağlanılamadı")


@contextmanager
def baglanti(veritabani: str | None = None):
    vt = baglan(veritabani)
    try:
        yield vt
    finally:
        vt.close()


def sorgu(vt, sql: str, parametre=()) -> list[dict]:
    with vt.cursor() as k:
        k.execute(sql, parametre)
        return list(k.fetchall())


def tek(vt, sql: str, parametre=()) -> dict | None:
    satirlar = sorgu(vt, sql, parametre)
    return satirlar[0] if satirlar else None


def calistir(vt, sql: str, parametre=()) -> int:
    """INSERT/UPDATE çalıştırır, eklenen satırın numarasını döndürür."""
    with vt.cursor() as k:
        k.execute(sql, parametre)
        return k.lastrowid


def tablolari_olustur(vt) -> None:
    for s in SEMA:
        calistir(vt, s)
    vt.commit()


def tablolari_sil(vt) -> None:
    calistir(vt, "SET FOREIGN_KEY_CHECKS=0")
    for t in TABLOLAR:
        calistir(vt, f"DROP TABLE IF EXISTS {t}")
    calistir(vt, "SET FOREIGN_KEY_CHECKS=1")
    vt.commit()
