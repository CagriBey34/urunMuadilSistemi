import { useSearchParams } from "react-router-dom";
import { SayfaBasligi, Uyari, Yukleniyor, useVeri } from "../ortak";

export default function Karsilastir() {
  const [parametre, setParametre] = useSearchParams();
  const urunler = useVeri("/urunler").veri?.urunler || [];
  const a = parametre.get("a") || (urunler[0] && String(urunler[0].id)) || "";
  const b = parametre.get("b") || (urunler[1] && String(urunler[1].id)) || "";
  const sonuc = useVeri(a && b ? `/karsilastir?a=${a}&b=${b}` : null);

  const sec = (anahtar) => (e) => {
    const yeni = { a, b, [anahtar]: e.target.value };
    setParametre(`a=${yeni.a}&b=${yeni.b}`, { replace: true });
  };
  const secici = (id, etiket, deger, anahtar) => (
    <div className="genis">
      <label htmlFor={id}>{etiket}</label>
      <select id={id} value={deger} onChange={sec(anahtar)}>
        {urunler.map((u) => <option key={u.id} value={u.id}>{u.ad} ({u.marka})</option>)}
      </select>
    </div>
  );

  return (
    <>
      <SayfaBasligi baslik="İki ürünü karşılaştır" aciklama="İki ürün seçin; özellikleri ve şirket bağlantıları yan yana gösterilir. Bilgi yoksa “Veri yok” yazar." />
      <div className="kart satir">
        {secici("birinci", "Birinci ürün", a, "a")}
        {secici("ikinci", "İkinci ürün", b, "b")}
      </div>
      <div style={{ marginTop: "1rem" }}>
        {sonuc.yukleniyor && a && <Yukleniyor />}
        {sonuc.hata && <Uyari tur="hata">{sonuc.hata}</Uyari>}
        {a && a === b && <Uyari tur="dikkat">Aynı ürünü iki kez seçtiniz.</Uyari>}
        {sonuc.veri && (
          <div className="tablo-kap">
            <table>
              <thead><tr><th>Bilgi</th><th>Birinci ürün</th><th>İkinci ürün</th></tr></thead>
              <tbody>
                {sonuc.veri.satirlar.map((s) => (
                  <tr key={s.alan}>
                    <th scope="row" style={{ background: "none" }}>{s.alan}</th>
                    <td className={s.birinci === "Veri yok" ? "soluk" : ""}>{s.birinci}</td>
                    <td className={s.ikinci === "Veri yok" ? "soluk" : ""}>{s.ikinci}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
