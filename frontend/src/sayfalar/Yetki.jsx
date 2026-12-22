import { Link } from "react-router-dom";
import { Uyari, useOturum } from "../ortak";

// Sayfayı yalnızca belirli rollere gösterir.
export default function Yetki({ roller, children }) {
  const { oturum } = useOturum();
  if (!oturum) {
    return <Uyari tur="dikkat" baslik="Giriş gerekli">Bu sayfa için <Link to="/giris">ekip girişi</Link> yapın.</Uyari>;
  }
  if (!roller.includes(oturum.rol)) {
    return <Uyari tur="hata" baslik="Yetkiniz yok">Bu sayfayı görmek için yetkili bir hesapla giriş yapın.</Uyari>;
  }
  return children;
}
