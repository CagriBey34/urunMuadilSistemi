import { useState } from "react";
import { api } from "../api";
import { SayfaBasligi, Uyari, Yukleniyor, useVeri } from "../ortak";
import Yetki from "./Yetki";

const BUGUN = new Date().toISOString().slice(0, 10);

function Form({ alanlar, gonder, dugme = "Taslak olarak kaydet" }) {
  const bos = Object.fromEntries(alanlar.map((a) => [a.ad, a.varsayilan ?? ""]));
  const [deger, setDeger] = useState(bos);
  const [sonuc, setSonuc] = useState(null);

  async function kaydet(e) {
    e.preventDefault();
    setSonuc(null);
    try {
      const r = await gonder(deger);
      setSonuc({ tur: "basari", metin: r.mesaj, uyari: r.uyari });
      setDeger(bos);
    } catch (h) {
      setSonuc({ tur: "hata", metin: h.message });
    }
  }
  return (
    <form className="kart" onSubmit={kaydet}>
      <div className="iki-sutun">
        {alanlar.map((a) => (
          <div className="alan" key={a.ad} style={a.genis ? { gridColumn: "1 / -1" } : undefined}>
            <label htmlFor={a.ad}>{a.etiket}{a.zorunlu && " *"}</label>
            {a.secenekler ? (
              <select id={a.ad} value={deger[a.ad]} onChange={(e) => setDeger({ ...deger, [a.ad]: e.target.value })}>
                {a.secenekler.map((s) => <option key={s}>{s}</option>)}
              </select>
            ) : a.uzun ? (
              <textarea id={a.ad} value={deger[a.ad]} onChange={(e) => setDeger({ ...deger, [a.ad]: e.target.value })} />
            ) : (
              <input id={a.ad} type={a.tip || "text"} value={deger[a.ad]} placeholder={a.ornek}
                onChange={(e) => setDeger({ ...deger, [a.ad]: e.target.value })} />
            )}
          </div>
        ))}
      </div>
      <p className="soluk">* Zorunlu alan. Kayıt, yönetici onaylayana kadar taslak kalır ve ziyaretçilere gösterilmez.</p>
      {sonuc && <Uyari tur={sonuc.tur}>{sonuc.metin}</Uyari>}
      {sonuc?.uyari && <Uyari tur="dikkat">{sonuc.uyari}</Uyari>}
      <button type="submit">{dugme}</button>
    </form>
  );
}

function CsvAktarimi() {
  const [dosya, setDosya] = useState(null);
  const [kaynak, setKaynak] = useState("");
  const [lisans, setLisans] = useState("");
  const [sonuc, setSonuc] = useState(null);
  const [hata, setHata] = useState(null);
  const gecmis = useVeri("/veri/aktarimlar");

  async function yukle(e) {
    e.preventDefault();
    setHata(null);
    setSonuc(null);
    const form = new FormData();
    form.append("dosya", dosya);
    form.append("kaynak", kaynak);
    form.append("lisans", lisans);
    try {
      setSonuc(await api("/veri/csv", { yontem: "POST", form }));
      gecmis.yenile();
    } catch (h) {
      setHata(h.message);
    }
  }
  return (
    <>
      <form className="kart" onSubmit={yukle}>
        <p>Beklenen sütunlar: <code>id, gender, articleType, baseColour, usage, productDisplayName</code> (Kaggle <code>styles.csv</code> biçimi).
          Hatalı satırlar ayrı listelenir; geçerli satırlar taslak olarak eklenir.</p>
        <div className="iki-sutun">
          <div className="alan"><label htmlFor="dosya">CSV dosyası *</label>
            <input id="dosya" type="file" accept=".csv,text/csv" onChange={(e) => setDosya(e.target.files[0])} /></div>
          <div className="alan"><label htmlFor="kaynak">Veri kaynağı *</label>
            <input id="kaynak" value={kaynak} onChange={(e) => setKaynak(e.target.value)} placeholder="Örnek: Kaggle - Fashion Product Images" /></div>
          <div className="alan"><label htmlFor="lisans">Lisans (varsa)</label>
            <input id="lisans" value={lisans} onChange={(e) => setLisans(e.target.value)} placeholder="Örnek: CC BY 4.0" /></div>
        </div>
        {hata && <Uyari tur="hata">{hata}</Uyari>}
        <button type="submit" disabled={!dosya}>Kontrol et ve aktar</button>
      </form>
      {sonuc && (
        <div className="kart">
          <Uyari tur="basari">{sonuc.eklenen} ürün taslak olarak eklendi.</Uyari>
          {sonuc.hatalar.length > 0 && (
            <>
              <h3>Aktarılmayan satırlar ({sonuc.hatalar.length})</h3>
              <div className="tablo-kap"><table>
                <thead><tr><th>Satır</th><th>Neden</th></tr></thead>
                <tbody>{sonuc.hatalar.map((h, i) => <tr key={i}><td>{h.satir}</td><td>{h.neden}</td></tr>)}</tbody>
              </table></div>
            </>
          )}
        </div>
      )}
      <h2>Veri aktarım geçmişi</h2>
      {gecmis.veri && (
        <div className="tablo-kap"><table>
          <thead><tr><th>Tarih</th><th>Kaynak</th><th>Lisans</th><th>Dosya</th><th>Aktaran</th><th>Eklenen</th><th>Hatalı</th></tr></thead>
          <tbody>{gecmis.veri.aktarimlar.map((a) => (
            <tr key={a.id}><td>{a.aktarim_zamani?.replace("T", " ")}</td><td>{a.kaynak}</td><td>{a.lisans || "Belirtilmedi"}</td>
              <td>{a.dosya_adi}</td><td>{a.aktaran}</td><td>{a.eklenen}</td><td>{a.hatali}</td></tr>
          ))}</tbody>
        </table></div>
      )}
    </>
  );
}

function GeriGonderilenler() {
  const { veri, yukleniyor, yenile } = useVeri("/veri/geri-gonderilenler");
  const [duzenle, setDuzenle] = useState({});
  const [mesaj, setMesaj] = useState(null);

  async function gonder(k) {
    setMesaj(null);
    try {
      const r = await api(`/veri/kayit/${k.tablo}/${k.id}`, { yontem: "PUT", govde: duzenle[`${k.tablo}${k.id}`] || {} });
      setMesaj({ tur: "basari", metin: r.mesaj });
      yenile();
    } catch (h) {
      setMesaj({ tur: "hata", metin: h.message });
    }
  }
  if (yukleniyor) return <Yukleniyor />;
  return (
    <>
      {mesaj && <Uyari tur={mesaj.tur}>{mesaj.metin}</Uyari>}
      {veri.kayitlar.length === 0 && <Uyari tur="basari">Geri gönderilen kayıt yok.</Uyari>}
      {veri.kayitlar.map((k) => {
        const anahtar = `${k.tablo}${k.id}`;
        const d = duzenle[anahtar] || { kaynak: k.kaynak || "", kontrol_tarihi: k.kontrol_tarihi || BUGUN, aciklama: k.detay || "", gerekce: k.detay || "" };
        const yaz = (alan) => (e) => setDuzenle({ ...duzenle, [anahtar]: { ...d, [alan]: e.target.value } });
        return (
          <div className="kart" key={anahtar}>
            <strong>{k.baslik}</strong>
            <Uyari tur="dikkat" baslik="Yöneticinin notu">{k.geri_notu}</Uyari>
            {k.tablo === "urunler" ? <p className="soluk">Ürün kayıtları buradan düzeltilemez; yeni kayıt olarak ekleyin.</p> : (
              <>
                <div className="iki-sutun">
                  <div className="alan"><label>Kaynak bağlantısı<input value={d.kaynak} onChange={yaz("kaynak")} /></label></div>
                  <div className="alan"><label>Kontrol tarihi<input type="date" value={d.kontrol_tarihi} onChange={yaz("kontrol_tarihi")} /></label></div>
                </div>
                <div className="alan"><label>{k.tablo === "degerlendirmeler" ? "Gerekçe" : "Açıklama"}
                  <textarea value={k.tablo === "degerlendirmeler" ? d.gerekce : d.aciklama}
                    onChange={yaz(k.tablo === "degerlendirmeler" ? "gerekce" : "aciklama")} /></label></div>
                <button type="button" onClick={() => gonder(k)}>Düzeltip tekrar onaya gönder</button>
              </>
            )}
          </div>
        );
      })}
    </>
  );
}

const SEKMELER = ["Ürün", "Şirket ilişkisi", "Değerlendirme", "CSV ile ürün", "Geri gönderilenler"];

export default function VeriGirisi() {
  const [sekme, setSekme] = useState(SEKMELER[0]);
  const secenek = useVeri("/secenekler").veri;
  const gonder = (yol) => (deger) => api(yol, { yontem: "POST", govde: deger });

  return (
    <Yetki roller={["veri", "yonetici"]}>
      <SayfaBasligi baslik="Veri girişi" aciklama="Yeni bilgiyi kaynağıyla birlikte ekleyin. Her kayıt yönetici onaylayana kadar taslak kalır." />
      <div className="sekmeler" role="tablist">
        {SEKMELER.map((s) => (
          <button key={s} type="button" role="tab" aria-selected={sekme === s} onClick={() => setSekme(s)}>{s}</button>
        ))}
      </div>
      {sekme === "Ürün" && secenek && (
        <Form gonder={gonder("/veri/urun")} alanlar={[
          { ad: "id", etiket: "Ürün numarası", zorunlu: true, tip: "number" },
          { ad: "ad", etiket: "Ürün adı", zorunlu: true },
          { ad: "marka", etiket: "Marka", zorunlu: true },
          { ad: "kategori", etiket: "Kategori", zorunlu: true, secenekler: secenek.kategoriler, varsayilan: secenek.kategoriler[0] },
          { ad: "tur", etiket: "Tür", zorunlu: true, ornek: "Örnek: Spor ayakkabı" },
          { ad: "renk", etiket: "Renk" },
          { ad: "cinsiyet", etiket: "Cinsiyet", secenekler: ["Erkek", "Kadın", "Unisex"], varsayilan: "Erkek" },
          { ad: "kullanim", etiket: "Kullanım", secenekler: ["Günlük", "Spor", "Resmî"], varsayilan: "Günlük" },
        ]} />
      )}
      {sekme === "Şirket ilişkisi" && secenek && (
        <Form gonder={gonder("/veri/iliski")} alanlar={[
          { ad: "marka", etiket: "Marka", zorunlu: true },
          { ad: "sirket", etiket: "Şirket", zorunlu: true },
          { ad: "iliski_turu", etiket: "İlişki türü", zorunlu: true, secenekler: secenek.iliski_turleri, varsayilan: secenek.iliski_turleri[0] },
          { ad: "kontrol_tarihi", etiket: "Kontrol tarihi", zorunlu: true, tip: "date", varsayilan: BUGUN },
          { ad: "kaynak", etiket: "Kaynak bağlantısı", zorunlu: true, genis: true, ornek: "https://..." },
          { ad: "aciklama", etiket: "Açıklama", uzun: true, genis: true },
        ]} />
      )}
      {sekme === "Değerlendirme" && (
        <Form gonder={gonder("/veri/degerlendirme")} alanlar={[
          { ad: "marka", etiket: "Marka", zorunlu: true },
          { ad: "kampanya", etiket: "Kampanya", zorunlu: true },
          { ad: "durum", etiket: "Durum", zorunlu: true, secenekler: ["Kampanya hedefi", "Kampanya sona erdi"], varsayilan: "Kampanya hedefi" },
          { ad: "kontrol_tarihi", etiket: "Kontrol tarihi (onay için gerekli)", tip: "date", varsayilan: BUGUN },
          { ad: "kaynak", etiket: "Kaynak bağlantısı (onay için gerekli)", genis: true, ornek: "https://..." },
          { ad: "gerekce", etiket: "Kampanya ölçütü / gerekçe", uzun: true, genis: true },
          { ad: "marka_yaniti", etiket: "Markanın açıklaması", uzun: true, genis: true },
        ]} />
      )}
      {sekme === "CSV ile ürün" && <CsvAktarimi />}
      {sekme === "Geri gönderilenler" && <GeriGonderilenler />}
    </Yetki>
  );
}

