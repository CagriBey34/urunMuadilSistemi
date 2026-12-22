import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { SayfaBasligi, Uyari, useOturum } from "../ortak";

const HESAPLAR = [
  ["yonetici", "yonetici123", "Yönetici: kayıtları onaylar, reddeder veya geri gönderir."],
  ["veri", "veri123", "Veri girişi: ürün, şirket ilişkisi, değerlendirme ve CSV ekler."],
  ["kullanici", "kullanici123", "Kullanıcı: siteyi gezer; onay yetkisi yoktur."],
];

export default function Giris() {
  const { oturum, giris, cikis } = useOturum();
  const [ka, setKa] = useState("");
  const [parola, setParola] = useState("");
  const [hata, setHata] = useState(null);
  const git = useNavigate();

  async function gonder(e) {
    e.preventDefault();
    setHata(null);
    try {
      const o = await giris(ka, parola);
      git(o.rol === "yonetici" ? "/yonetim" : o.rol === "veri" ? "/veri-girisi" : "/");
    } catch (h) {
      setHata(h.message);
    }
  }

  if (oturum) {
    return (
      <>
        <SayfaBasligi baslik="Ekip girişi" />
        <Uyari tur="basari">{oturum.ad} olarak giriş yaptınız.</Uyari>
        <button type="button" className="ikincil" onClick={cikis}>Çıkış yap</button>
      </>
    );
  }
  return (
    <>
      <SayfaBasligi baslik="Ekip girişi" aciklama="Siteyi gezmek için giriş gerekmez. Veri girişi ve onay işlemleri için hesabınızla giriş yapın." />
      <div className="iki-sutun">
        <form className="kart" onSubmit={gonder}>
          <div className="alan">
            <label htmlFor="ka">Kullanıcı adı</label>
            <input id="ka" autoComplete="username" value={ka} onChange={(e) => setKa(e.target.value)} />
          </div>
          <div className="alan">
            <label htmlFor="parola">Parola</label>
            <input id="parola" type="password" autoComplete="current-password" value={parola}
              onChange={(e) => setParola(e.target.value)} />
          </div>
          {hata && <Uyari tur="hata">{hata}</Uyari>}
          <button type="submit" disabled={!ka || !parola}>Giriş yap</button>
        </form>
        <div className="kart">
          <h2 style={{ marginTop: 0 }}>Deneme hesapları</h2>
          <p className="soluk">Proje değerlendirmesi için hazırlanmış hesaplar:</p>
          <table>
            <thead><tr><th>Kullanıcı adı</th><th>Parola</th><th>Yetki</th></tr></thead>
            <tbody>
              {HESAPLAR.map(([k, p, a]) => (
                <tr key={k}>
                  <td><button type="button" className="cip" onClick={() => { setKa(k); setParola(p); }}>{k}</button></td>
                  <td><code>{p}</code></td>
                  <td>{a}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="soluk">Kullanıcı adına tıklayınca bilgiler forma yazılır. <Link to="/">Ana sayfaya dön</Link></p>
        </div>
      </div>
    </>
  );
}
