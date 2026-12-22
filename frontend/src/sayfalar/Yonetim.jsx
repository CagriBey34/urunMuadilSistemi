import { useState } from "react";
import { api } from "../api";
import { Kaynak, SayfaBasligi, Uyari, Yukleniyor, useVeri } from "../ortak";
import Yetki from "./Yetki";

const TABLO_ADI = { degerlendirmeler: "Değerlendirme", sirket_iliskileri: "Şirket ilişkisi", urunler: "Ürün" };
const ISLEM_ADI = { onay: "Onaylandı", ret: "Reddedildi", geri_gonderme: "Geri gönderildi" };

function Kayit({ k, bitti }) {
  const [not, setNot] = useState("");
  const [geriAcik, setGeriAcik] = useState(false);
  const [hata, setHata] = useState(null);

  async function karar(islem) {
    setHata(null);
    try {
      await api("/yonetim/karar", { yontem: "POST", govde: { tablo: k.tablo, kayit_id: k.id, islem, aciklama: not } });
      bitti();
    } catch (h) {
      setHata(h.message);
    }
  }
  return (
    <div className="kart">
      <span className="rozet gri">{TABLO_ADI[k.tablo]}</span>
      <h3 style={{ margin: "0.4rem 0" }}>{k.baslik}</h3>
      {k.detay && <p style={{ margin: "0.25rem 0" }}>{k.detay}</p>}
      {k.tablo !== "urunler" && <Kaynak baglanti={k.kaynak} tarih={k.kontrol_tarihi} />}
      {k.ekleyen && <div className="soluk">Ekleyen: {k.ekleyen}</div>}
      {hata && <Uyari tur="hata">{hata}</Uyari>}
      {geriAcik && (
        <div className="alan" style={{ marginTop: "0.75rem" }}>
          <label htmlFor={`not-${k.tablo}-${k.id}`}>Neyin düzeltilmesi gerekiyor?</label>
          <textarea id={`not-${k.tablo}-${k.id}`} value={not} onChange={(e) => setNot(e.target.value)} />
        </div>
      )}
      <div className="dugmeler" style={{ marginTop: "0.75rem" }}>
        <button type="button" onClick={() => karar("onay")}>Onayla</button>
        {geriAcik
          ? <button type="button" className="ikincil" onClick={() => karar("geri_gonderme")}>Notla geri gönder</button>
          : <button type="button" className="ikincil" onClick={() => setGeriAcik(true)}>Geri gönder</button>}
        <button type="button" className="tehlike" onClick={() => karar("ret")}>Reddet</button>
      </div>
    </div>
  );
}

export default function Yonetim() {
  const bekleyen = useVeri("/yonetim/bekleyenler");
  const gecmis = useVeri("/yonetim/gecmis");
  const yenile = () => { bekleyen.yenile(); gecmis.yenile(); };

  return (
    <Yetki roller={["yonetici"]}>
      <SayfaBasligi baslik="Onay bekleyen kayıtlar" aciklama="Onaylamadan önce kaynağı açıp bilginin doğru olduğunu kontrol edin. Kaynağı veya tarihi eksik kayıt onaylanamaz." />
      {bekleyen.yukleniyor && <Yukleniyor />}
      {bekleyen.hata && <Uyari tur="hata">{bekleyen.hata}</Uyari>}
      {bekleyen.veri && bekleyen.veri.kayitlar.length === 0 && <Uyari tur="basari">Onay bekleyen kayıt yok.</Uyari>}
      {bekleyen.veri?.kayitlar.map((k) => <Kayit key={`${k.tablo}${k.id}`} k={k} bitti={yenile} />)}

      <h2>İşlem geçmişi</h2>
      <p className="soluk">Her onay, ret ve geri gönderme işlemi kimin yaptığı ve zamanıyla kaydedilir.</p>
      {gecmis.veri && (gecmis.veri.islemler.length === 0 ? <p className="soluk">Henüz işlem yok.</p> : (
        <div className="tablo-kap"><table>
          <thead><tr><th>Zaman</th><th>Kayıt</th><th>İşlem</th><th>Kişi</th><th>Not</th></tr></thead>
          <tbody>{gecmis.veri.islemler.map((i) => (
            <tr key={i.id}><td>{i.zaman?.replace("T", " ")}</td><td>{TABLO_ADI[i.tablo]} #{i.kayit_id}</td>
              <td>{ISLEM_ADI[i.islem]}</td><td>{i.kisi}</td><td>{i.aciklama || ""}</td></tr>
          ))}</tbody>
        </table></div>
      ))}
    </Yetki>
  );
}
