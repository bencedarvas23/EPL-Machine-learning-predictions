// Gemeinsame Bausteine der LED-Anzeigen: Vereinsfarben, laufende Ziffern und die kleine Anzeige in den Spielkarten.
export const STRAHL = {
  "Arsenal": "#ff3030", "Aston Villa": "#ff2f78", "Bournemouth": "#ff2f2a", "Brentford": "#ff3434", "Brighton": "#2f8bff", "Chelsea": "#3a6bff", "Coventry": "#58b7ff",
  "Crystal Palace": "#4a78ff", "Everton": "#3b62ff", "Fulham": "#e4e8f2", "Hull": "#ff9320", "Ipswich": "#3f7dff", "Leeds": "#6f9dff", "Liverpool": "#ff2a3c",
  "Man City": "#7cc4ff", "Man United": "#ff3524", "Newcastle": "#d9dee8", "Nott'm Forest": "#ff2a2a", "Sunderland": "#ff3a3a", "Tottenham": "#a4b2f0",
};
export const farbe = (team) => STRAHL[team] ?? "#c9ccd6";
export const GOLD = "#ffcf87";
export const RUHIG = matchMedia("(prefers-reduced-motion: reduce)");
export const klemme = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const schrift = (px) => `800 ${px}px "Sofia Sans Condensed", "Arial Narrow", sans-serif`;

// Zwei Walzen mit Ziffern, die auslaufen und zum Zeitpunkt `halt` mit einem Flackern einrasten
export function walzen(g, wert, x, y, px, ton, t, halt, platz, kraft = 1, ruhig = false) {
  wert = Math.min(99, wert);
  g.font = schrift(px); px *= Math.min(1, platz / (g.measureText("0").width * 2.12 + px * 0.42));
  const ziffern = [Math.floor(wert / 10), wert % 10]; g.font = schrift(px);
  const w = Math.ceil(g.measureText("0").width * 1.04), hoch = px * 0.8, seit = t - halt;
  const flackern = (!ruhig && seit > 0 && seit < 0.55 && Math.floor(seit * 26) % 2 ? 0.25 : 1) * kraft, pz = px * 0.5;
  g.textAlign = "center"; g.textBaseline = "alphabetic"; g.font = schrift(pz);
  const pb = g.measureText("%").width, ganz = 2 * w + pb + px * 0.05, links = x - ganz / 2;
  g.font = schrift(px); g.globalAlpha = flackern; g.fillStyle = ton;
  ziffern.forEach((z, i) => {
    if (!i && !z && seit > 0) return; // keine führende Null
    const rest = klemme((halt - t - (i ? 0 : 0.35)) / 2.2), v = z + Math.round(18 + i * 14) * rest ** 1.6, k = ((v % 10) + 10) % 10, n = Math.floor(k), o = k - n;
    g.save(); g.beginPath(); g.rect(links + i * w, y - hoch, w, hoch * 1.08); g.clip();
    for (const s of [0, 1]) g.fillText(String((n + s) % 10), links + (i + 0.5) * w, y + (o - s) * px * 0.92);
    g.restore();
  });
  g.font = schrift(pz); g.globalAlpha = flackern * (seit > 0 ? 1 : 0.25); g.fillText("%", links + 2 * w + px * 0.05 + pb / 2, y - hoch + pz * 0.78 - 1);
  if (!ruhig && seit > 0 && seit < 0.22) { g.globalAlpha = (1 - seit / 0.22) * 0.75; g.fillStyle = "#fff"; g.fillRect(links - 3, y - hoch - 2, ganz + 6, hoch + 5); }
  g.globalAlpha = 1;
}

// Die kompakte Tafel eines Spiels. Wappen und kleine Schrift liegen als normales HTML vor dem Bildschirm, Uhrzeit und Zahlen leuchten.
// Sie läuft einmal durch, sobald sie ins Bild kommt, und steht danach still.
// Das Licht im Hintergrund besteht aus Leuchtdioden. Die Schrift liegt in der vollen Auflösung des Bildschirms darüber,
// sonst wäre sie auf Monitoren ohne feine Auflösung unscharf.
const HALT = [0.9, 1.7, 1.3];
const leer = (b, h) => Object.assign(document.createElement("canvas"), { width: b, height: h });
export function kleineTafel(leinwand, { heim, gast, p, zeit, eingetreten = null }) {
  const aus = leinwand.getContext("2d"), schirm = leinwand.parentElement, hoechste = p ? Math.max(...p) : 1, farben = [farbe(heim), GOLD, farbe(gast)];
  let breite = 0, hoch = 0, raster = 0, mass, grund, schein, klein, g, dunst, punkte, feine, start = null, fertig = RUHIG.matches;

  // Licht in der Vereinsfarbe, das von aussen hereinfällt. Es reicht umso weiter, je grösser die Chance ist.
  function licht(i, t) {
    const links = i === 0, weit = breite * (0.24 + 0.4 * (p?.[i] ?? 0.2)) * klemme(t / 0.7), x0 = links ? 0 : breite, x1 = links ? weit : breite - weit;
    const v = schein.createLinearGradient(x0, 0, x1, 0), kraft = p?.[i] === hoechste ? 0.8 : 0.45, s = hoch * 0.3;
    v.addColorStop(0, farben[i]); v.addColorStop(1, `${farben[i]}00`);
    schein.globalAlpha = kraft * 0.62; schein.fillStyle = v; schein.fillRect(0, 0, breite, hoch);
    // schräge Streifen wie auf der grossen Tafel
    schein.globalAlpha = kraft * 0.3;
    for (let x = -hoch * 0.6; x < breite; x += s) { schein.beginPath(); schein.moveTo(x, hoch); schein.lineTo(x + s * 0.45, hoch); schein.lineTo(x + s * 0.45 + hoch * 0.55, 0); schein.lineTo(x + hoch * 0.55, 0); schein.fill(); }
    if (eingetreten === i) { schein.globalAlpha = 1; schein.fillRect(0, hoch - 2, breite, 2); }
    schein.globalAlpha = 1;
  }

  function male(t) {
    if (!breite) return;
    const { m, q, seite, mitte, unten, uhr } = mass, W = leinwand.width, H = leinwand.height;
    schein.globalAlpha = 1; schein.fillStyle = "#000"; schein.fillRect(0, 0, breite, hoch); g.clearRect(0, 0, breite, hoch);
    licht(0, t); licht(2, t);
    g.textAlign = "center"; g.textBaseline = "alphabetic"; g.globalAlpha = klemme((t - 0.1) / 0.5); g.fillStyle = "#fff"; g.font = schrift(uhr.px);
    const w = g.measureText(zeit).width; if (w > 2 * mitte) g.font = schrift((uhr.px * 2 * mitte) / w);
    g.fillText(zeit, m, uhr.y); g.globalAlpha = 1;
    if (p) {
      walzen(g, Math.round(100 * p[0]), q, unten, mass.gross, "#fff", t, HALT[0], seite - 3, p[0] === hoechste ? 1 : 0.85);
      walzen(g, Math.round(100 * p[2]), breite - q, unten, mass.gross, "#fff", t, HALT[2], seite - 3, p[2] === hoechste ? 1 : 0.85);
      walzen(g, Math.round(100 * p[1]), m, unten, mass.gross * 0.72, GOLD, t, HALT[1], 2 * mitte - 1);
    }
    if (eingetreten === 1) { g.fillStyle = GOLD; g.fillRect(m - mitte + 2, hoch - 2, 2 * mitte - 4, 2); }
    // Punkte: das Licht mit dem Raster ausstanzen, die Schrift nur leicht und auf groben Bildschirmen gar nicht
    aus.globalCompositeOperation = "copy"; aus.globalAlpha = 1; aus.drawImage(grund, 0, 0);
    aus.globalCompositeOperation = "destination-in"; aus.fillStyle = punkte; aus.fillRect(0, 0, W, H);
    // Lichtschein: stark verkleinert und weich wieder gross
    const d = dunst.getContext("2d"); d.imageSmoothingQuality = "high"; d.drawImage(grund, 0, 0, dunst.width, dunst.height); d.drawImage(klein, 0, 0, dunst.width, dunst.height);
    aus.globalCompositeOperation = "lighter"; aus.imageSmoothingEnabled = true; aus.imageSmoothingQuality = "high"; aus.globalAlpha = 0.34; aus.drawImage(dunst, 0, 0, W, H); aus.globalAlpha = 1;
    if (feine) { g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "destination-in"; g.fillStyle = feine; g.fillRect(0, 0, W, H); g.restore(); }
    aus.globalCompositeOperation = "source-over"; aus.drawImage(klein, 0, 0);
    aus.globalAlpha = 1; aus.globalCompositeOperation = "destination-over"; aus.fillStyle = "#08080a"; aus.fillRect(0, 0, W, H);
  }
  const schritt = (jetzt) => {
    start ??= jetzt; const t = (jetzt - start) / 1000;
    male(t); if (t < 2.4) requestAnimationFrame(schritt); else { fertig = true; male(60); }
  };
  // Die Aufteilung wird in CSS-Pixeln berechnet und dann auf das Raster der Leuchtdioden umgerechnet
  new ResizeObserver(([e]) => {
    const dpr = devicePixelRatio || 1, r = Math.max(2, Math.round(1.5 * dpr)), punkt = r / dpr, neu = Math.floor(e.contentRect.width / punkt);
    if (neu < 40 || (neu === breite && r === raster)) return;
    const w = neu * punkt, mitte = Math.max(24, w * 0.135), seite = w / 2 - mitte, gr = Math.min(76, seite - 6), name = 9 + gr + 3, gross = Math.min(42, seite * 0.66), unten = name + 32 + gross * 0.8, h = unten + 9;
    breite = neu; hoch = Math.round(h / punkt); raster = r; leinwand.width = breite * r; leinwand.height = hoch * r;
    leinwand.style.cssText = `width:${w}px;height:${hoch * punkt}px`;
    const x = (v) => v / punkt;
    mass = { m: breite / 2, q: x(seite / 2 + 1), seite: x(seite), mitte: x(mitte), unten: Math.round(x(unten)), gross: x(gross), uhr: { px: x(Math.min(28, mitte)), y: Math.round(x(9 + gr / 2 + 13)) } };
    const ebene = () => { const c = leer(breite * r, hoch * r); c.getContext("2d").scale(r, r); return c; };
    grund = ebene(); schein = grund.getContext("2d"); klein = ebene(); g = klein.getContext("2d"); dunst = leer(Math.ceil(breite / 5), Math.ceil(hoch / 5));
    const muster = (zwischen) => { const kachel = leer(r, r), k = kachel.getContext("2d"); k.fillStyle = `rgb(0 0 0 / ${zwischen})`; k.fillRect(0, 0, r, r); k.fillStyle = "#000"; k.beginPath(); k.arc(r / 2, r / 2, r * 0.48, 0, 7); k.fill(); return aus.createPattern(kachel, "repeat"); };
    for (const [n, v] of Object.entries({ mitte: seite / 2 + 1, gr, name, seite: seite - 4, datum: 9 + gr / 2 - 26, remis: unten - gross * 0.6 - 21, zahl: unten - gross * 0.8 })) schirm.style.setProperty(`--${n}`, `${v}px`);
    // Lange Namen etwas kleiner setzen, damit das längste Wort in die Spalte passt
    for (const n of schirm.querySelectorAll(".name")) {
      n.style.fontSize = ""; const px = parseFloat(getComputedStyle(n).fontSize); g.font = schrift(px);
      const lang = Math.max(...n.textContent.split(" ").map((wort) => g.measureText(wort).width)), platz = seite - 6;
      if (lang > platz) n.style.fontSize = `${(px * platz) / lang}px`;
    }
    punkte = muster(0.2); feine = r > 2 ? muster(0.7) : null; male(fertig ? 60 : 0);
  }).observe(schirm.parentElement);
  const waechter = new IntersectionObserver(([e]) => {
    if (!e.isIntersecting) return;
    waechter.disconnect(); if (!fertig) requestAnimationFrame(schritt);
  }, { threshold: 0.5 });
  waechter.observe(leinwand);
}
