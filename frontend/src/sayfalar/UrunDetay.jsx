import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, sorguMetni } from "../api";
import { DurumRozeti, Kaynak, Uyari, Yukleniyor, useVeri } from "../ortak";

function SirketBaglantilari({ gruplar }) {
  return (
    <div className="kart">
      <h2 style={{ marginTop: 0 }}>Şirket bağlantıları</h2>
      {Object.entries(gruplar).map(([tur, liste]) => (
        <div className="iliski-turu" key={tur}>
          <h3 style={{ margin: "0 0 0.25rem" }}>{tur}</h3>
          {liste.length === 0 && <p className="soluk" style={{ margin: 0 }}>Veri yok</p>}
          {liste.map((i) => (
            <div key={i.id} style={{ marginBottom: "0.4rem" }}>
              <strong>{i.sirket}</strong>{" "}
              {i.dogrulandi
                ? <span className="rozet yesil">Doğrulandı</span>
                : <span className="rozet sari">Henüz doğrulanmadı</span>}
              {i.aciklama && <div>{i.aciklama}</div>}
              <Kaynak baglanti={i.kaynak} tarih={i.kontrol_tarihi} />
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

function BoykotKayitlari({ urun }) {
  return (
    <div className="kart">
      <h2 style={{ marginTop: 0 }}>Boykot bilgileri</h2>
      <p><DurumRozeti durum={urun.durum} /> {urun.durum_aciklama}</p>
      {urun.degerlendirmeler.map((d) => (
        <div key={d.id} className="iliski-turu">
          <h3 style={{ margin: "0 0 0.25rem" }}>{d.kampanya} <DurumRozeti durum={d.durum} /></h3>
          {d.gerekce && <p style={{ margin: "0.25rem 0" }}><b>Kampanya ölçütü / gerekçe:</b> {d.gerekce}</p>}
          {d.marka_yaniti && <p style={{ margin: "0.25rem 0" }}><b>Markanın açıklaması:</b> {d.marka_yaniti}</p>}
          <Kaynak baglanti={d.kaynak} tarih={d.kontrol_tarihi} />
        </div>
      ))}
    </div>
  );
}

function Muadiller({ urunId }) {
  const [ayar, setAyar] = useState({ hedefleri_gizle: false, ayni_marka: false });
  const [sonuc, setSonuc] = useState(null);
  const [hata, setHata] = useState(null);

  async function getir(yeniAyar = ayar) {
    setAyar(yeniAyar);
    setHata(null);
    try {
      setSonuc(await api(`/urunler/${urunId}/muadiller${sorguMetni(yeniAyar)}`));
    } catch (h) {
      setHata(h.message);
    }
  }

  if (!sonuc && !hata) {
    return (
      <div className="kart" style={{ textAlign: "center" }}>
        <p>Başka markalardan benzer ürünleri görmek için:</p>
        <button type="button" onClick={() => getir()}>Muadilleri göster</button>
      </div>
    );
  }
  return (
    <div className="kart">
      <h2 style={{ marginTop: 0 }}>Muadiller</h2>
      <div className="dugmeler" style={{ marginBottom: "0.75rem" }}>
        <label style={{ fontWeight: 500 }}>
          <input type="checkbox" style={{ width: "auto", marginRight: 6 }} checked={ayar.hedefleri_gizle}
            onChange={(e) => getir({ ...ayar, hedefleri_gizle: e.target.checked })} />
          Kampanya hedefi markaları gösterme
        </label>
        <label style={{ fontWeight: 500 }}>
          <input type="checkbox" style={{ width: "auto", marginRight: 6 }} checked={ayar.ayni_marka}
            onChange={(e) => getir({ ...ayar, ayni_marka: e.target.checked })} />
          Aynı markadan ürünleri de göster
        </label>
      </div>
      {hata && <Uyari tur="hata">{hata}</Uyari>}
      {sonuc?.mesaj && <Uyari tur="bilgi">{sonuc.mesaj}</Uyari>}
      {sonuc?.muadiller.length > 0 && (
        <>
          <p className="soluk">Benzerlik; tür, cinsiyet, ürün adı, kullanım alanı ve renk karşılaştırılarak hesaplanır. Aynı kategorideki ürünler önerilir.</p>
          {sonuc.muadiller.map((m) => (
            <div className="kart muadil" key={m.id}>
              <div>
                <Link to={`/urun/${m.id}`}><strong>{m.ad}</strong></Link>
                <div className="soluk">{m.marka} · {m.kategori} · {m.tur} · {m.renk || "Veri yok"} · {m.cinsiyet || "Veri yok"}</div>
                <div style={{ margin: "0.3rem 0" }}><DurumRozeti durum={m.durum} /></div>
                {!m.sirket_bilgisi_var && (
                  <div className="soluk">Şirket bilgisi yok (Veri yok). Bu marka hakkında kesin bir şey söylenemez.</div>
                )}
                {m.uyari && <div className="soluk">⚠ {m.uyari}</div>}
                <Link to={`/karsilastir?a=${urunId}&b=${m.id}`} className="kaynak">Bu ürünle karşılaştır</Link>
              </div>
              <div>
                <div className="benzerlik">%{Math.round(m.puan * 100)}</div>
                <div className="cubuk" role="img" aria-label={`Benzerlik yüzde ${Math.round(m.puan * 100)}`}>
                  <div style={{ width: `${m.puan * 100}%` }} />
                </div>
                <div className="sayi-etiket">benzerlik</div>
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  );
}

export default function UrunDetay() {
  const { id } = useParams();
  const { veri: u, hata, yukleniyor } = useVeri(`/urunler/${id}`, [id]);
  if (yukleniyor) return <Yukleniyor />;
  if (hata) return <Uyari tur="hata">{hata}</Uyari>;
  return (
    <>
      <p><Link to="/ara">← Ürün aramaya dön</Link></p>
      <div className="kart">
        <h1>{u.ad}</h1>
        <div className="ozellikler">
          <span><b>Marka:</b> {u.marka}</span>
          <span><b>Kategori:</b> {u.kategori}</span>
          <span><b>Tür:</b> {u.tur}</span>
          <span><b>Renk:</b> {u.renk || "Veri yok"}</span>
          <span><b>Cinsiyet:</b> {u.cinsiyet || "Veri yok"}</span>
          <span><b>Kullanım:</b> {u.kullanim || "Veri yok"}</span>
        </div>
        <DurumRozeti durum={u.durum} />
        {u.uyari && <Uyari tur="dikkat">{u.uyari}</Uyari>}
      </div>
      <div className="iki-sutun" style={{ marginTop: "1rem" }}>
        <SirketBaglantilari gruplar={u.iliskiler} />
        <BoykotKayitlari urun={u} />
      </div>
      <div style={{ marginTop: "1rem" }} key={id}>
        <Muadiller urunId={id} />
      </div>
    </>
  );
}
