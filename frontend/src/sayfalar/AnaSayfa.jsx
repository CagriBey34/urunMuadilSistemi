import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { DurumRozeti, useVeri } from "../ortak";

const ADIMLAR = [
  ["Ürününüzü arayın", "Ürün adı, marka, renk veya tür yazın; kategori, marka ve duruma göre süzün."],
  ["Bilgileri inceleyin", "Markanın hangi şirkete ait olduğunu ve boykot kayıtlarını kaynağı ve tarihiyle görün."],
  ["Muadilleri görün", "Ürün sayfasında “Muadilleri göster”e basın; başka markalardan benzer ürünler listelenir."],
];

export default function AnaSayfa() {
  const [sorgu, setSorgu] = useState("");
  const git = useNavigate();
  const ozet = useVeri("/ozet").veri;
  const secenek = useVeri("/secenekler").veri;

  return (
    <>
      <section className="giris-bolumu">
        <h1>Aldığınız ürünün markası bir boykot kampanyasında mı?</h1>
        <p>
          Bu site ayakkabı, tişört ve pantolonlar için markanın hangi şirkete ait olduğunu ve boykot kampanyalarındaki
          durumunu <strong>kaynağıyla birlikte</strong> gösterir; başka markalardan <strong>benzer ürünler
          (muadiller)</strong> önerir.
        </p>
        <form onSubmit={(e) => { e.preventDefault(); git(`/ara?q=${encodeURIComponent(sorgu)}`); }} role="search">
          <label htmlFor="ana-arama" className="gizli-etiket" style={{ position: "absolute", left: -9999 }}>Ürün ara</label>
          <input id="ana-arama" value={sorgu} onChange={(e) => setSorgu(e.target.value)}
            placeholder="Örnek: siyah spor ayakkabı, Puma tişört, kot pantolon" />
          <button type="submit">Ara</button>
        </form>
      </section>

      <h2>Nasıl kullanılır?</h2>
      <div className="izgara">
        {ADIMLAR.map(([baslik, metin], i) => (
          <div className="kart" key={baslik}>
            <div className="adim-no" aria-hidden="true">{i + 1}</div>
            <h3 style={{ marginTop: 0 }}>{baslik}</h3>
            <p className="soluk" style={{ margin: 0 }}>{metin}</p>
          </div>
        ))}
      </div>

      <h2>Durumlar ne anlama geliyor?</h2>
      <div className="kart lejant">
        {secenek && secenek.durumlar.map((d) => (
          <div key={d} style={{ display: "contents" }}>
            <DurumRozeti durum={d} />
            <span>{secenek.durum_aciklama[d]}</span>
          </div>
        ))}
      </div>

      <h2>Veritabanında neler var?</h2>
      <div className="izgara dar">
        <div className="kart"><div className="sayi">{ozet?.urun ?? "–"}</div><div className="sayi-etiket">Ürün</div></div>
        <div className="kart"><div className="sayi">{ozet?.marka ?? "–"}</div><div className="sayi-etiket">Marka</div></div>
        <div className="kart"><div className="sayi">{ozet?.hedef_marka ?? "–"}</div><div className="sayi-etiket">Kampanya hedefi marka</div></div>
        <div className="kart"><div className="sayi">{ozet?.onayli_degerlendirme ?? "–"}</div><div className="sayi-etiket">Onaylı kampanya kaydı</div></div>
      </div>

      <div className="uyari bilgi" style={{ marginTop: "1.5rem" }}>
        <strong>Bilmeniz gerekenler</strong>
        <span>
          Bir bilgi, ekip kaynağını kontrol edip onayladıktan sonra yayımlanır. Sistem bir marka hakkında kesin karar
          vermez; bilgileri bir araya getirerek araştırmanızı kolaylaştırır. Ürünler 2010'ların bir kataloğundandır;
          bugün satışta olmayabilir. Tüm markaları tek listede görmek için <Link to="/markalar">Markalar</Link> sayfasına bakın.
        </span>
      </div>
    </>
  );
}
