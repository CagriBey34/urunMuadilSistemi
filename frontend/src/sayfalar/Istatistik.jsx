import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { sorguMetni } from "../api";
import { SayfaBasligi, Uyari, Yukleniyor, useVeri } from "../ortak";

const DURUM_RENGI = {
  "Kampanya hedefi": "#c0392b", "Kampanya sona erdi": "#2f6fd1", "İnceleme gerekli": "#d9822b",
  "Onay bekliyor": "#c9a400", "Kayıt bulunamadı": "#8a939d",
};

function Grafik({ baslik, veri, renkler }) {
  const yukseklik = Math.max(160, veri.length * 38 + 40);
  const enCok = veri.reduce((a, b) => (b.adet > a.adet ? b : a), veri[0]);
  return (
    <div className="kart">
      <h2 style={{ marginTop: 0 }}>{baslik}</h2>
      <div role="img" aria-label={`${baslik}. En çok: ${enCok.ad} (${enCok.adet} ürün).`}>
        <ResponsiveContainer width="100%" height={yukseklik}>
          <BarChart data={veri} layout="vertical" margin={{ left: 10, right: 40 }}>
            <CartesianGrid horizontal={false} stroke="#eef0f3" />
            <XAxis type="number" allowDecimals={false} />
            <YAxis type="category" dataKey="ad" width={160} />
            <Tooltip formatter={(v) => [`${v} ürün`, "Adet"]} />
            <Bar dataKey="adet" fill="#0f6b5c" radius={[0, 4, 4, 0]} isAnimationActive={false}>
              {renkler && veri.map((d) => <Cell key={d.ad} fill={renkler[d.ad]} />)}
              <LabelList dataKey="adet" position="right" />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default function Istatistik() {
  const secenek = useVeri("/secenekler").veri;
  const [kategori, setKategori] = useState("");
  const [durum, setDurum] = useState("");
  const { veri: s, hata, yukleniyor } = useVeri(`/istatistik${sorguMetni({ kategori, durum })}`);

  return (
    <>
      <SayfaBasligi baslik="İstatistik" aciklama="Ürünlerin değerlendirme durumu, tür ve markaya göre dağılımı. Sayılar doğrudan veritabanından hesaplanır." />
      <div className="kart satir">
        <div className="genis">
          <label htmlFor="kat">Kategori</label>
          <select id="kat" value={kategori} onChange={(e) => setKategori(e.target.value)}>
            <option value="">Tümü</option>
            {secenek?.kategoriler.map((k) => <option key={k}>{k}</option>)}
          </select>
        </div>
        <div className="genis">
          <label htmlFor="dur">Değerlendirme durumu</label>
          <select id="dur" value={durum} onChange={(e) => setDurum(e.target.value)}>
            <option value="">Tümü</option>
            {secenek?.durumlar.map((d) => <option key={d}>{d}</option>)}
          </select>
        </div>
      </div>
      <div style={{ marginTop: "1rem" }}>
        {yukleniyor && <Yukleniyor />}
        {hata && <Uyari tur="hata">{hata}</Uyari>}
        {s?.bos && <Uyari tur="bilgi" baslik="Gösterilecek veri yok">{s.mesaj}</Uyari>}
        {s && !s.bos && (
          <>
            <div className="izgara dar">
              <div className="kart"><div className="sayi">{s.urun}</div><div className="sayi-etiket">Ürün</div></div>
              <div className="kart"><div className="sayi">{s.marka}</div><div className="sayi-etiket">Marka</div></div>
              <div className="kart"><div className="sayi">{s.sirket_kaydi_olan_marka}</div><div className="sayi-etiket">Şirket kaydı olan marka</div></div>
            </div>
            <div style={{ marginTop: "1rem" }}>
              <Grafik baslik="Değerlendirme durumuna göre ürünler" veri={s.durumlar} renkler={DURUM_RENGI} />
            </div>
            <div className="iki-sutun" style={{ marginTop: "1rem" }}>
              <Grafik baslik="Türe göre ürünler" veri={s.turler} />
              <Grafik baslik="En çok ürünü olan 10 marka" veri={s.markalar} />
            </div>
          </>
        )}
      </div>
    </>
  );
}
