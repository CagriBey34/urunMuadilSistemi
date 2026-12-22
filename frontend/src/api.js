// FastAPI ile konuşan küçük yardımcılar.
const ANAHTAR = "muadil_oturum";

export function oturumAl() {
  try {
    return JSON.parse(localStorage.getItem(ANAHTAR));
  } catch {
    return null;
  }
}

export function oturumKaydet(oturum) {
  if (oturum) localStorage.setItem(ANAHTAR, JSON.stringify(oturum));
  else localStorage.removeItem(ANAHTAR);
}

export async function api(yol, { yontem = "GET", govde, form } = {}) {
  const basliklar = {};
  const oturum = oturumAl();
  if (oturum) basliklar.Authorization = `Bearer ${oturum.anahtar}`;
  let body;
  if (form) body = form;
  else if (govde !== undefined) {
    basliklar["Content-Type"] = "application/json";
    body = JSON.stringify(govde);
  }
  const yanit = await fetch(`/api${yol}`, { method: yontem, headers: basliklar, body });
  const veri = await yanit.json().catch(() => ({}));
  if (!yanit.ok) {
    const d = veri.detail;
    const hata = new Error(
      typeof d === "string" ? d : Array.isArray(d) ? "Eksik veya hatalı alan var." : `İstek başarısız (${yanit.status}).`,
    );
    hata.durum = yanit.status;
    throw hata;
  }
  return veri;
}

export function sorguMetni(parametreler) {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(parametreler)) {
    if (Array.isArray(v)) v.forEach((x) => s.append(k, x));
    else if (v !== undefined && v !== null && v !== "") s.append(k, v);
  }
  const metin = s.toString();
  return metin ? `?${metin}` : "";
}
