import { useState } from "react";
import { Link } from "react-router-dom";
import { DurumRozeti, SayfaBasligi, SecimGrubu, Uyari, Yukleniyor, useVeri } from "../ortak";

const kucult = (s) => s.toLocaleLowerCase("tr");

export default function Markalar() {
  const { veri, hata, yukleniyor } = useVeri("/markalar");
  const secenek = useVeri("/secenekler").veri;
  const [ara, setAra] = useState("");
  const [secim, setSecim] = useState([]);

  const liste = (veri?.markalar || []).filter((m) =>
    (!ara || kucult(m.marka).includes(kucult(ara))) && (!secim.length || secim.includes(m.durum)));
  const sayilar = (veri?.markalar || []).reduce((s, m) => ({ ...s, [m.durum]: (s[m.durum] || 0) + 1 }), {});

  return (
    <>
      <SayfaBasligi baslik="Markalar" aciklama="Sistemdeki her markanın kampanya durumu ve hangi şirkete ait olduğu. Yalnızca ekibin kaynağını kontrol edip onayladığı kayıtlar sayılır." />
      {yukleniyor && <Yukleniyor />}
      {hata && <Uyari tur="hata">{hata}</Uyari>}
      {veri && secenek && (
        <>
          <div className="izgara dar">
            {secenek.durumlar.map((d) => (
              <div className="kart" key={d} title={secenek.durum_aciklama[d]}>
                <div className="sayi">{sayilar[d] || 0}</div>
                <DurumRozeti durum={d} />
              </div>
            ))}
          </div>
          <div className="kart" style={{ marginTop: "1rem" }}>
            <div className="alan">
              <label htmlFor="marka-ara">Marka ara</label>
              <input id="marka-ara" value={ara} onChange={(e) => setAra(e.target.value)} placeholder="Örnek: Nike" />
            </div>
            <SecimGrubu etiket="Duruma göre süz" secenekler={secenek.durumlar} secili={secim} degistir={setSecim} />
          </div>
          {liste.length === 0 ? <Uyari>Bu aramaya uyan marka yok.</Uyari> : (
            <div className="tablo-kap" style={{ marginTop: "1rem" }}>
              <table>
                <thead><tr><th>Marka</th><th>Durum</th><th>Ürün</th><th>Şirket</th><th>Kampanya</th><th>Uyarı</th></tr></thead>
                <tbody>
                  {liste.map((m) => (
                    <tr key={m.marka}>
                      <td><Link to={`/ara?marka=${encodeURIComponent(m.marka)}`}>{m.marka}</Link></td>
                      <td><DurumRozeti durum={m.durum} /></td>
                      <td>{m.urun_sayisi}</td>
                      <td>{m.sirket || <span className="soluk">Veri yok</span>}</td>
                      <td>{m.kampanya || "–"}</td>
                      <td>{m.uyari || ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <Uyari baslik="“Kayıt bulunamadı” ne demek?">{secenek.durum_aciklama["Kayıt bulunamadı"]}</Uyari>
        </>
      )}
    </>
  );
}
