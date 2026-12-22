// Oturum bağlamı ve birçok sayfanın kullandığı küçük bileşenler.
import { createContext, useContext, useEffect, useState } from "react";
import { api, oturumAl, oturumKaydet } from "./api";

const OturumBaglami = createContext(null);

export function OturumSaglayici({ children }) {
  const [oturum, setOturum] = useState(oturumAl());

  useEffect(() => {
    // Süresi dolmuş oturumu temizle
    if (oturum) api("/ben").catch(() => { oturumKaydet(null); setOturum(null); });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  async function giris(kullaniciAdi, parola) {
    const o = await api("/giris", { yontem: "POST", govde: { kullanici_adi: kullaniciAdi, parola } });
    oturumKaydet(o);
    setOturum(o);
    return o;
  }
  function cikis() {
    oturumKaydet(null);
    setOturum(null);
  }
  return <OturumBaglami.Provider value={{ oturum, giris, cikis }}>{children}</OturumBaglami.Provider>;
}

export const useOturum = () => useContext(OturumBaglami);

// Sayfa için veri yükleme: { veri, hata, yukleniyor, yenile }
export function useVeri(yol, bagimliliklar = []) {
  const [durum, setDurum] = useState({ veri: null, hata: null, yukleniyor: true });
  const [sayac, setSayac] = useState(0);
  useEffect(() => {
    if (!yol) return;
    let iptal = false;
    setDurum((d) => ({ ...d, yukleniyor: true, hata: null }));
    api(yol)
      .then((veri) => !iptal && setDurum({ veri, hata: null, yukleniyor: false }))
      .catch((hata) => !iptal && setDurum({ veri: null, hata: hata.message, yukleniyor: false }));
    return () => { iptal = true; };
  }, [yol, sayac, ...bagimliliklar]); // eslint-disable-line react-hooks/exhaustive-deps
  return { ...durum, yenile: () => setSayac((s) => s + 1) };
}

export const DURUM_SINIFI = {
  "Kampanya hedefi": "kirmizi",
  "Kampanya sona erdi": "mavi",
  "İnceleme gerekli": "turuncu",
  "Onay bekliyor": "sari",
  "Kayıt bulunamadı": "gri",
};

export function DurumRozeti({ durum }) {
  return <span className={`rozet ${DURUM_SINIFI[durum] || "gri"}`}>{durum}</span>;
}

export function Yukleniyor() {
  return <p className="soluk" role="status">Yükleniyor…</p>;
}

export function Uyari({ tur = "bilgi", baslik, children }) {
  return (
    <div className={`uyari ${tur}`} role={tur === "hata" ? "alert" : undefined}>
      {baslik && <strong>{baslik}</strong>}
      <div>{children}</div>
    </div>
  );
}

export function SayfaBasligi({ baslik, aciklama }) {
  return (
    <header className="sayfa-basligi">
      <h1>{baslik}</h1>
      {aciklama && <p className="soluk">{aciklama}</p>}
    </header>
  );
}

export function Kaynak({ baglanti, tarih }) {
  if (!baglanti) return <span className="soluk">Kaynak yok</span>;
  return (
    <span className="kaynak">
      <a href={baglanti} target="_blank" rel="noreferrer">Kaynağı aç</a>
      {tarih && <span className="soluk"> · {tarih} tarihinde kontrol edildi</span>}
    </span>
  );
}

// Çoklu seçim için düğme grubu (kategori, durum filtreleri)
export function SecimGrubu({ etiket, secenekler, secili, degistir }) {
  return (
    <fieldset className="secim-grubu">
      <legend>{etiket}</legend>
      {secenekler.map((s) => {
        const acik = secili.includes(s);
        return (
          <button type="button" key={s} className={`cip ${acik ? "secili" : ""}`} aria-pressed={acik}
            onClick={() => degistir(acik ? secili.filter((x) => x !== s) : [...secili, s])}>
            {s}
          </button>
        );
      })}
    </fieldset>
  );
}
