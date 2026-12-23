// Leuchttafeln als 3D-Objekte: die grosse Anzeigetafel im Stadion und die zehn Spieltafeln in der Kabine.
// Jede Tafel zeichnet ein kleines Bild. Der Shader macht daraus Punkt für Punkt Leuchtdioden.
import * as THREE from "./lib/three.module.min.js";
import { GOLD, RUHIG, farbe, klemme, schrift, walzen } from "./led.js";
import { sag } from "./sprache.js";

export const stufe = (a, b, x) => { const t = klemme((x - a) / (b - a)); return t * t * (3 - 2 * t); };

const HALT = [1.9, 3.3, 2.6]; // Heim, Unentschieden, Gast
const WECHSEL = 0.9; // Sekunden, in denen ein Spiel hinaus- und das nächste hereingleitet

const VERTEX = "varying vec2 v; void main(){ v=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }";
const LED = `uniform sampler2D bild; uniform vec2 zahl; uniform float uhr,an,fein; varying vec2 v; void main(){ vec2 z=v*zahl, i=floor(z), f=fract(z)-.5; float w=max(fwidth(z.x),fwidth(z.y)), fern=smoothstep(.28,.6,w);
  vec3 c=mix(textureLod(bild,(i+.5)/zahl,fein).rgb,texture2D(bild,v).rgb,fern); c=max(vec3(0.),mix(vec3(dot(c,vec3(.3,.59,.11))),c,1.4));
  vec3 hof=textureLod(bild,v,2.2+fein).rgb*.55+textureLod(bild,v,4.+fein).rgb*.45; float d=length(f); float punkt=mix(smoothstep(.44+w*.5,.3-w*.5,d),.62,fern);
  float zeile=.93+.07*sin(i.y*.7-uhr*9.)*(1.-fern); vec3 aus=c*punkt*1.95*zeile+c*c*exp(-d*d*16.)*.3+hof*.05+vec3(.01,.01,.012)*(.5+punkt); gl_FragColor=vec4(aus*an+vec3(.012),1.); }`;
const SCHEIN = "uniform sampler2D bild; uniform float an; varying vec2 v; void main(){ vec2 q=(v-.5)*1.9; vec2 k=clamp(q,-.47,.47); float d=length((q-k)*vec2(1.6,1.)); vec3 c=textureLod(bild,k*.9+.5,5.).rgb+textureLod(bild,k*.6+.5,6.).rgb; gl_FragColor=vec4(min(vec3(1.),c*an*.3*exp(-d*6.5)*smoothstep(.5,.3,max(abs(v.x-.5),abs(v.y-.5)))),1.); }";
const PLUS = { transparent: true, depthWrite: false, depthTest: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcColorFactor };

// Bild, Leuchtdioden und Lichtschein. `punkte` ist die Zahl der Leuchtdioden, `fein` die Bildpunkte je Diode als Zweierpotenz.
function leuchtbild(b, h, punkte, fein) {
  const c = document.createElement("canvas"); c.width = punkte[0] * 2 ** fein; c.height = punkte[1] * 2 ** fein;
  const g = c.getContext("2d"); g.scale(2 ** fein, 2 ** fein);
  const bild = new THREE.CanvasTexture(c); bild.minFilter = THREE.LinearMipmapLinearFilter; bild.magFilter = THREE.LinearFilter; bild.anisotropy = 8;
  const u = { bild: { value: bild }, zahl: { value: new THREE.Vector2(...punkte) }, uhr: { value: 0 }, an: { value: 0 }, fein: { value: fein } };
  const led = new THREE.Mesh(new THREE.PlaneGeometry(b, h), new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERTEX, fragmentShader: LED, depthTest: false }));
  const schein = new THREE.Mesh(new THREE.PlaneGeometry(b * 1.9, h * 1.9), new THREE.ShaderMaterial({ ...PLUS, uniforms: u, vertexShader: VERTEX, fragmentShader: SCHEIN }));
  schein.renderOrder = 1; led.renderOrder = 3;
  const netz = new THREE.Group(); netz.add(schein, led);
  return { g, bild, u, netz, schein };
}

function passend(g, wort, px, platz) { g.font = schrift(px); const w = g.measureText(wort).width; if (w > platz) g.font = schrift((px * platz) / w); }

// Licht und bewegte Schrägen in der Vereinsfarbe. Beides kommt von aussen und wird zur Mitte hin schwarz.
function streifen(g, x0, x1, y0, y1, ton, uhr, s, kraft) {
  const h = y1 - y0, v = g.createLinearGradient(s > 0 ? x0 : x1, 0, s > 0 ? x1 : x0, 0); v.addColorStop(0, ton); v.addColorStop(1, `${ton}14`);
  g.save(); g.beginPath(); g.rect(x0, y0, x1 - x0, h); g.clip(); g.fillStyle = v; g.globalAlpha = Math.min(1, 0.34 * kraft); g.fillRect(x0, y0, x1 - x0, h); g.globalAlpha = Math.min(1, 0.22 * kraft);
  for (let x = x0 - h * 2 - 40 + ((uhr * 16 * s) % 40); x < x1 + 40; x += 40) { g.beginPath(); g.moveTo(x, y1); g.lineTo(x + 18, y1); g.lineTo(x + 18 + h * 0.6, y0); g.lineTo(x + h * 0.6, y0); g.fill(); }
  g.restore();
}
// Die 3D-Wappen der Karten laufen als Bild über die Leuchtdioden und drehen sich dabei langsam
const bilder = new Map(), wartend = new Set();
export function lade(dateien) {
  for (const d of dateien) if (d && !bilder.has(d)) { const b = new Image(); b.onload = () => wartend.forEach((f) => f()); b.src = d; bilder.set(d, b); }
}
export const beiNeuemBild = (f) => wartend.add(f);
function wappen(g, datei, x, y, gr, uhr, s) {
  if (!datei) return;
  lade([datei]); const b = bilder.get(datei); if (!b.complete || !b.naturalWidth) return;
  const ansicht = 10 + Math.round(s * (RUHIG.matches ? 3 : 2 + 6 * Math.sin(uhr * 0.7)));
  g.imageSmoothingQuality = "high"; g.drawImage(b, ansicht * 240, 0, 240, 240, x - gr / 2, y, gr, gr);
}

export function grosseTafel(breite) {
  const B = 284, H = 171, { g, bild, u, netz } = leuchtbild(breite, (breite * H) / B, [B, H], 0);
  let spiel = null, alt = null, seitWann = 0, richtung = 1;
  // `lauf` ist die Zeit der Ziffern. Beim automatischen Wechsel ist alles andere sofort da und die Ziffern rollen ohne Flackern aus.
  function inhalt(spiel, t, uhr, lauf, ruhig) {
    const [h, , a] = spiel.p, fH = farbe(spiel.heim), fG = farbe(spiel.gast), z = spiel.p.map((x) => Math.round(x * 100)), fav = h > a ? 0 : 2;
    g.globalAlpha = 1; g.fillStyle = "#000"; g.fillRect(0, 0, B, H);
    const ein = stufe(0.35, 0.8, t), kraft = (i) => (t > 3.8 ? (i === fav ? 1.25 + 0.35 * Math.sin(uhr * 2.6) : 0.7) : 1) * ein;
    // Drei Spalten: Heim, Mitte mit Anpfiff und Remis, Gast
    const f = { s: 39, gr: 86, name: 21, zahl: 60, remis: 40, klein: 14, zeit: 28, rand: 10 };
    const m = B / 2, q = (m - f.s) / 2, platz = m - f.s - f.rand, unten = H - 9, nameY = unten - f.zahl * 0.8 - 9;
    g.textBaseline = "alphabetic"; g.textAlign = "center";
    streifen(g, 0, m - f.s - 1, 0, H, fH, uhr, 1, kraft(0)); streifen(g, m + f.s + 1, B, 0, H, fG, uhr, -1, kraft(2));
    const oben = (nameY - f.name * 0.8 - f.gr) / 2 + 1, weg = (1 - stufe(0.35, 1.1, t)) * 60;
    g.globalAlpha = ein; wappen(g, spiel.bilder?.[0], q - weg, oben, f.gr, uhr, 1); wappen(g, spiel.bilder?.[1], B - q + weg, oben, f.gr, uhr, -1);
    g.fillStyle = "#fff";
    passend(g, spiel.heim.toUpperCase(), f.name, platz); g.fillText(spiel.heim.toUpperCase(), q - (1 - ein) * 70, nameY);
    passend(g, spiel.gast.toUpperCase(), f.name, platz); g.fillText(spiel.gast.toUpperCase(), B - q + (1 - ein) * 70, nameY);
    passend(g, spiel.zeit, f.zeit, 2 * f.s - 4); g.fillText(spiel.zeit, m, oben + f.gr / 2 + f.zeit * 0.62);
    g.fillStyle = GOLD; g.globalAlpha = 0.8 * ein; if (spiel.spieltag) { passend(g, sag(`${spiel.spieltag}. SPIELTAG`, `MATCHWEEK ${spiel.spieltag}`), f.klein, 2 * f.s - 4); g.fillText(sag(`${spiel.spieltag}. SPIELTAG`, `MATCHWEEK ${spiel.spieltag}`), m, oben + f.klein * 0.9); }
    passend(g, spiel.datum.toUpperCase(), f.klein, 2 * f.s - 4); g.fillText(spiel.datum.toUpperCase(), m, oben + f.gr / 2 - f.zeit * 0.3);
    g.globalAlpha = ein; passend(g, sag("REMIS", "DRAW"), f.name, 2 * f.s - 6); g.fillText(sag("REMIS", "DRAW"), m, nameY + 4); g.globalAlpha = 1;
    walzen(g, z[0], q, unten, f.zahl, "#fff", lauf, HALT[0], platz, 1, ruhig); walzen(g, z[1], m, unten, f.remis, GOLD, lauf, HALT[1], 2 * f.s - 4, 1, ruhig); walzen(g, z[2], B - q, unten, f.zahl, "#fff", lauf, HALT[2], platz, 1, ruhig);
  }
  function male(t, uhr) {
    const seit = uhr - seitWann, e = alt ? stufe(0, WECHSEL, seit) : 1;
    if (e < 1) { g.save(); g.translate(-e * B * richtung, 0); inhalt(alt, 60, uhr, 60, true); g.restore(); }
    g.save(); g.translate((1 - e) * B * richtung, 0); if (alt) inhalt(spiel, 60, uhr, seit * 2.8, true); else inhalt(spiel, t, uhr, t, false); g.restore();
    if (t > 4.2) { const l = ((uhr * 0.22) % 1.6) * (B + H) - 20; g.globalAlpha = 0.07; g.fillStyle = "#fff"; g.beginPath(); g.moveTo(l, 0); g.lineTo(l + 10, 0); g.lineTo(l + 10 - H * 0.5, H); g.lineTo(l - H * 0.5, H); g.fill(); g.globalAlpha = 1; }
    if (t < 0.5) for (let i = 0; i < 26; i++) { g.globalAlpha = 0.5 * Math.random(); g.fillStyle = i % 2 ? "#fff" : GOLD; g.fillRect(Math.random() * B - 20, Math.floor(Math.random() * H), Math.random() * B, 1); }
    g.globalAlpha = 1; bild.needsUpdate = true;
  }
  return {
    netz,
    spiel(s) { spiel = s; alt = null; },
    wechsle(s, wann, dir) { alt = spiel; spiel = s; seitWann = wann; richtung = dir; },
    bild(t, uhr) {
      if (!spiel) return;
      male(t, uhr); u.uhr.value = uhr % 1000; u.an.value = t < 0.5 ? (Math.sin(t * 90) > -0.2 ? stufe(0, 0.4, t) : 0.1) : 1;
    },
  };
}

// Eine Spieltafel in der Kabine, hochkant an der Stelle eines Trikots
export function platzTafel(b, h) {
  const B = 166, H = 220, { g, bild, u, netz, schein } = leuchtbild(b, h, [B, H], 1);
  const rahmen = new THREE.Mesh(new THREE.PlaneGeometry(b + 0.09, h + 0.09), new THREE.MeshBasicMaterial({ color: "#0b0a0e", depthTest: false }));
  rahmen.renderOrder = 2; schein.visible = false; netz.add(rahmen);
  let spiel = null, start = null, licht = 0;
  function male(t, uhr) {
    g.globalAlpha = 1; g.fillStyle = "#000"; g.fillRect(0, 0, B, H);
    const m = B / 2, q = 41, p = spiel.p, ein = stufe(0, 0.5, t), hoechste = p ? Math.max(...p) : 1, kraft = (i) => (p?.[i] === hoechste ? 1.5 : 0.85) * ein;
    streifen(g, 0, m - 4, 0, H, farbe(spiel.heim), uhr, 1, kraft(0)); streifen(g, m + 4, B, 0, H, farbe(spiel.gast), uhr, -1, kraft(2));
    g.textAlign = "center"; g.textBaseline = "alphabetic"; g.globalAlpha = ein;
    g.fillStyle = GOLD; passend(g, spiel.datum, 17, 100); g.fillText(spiel.datum, m, 20);
    g.fillStyle = "#fff"; passend(g, spiel.zeit, 30, 90); g.fillText(spiel.zeit, m, 46);
    wappen(g, spiel.bilder[0], q, 51, 73, uhr, 1); wappen(g, spiel.bilder[1], B - q, 51, 73, uhr, -1);
    g.globalAlpha = ein; g.fillStyle = "#fff"; passend(g, spiel.heim, 20, 77); g.fillText(spiel.heim, q, 144); passend(g, spiel.gast, 20, 77); g.fillText(spiel.gast, B - q, 144);
    if (!p) { g.fillStyle = GOLD; g.font = schrift(22); g.fillText(sag("Kein Tipp", "No prediction"), m, 192); }
    else {
      g.fillStyle = GOLD; g.font = schrift(14); g.fillText(sag("Remis", "Draw"), m, 178);
      const z = p.map((x) => Math.round(100 * x)), T = [0.9, 1.7, 1.3];
      walzen(g, z[0], 31, 206, 46, "#fff", t, T[0], 58, p[0] === hoechste ? 1 : 0.85); walzen(g, z[2], B - 31, 206, 46, "#fff", t, T[2], 58, p[2] === hoechste ? 1 : 0.85); walzen(g, z[1], m, 206, 28, GOLD, t, T[1], 38);
      if (spiel.eingetreten != null) { g.globalAlpha = 1; g.fillStyle = [farbe(spiel.heim), GOLD, farbe(spiel.gast)][spiel.eingetreten]; g.fillRect([4, m - 21, B - 62][spiel.eingetreten], 213, [58, 42, 58][spiel.eingetreten], 4); }
    }
    g.globalAlpha = 1; bild.needsUpdate = true;
  }
  return {
    netz, schein, u,
    zeige(s) { spiel = s; start = null; netz.visible = Boolean(s); },
    nochmal(uhr) { start = uhr; },
    /** `an` ist die Helligkeit, `lebt` heisst: Wappen und Streifen bewegen sich weiter */
    bild(uhr, an, lebt) {
      if (!spiel) return;
      if (an > 0.3) start ??= uhr; else if (an === 0) start = null;
      const t = start === null ? 0 : RUHIG.matches ? 60 : uhr - start;
      if (lebt || t < 2.6 || licht !== an) male(t, lebt ? uhr : 0);
      licht = an; u.an.value = an; u.uhr.value = uhr % 1000;
    },
    neu() { if (spiel) male(60, 0); },
  };
}
