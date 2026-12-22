import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import "./stil.css";
import { OturumSaglayici, useOturum } from "./ortak";
import AnaSayfa from "./sayfalar/AnaSayfa";
import UrunAra from "./sayfalar/UrunAra";
import UrunDetay from "./sayfalar/UrunDetay";
import Markalar from "./sayfalar/Markalar";
import Karsilastir from "./sayfalar/Karsilastir";
import SoruSor from "./sayfalar/SoruSor";
import Istatistik from "./sayfalar/Istatistik";
import Giris from "./sayfalar/Giris";
import VeriGirisi from "./sayfalar/VeriGirisi";
import Yonetim from "./sayfalar/Yonetim";
import OneriKalitesi from "./sayfalar/OneriKalitesi";

const ROL_ADI = { kullanici: "Kullanıcı", veri: "Veri girişi", yonetici: "Yönetici" };

function Menu() {
  const { oturum, cikis } = useOturum();
  const git = useNavigate();
  const rol = oturum?.rol;
  const baglanti = (yol, ad) => <NavLink to={yol} end={yol === "/"}>{ad}</NavLink>;
  return (
    <header className="ust">
      <div className="ust-ic">
        <NavLink to="/" className="logo" aria-label="Ana sayfa">
          <img src="/simge.svg" alt="" width="28" height="28" />
          <span>Ürün Muadil Sistemi</span>
        </NavLink>
        <nav aria-label="Ana menü" className="menu">
          {baglanti("/", "Ana sayfa")}
          {baglanti("/ara", "Ürün ara")}
          {baglanti("/markalar", "Markalar")}
          {baglanti("/karsilastir", "Karşılaştır")}
          {baglanti("/soru", "Soru sor")}
          {baglanti("/istatistik", "İstatistik")}
          {(rol === "veri" || rol === "yonetici") && baglanti("/veri-girisi", "Veri girişi")}
          {(rol === "veri" || rol === "yonetici") && baglanti("/kalite", "Öneri kalitesi")}
          {rol === "yonetici" && baglanti("/yonetim", "Yönetim")}
        </nav>
        <div className="oturum">
          {oturum ? (
            <>
              <span className="soluk">{oturum.ad} · {ROL_ADI[rol]}</span>
              <button type="button" className="ikincil kucuk" onClick={() => { cikis(); git("/"); }}>Çıkış</button>
            </>
          ) : (
            <NavLink to="/giris" className="dugme ikincil kucuk">Ekip girişi</NavLink>
          )}
        </div>
      </div>
    </header>
  );
}

function Uygulama() {
  return (
    <>
      <Menu />
      <main className="icerik">
        <Routes>
          <Route path="/" element={<AnaSayfa />} />
          <Route path="/ara" element={<UrunAra />} />
          <Route path="/urun/:id" element={<UrunDetay />} />
          <Route path="/markalar" element={<Markalar />} />
          <Route path="/karsilastir" element={<Karsilastir />} />
          <Route path="/soru" element={<SoruSor />} />
          <Route path="/istatistik" element={<Istatistik />} />
          <Route path="/giris" element={<Giris />} />
          <Route path="/veri-girisi" element={<VeriGirisi />} />
          <Route path="/yonetim" element={<Yonetim />} />
          <Route path="/kalite" element={<OneriKalitesi />} />
          <Route path="*" element={<p>Sayfa bulunamadı.</p>} />
        </Routes>
      </main>
      <footer className="alt soluk">
        Ürün Muadil Sistemi · Veri Madenciliği dersi projesi · Bilgiler kaynaklarıyla gösterilir;
        kaydı olmayan bir marka kesin olarak boykot dışı demek değildir.
      </footer>
    </>
  );
}

createRoot(document.getElementById("kok")).render(
  <StrictMode>
    <BrowserRouter>
      <OturumSaglayici>
        <Uygulama />
      </OturumSaglayici>
    </BrowserRouter>
  </StrictMode>,
);
