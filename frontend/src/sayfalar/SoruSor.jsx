import { useState } from "react";
import { api } from "../api";
import { SayfaBasligi, Uyari } from "../ortak";

const ORNEKLER = ["Lee hangi şirkete ait?", "Reebok boykot kampanyasında mı?", "Kampanya hedefi olan markalar hangileri?",
  "Adidas hangi şirkete ait?"];

export default function SoruSor() {
  const [soru, setSoru] = useState("");
  const [cevap, setCevap] = useState(null);
  const [hata, setHata] = useState(null);
  const [bekle, setBekle] = useState(false);

  async function sor(metin = soru) {
    if (!metin.trim()) return;
    setSoru(metin);
    setBekle(true);
    setHata(null);
    try {
      setCevap(await api("/soru", { yontem: "POST", govde: { soru: metin } }));
    } catch (h) {
      setHata(h.message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <>
      <SayfaBasligi baslik="Soru sor"
        aciklama="Bir marka hakkında soru yazın. Cevap yalnızca veritabanındaki kayıtlardan kurulur ve kaynağı gösterilir; bu bölüm kayıtları değiştiremez." />
      <form className="kart" onSubmit={(e) => { e.preventDefault(); sor(); }}>
        <div className="alan">
          <label htmlFor="soru">Sorunuz</label>
          <input id="soru" value={soru} onChange={(e) => setSoru(e.target.value)} placeholder="Örnek: Lee hangi şirkete ait?" />
        </div>
        <div className="dugmeler">
          <button type="submit" disabled={bekle || !soru.trim()}>Sor</button>
        </div>
        <p className="soluk" style={{ marginBottom: "0.3rem" }}>Örnek sorular:</p>
        <div>
          {ORNEKLER.map((o) => <button type="button" key={o} className="cip" onClick={() => sor(o)}>{o}</button>)}
        </div>
      </form>
      {hata && <Uyari tur="hata">{hata}</Uyari>}
      {cevap && (
        <div className="kart" style={{ marginTop: "1rem" }} aria-live="polite">
          <h2 style={{ marginTop: 0 }}>Cevap</h2>
          <p className="cevap">{cevap.cevap}</p>
          {cevap.kaynaklar.length > 0 && (
            <>
              <h3>Kaynaklar</h3>
              <ul>{cevap.kaynaklar.map((k) => <li key={k}><a href={k} target="_blank" rel="noreferrer">{k}</a></li>)}</ul>
            </>
          )}
        </div>
      )}
    </>
  );
}
