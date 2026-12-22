import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { sorguMetni } from "../api";
import { DurumRozeti, SayfaBasligi, SecimGrubu, Uyari, Yukleniyor, useVeri } from "../ortak";

export default function UrunAra() {
  const [parametre, setParametre] = useSearchParams();
  const [metin, setMetin] = useState(parametre.get("q") || "");
  const q = parametre.get("q") || "";
  const kategori = parametre.getAll("kategori");
  const marka = parametre.getAll("marka");
  const durum = parametre.getAll("durum");
  const secenek = useVeri("/secenekler").veri;
  const sonuc = useVeri(`/urunler${sorguMetni({ q, kategori, marka, durum })}`);

  // Yazarken kısa bir beklemeden sonra ara
  useEffect(() => {
    const zaman = setTimeout(() => {
      if (metin !== q) guncelle({ q: metin });
    }, 300);
    return () => clearTimeout(zaman);
  }, [metin]); // eslint-disable-line react-hooks/exhaustive-deps

  function guncelle(degisen) {
    const yeni = { q, kategori, marka, durum, ...degisen };
    setParametre(sorguMetni(yeni).slice(1), { replace: true });
  }
  function temizle() {
    setMetin("");
    setParametre("", { replace: true });
  }
  const filtreVar = q || kategori.length || marka.length || durum.length;

  return (
    <>
      <SayfaBasligi baslik="Ürün ara" aciklama="Ürün, marka, renk veya tür yazın; sonuçları filtrelerle daraltın. Detay için ürün adına tıklayın." />
      <div className="kart">
        <div className="alan">
          <label htmlFor="arama">Arama</label>
          <input id="arama" type="search" value={metin} onChange={(e) => setMetin(e.target.value)}
            placeholder="Örnek: siyah spor ayakkabı" />
        </div>
        {secenek && (
          <>
            <SecimGrubu etiket="Kategori" secenekler={secenek.kategoriler} secili={kategori} degistir={(v) => guncelle({ kategori: v })} />
            <SecimGrubu etiket="Değerlendirme durumu" secenekler={secenek.durumlar} secili={durum} degistir={(v) => guncelle({ durum: v })} />
            <div className="satir">
              <div className="genis">
                <label htmlFor="marka">Marka (birden fazla seçmek için Ctrl / Cmd tuşuyla tıklayın)</label>
                <select id="marka" multiple size={4} value={marka}
                  onChange={(e) => guncelle({ marka: [...e.target.selectedOptions].map((o) => o.value) })}>
                  {secenek.markalar.map((m) => <option key={m}>{m}</option>)}
                </select>
              </div>
              <button type="button" className="ikincil" onClick={temizle} disabled={!filtreVar}>Filtreleri temizle</button>
            </div>
          </>
        )}
      </div>

      <div style={{ marginTop: "1rem" }}>
        {sonuc.yukleniyor && <Yukleniyor />}
        {sonuc.hata && <Uyari tur="hata">{sonuc.hata}</Uyari>}
        {sonuc.veri && sonuc.veri.adet === 0 && <Uyari tur="bilgi">{sonuc.veri.mesaj}</Uyari>}
        {sonuc.veri && sonuc.veri.adet > 0 && (
          <>
            <p><strong>{sonuc.veri.adet} ürün bulundu.</strong></p>
            <div className="tablo-kap">
              <table>
                <thead>
                  <tr><th>Ürün</th><th>Marka</th><th>Kategori</th><th>Tür</th><th>Renk</th><th>Durum</th></tr>
                </thead>
                <tbody>
                  {sonuc.veri.urunler.map((u) => (
                    <tr key={u.id}>
                      <td><Link to={`/urun/${u.id}`}>{u.ad}</Link></td>
                      <td>{u.marka}</td>
                      <td>{u.kategori}</td>
                      <td>{u.tur}</td>
                      <td>{u.renk || "Veri yok"}</td>
                      <td><DurumRozeti durum={u.durum} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="soluk">“Kayıt bulunamadı”, ürünün kesin olarak boykot dışı olduğu anlamına gelmez.</p>
          </>
        )}
      </div>
    </>
  );
}
