import { useState } from "react";
import { api } from "../api";
import { SayfaBasligi, Uyari, Yukleniyor, useVeri } from "../ortak";
import Yetki from "./Yetki";

export default function OneriKalitesi() {
  const kalite = useVeri("/kalite");
  const urunler = useVeri("/urunler").veri?.urunler || [];
  const [urun, setUrun] = useState("");
  const secili = urun || (urunler[0] && String(urunler[0].id));
  const oneri = useVeri(secili ? `/urunler/${secili}/muadiller` : null);
  const [isaret, setIsaret] = useState({});
  const [mesaj, setMesaj] = useState(null);

  async function kaydet(e) {
    e.preventDefault();
    const secimler = Object.fromEntries(oneri.veri.muadiller.map((m) => [m.id, !!isaret[`${secili}-${m.id}`]]));
    await api("/kalite/etiket", { yontem: "POST", govde: { urun_id: Number(secili), secimler } });
    setMesaj("Etiketler kaydedildi.");
    kalite.yenile();
  }

  const p = kalite.veri?.precision_at_5;
  return (
    <Yetki roller={["veri", "yonetici"]}>
      <SayfaBasligi baslik="Öneri kalitesi"
        aciklama="Bir ürün seçin ve önerilen beş üründen gerçekten muadil sayılabilecekleri işaretleyin. Precision@5, uygun bulunan önerilerin oranıdır." />
      <div className="izgara dar">
        <div className="kart"><div className="sayi">{p == null ? "–" : p.toFixed(2)}</div><div className="sayi-etiket">Precision@5{p == null && " (henüz ölçülmedi)"}</div></div>
        <div className="kart"><div className="sayi">{kalite.veri?.etiketlenen_urun ?? "–"}</div><div className="sayi-etiket">Etiketlenen ürün</div></div>
      </div>
      <div className="kart" style={{ marginTop: "1rem" }}>
        <label htmlFor="urun">Ürün</label>
        <select id="urun" value={secili || ""} onChange={(e) => { setUrun(e.target.value); setMesaj(null); }}>
          {urunler.map((u) => <option key={u.id} value={u.id}>{u.ad}</option>)}
        </select>
      </div>
      {oneri.yukleniyor && secili && <Yukleniyor />}
      {oneri.veri && oneri.veri.muadiller.length < 5 && <Uyari>Bu ürün için beş öneri yok.</Uyari>}
      {oneri.veri && oneri.veri.muadiller.length === 5 && (
        <form className="kart" style={{ marginTop: "1rem" }} onSubmit={kaydet}>
          <h2 style={{ marginTop: 0 }}>Hangileri gerçekten muadil?</h2>
          {oneri.veri.muadiller.map((m) => {
            const k = `${secili}-${m.id}`;
            return (
              <label key={k} style={{ fontWeight: 400, marginBottom: "0.5rem" }}>
                <input type="checkbox" style={{ width: "auto", marginRight: 8 }} checked={!!isaret[k]}
                  onChange={(e) => setIsaret({ ...isaret, [k]: e.target.checked })} />
                {m.ad} ({m.renk || "Veri yok"}, {m.cinsiyet || "Veri yok"}, benzerlik %{Math.round(m.puan * 100)})
              </label>
            );
          })}
          <p className="soluk">İşaretlenmeyenler “uygun değil” sayılır.</p>
          {mesaj && <Uyari tur="basari">{mesaj}</Uyari>}
          <button type="submit">Kaydet</button>
        </form>
      )}
    </Yetki>
  );
}
