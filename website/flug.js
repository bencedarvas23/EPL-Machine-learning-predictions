// Der Flug durchs Stadion: Drohnenblick, Rasen mit grosser Tafel, Spielertunnel, Kabine mit den Spielen.
// Die Einzelbilder sind vorgerechnet und folgen dem Scrollen, die Zwischenbilder entstehen live. Die Tafeln sind echte 3D-Objekte und
// sitzen dank der mitgelieferten Kamerawerte in jedem Bild an der richtigen Stelle.
import * as THREE from "./lib/three.module.min.js";
import { RUHIG, farbe, klemme, schrift } from "./led.js";
import { flutlicht } from "./flutlicht.js";
import { EN, sag } from "./sprache.js";
import { zwischenbild } from "./zwischenbild.js";
import { beiNeuemBild, grosseTafel, platzTafel, stufe } from "./tafel.js";

const BODEN = 1; // Höhe des Kabinenbodens im 3D-Modell
const mische = (a, b, t) => a + (b - a) * t;
const FORMATE = { quer: { ordner: "flug/quer/", seite: 16 / 9 }, hoch: { ordner: "flug/hoch/", seite: 480 / 1040 } };

// Ab diesem Bild ist das Schriftband der Kabine zu sehen. Der Satz steckt im Bild, die englische Seite nimmt darum eigene.
const bandEn = (i) => (EN && i >= 127 ? "en-" : "");

// Lädt die Einzelbilder vom Groben zum Feinen, danach die Tiefenkarten (je acht in einer Datei). So ist der Flug früh ganz da und wird dann immer weicher.
function bildfolge(anzahl, wichtig, melde, tiefen) {
  const daten = new Map(), karten = new Map(), fertig = new Map(), offen = new Set(); let ordner = null, lauf = 0;
  const rang = (i) => (wichtig.includes(i) || i % 8 === 0 ? 0 : i % 4 === 0 ? 1 : i % 2 === 0 ? 2 : 3);
  const reihe = Array.from({ length: anzahl }, (_, i) => i).sort((a, b) => rang(a) - rang(b) || a - b);
  const schliesse = (b) => { b.farbe.close(); b.tiefe?.close(); };
  async function lade(neu) {
    if (neu === ordner) return;
    ordner = neu; const mein = ++lauf, rest = [...reihe.map((i) => [i, "", daten]), ...reihe.filter((i) => i % 8 === 0 && tiefen(i)).map((i) => [i, "tiefe-", karten])];
    daten.clear(); karten.clear(); fertig.forEach(schliesse); fertig.clear(); offen.clear();
    const arbeite = async () => {
      while (rest.length && mein === lauf) {
        const [i, art, ablage] = rest.shift();
        // Fehlt ein Bild, springt das nächstgelegene ein
        try { const a = await fetch(neu + (art ? `${art}${String(i / 8).padStart(2, "0")}.json` : `${bandEn(i)}${String(i).padStart(3, "0")}.webp`)); if (!a.ok) throw new Error(a.status); const b = art ? await a.json() : [await a.blob()]; if (mein === lauf) { b.forEach((x, n) => ablage.set(i + n, x)); melde(); } } catch (fehler) { console.warn(`Bild ${art}${i} des Flugs fehlt.`, fehler); }
      }
    };
    await Promise.all(Array.from({ length: 6 }, arbeite));
  }
  function naechstes(i, menge) { for (let d = 0; d < anzahl; d++) { if (menge.has(i - d)) return i - d; if (menge.has(i + d)) return i + d; } return null; }
  // Entpackt nur die Bilder rund um die aktuelle Stelle, damit der Speicher klein bleibt
  function entpacke(i, richtung) {
    for (const k of fertig.keys()) if (Math.abs(k - i) > 10) { schliesse(fertig.get(k)); fertig.delete(k); }
    for (let n = 0; n < 9 && offen.size < 4; n++) {
      const k = i + (n < 6 ? n : 5 - n) * richtung, da = fertig.get(k);
      if (!daten.has(k) || offen.has(k) || (da && (da.tiefe || !karten.has(k)))) continue;
      offen.add(k); const mein = lauf;
      Promise.all([da?.farbe ?? createImageBitmap(daten.get(k)), karten.has(k) ? createImageBitmap(new Blob([Uint8Array.from(atob(karten.get(k)), (c) => c.charCodeAt(0))], { type: "image/webp" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" }) : null])
        .then(([farbe, tiefe]) => { const b = { farbe, tiefe }; if (mein === lauf && (!da || fertig.get(k) === da)) { fertig.set(k, b); melde(); } else if (da) tiefe?.close(); else schliesse(b); })
        .catch(() => { (da ? karten : daten).delete(k); }).finally(() => { if (mein === lauf) offen.delete(k); });
    }
  }
  return {
    lade,
    /** Die beiden fertigen Bilder links und rechts der Stelle s. Liegen sie zu weit auseinander, nur das nächste. */
    hole(s, richtung) {
      const da = naechstes(Math.round(s), daten); if (da === null) return null; entpacke(da, richtung);
      let a = Math.floor(s), b = Math.ceil(s); while (a >= 0 && !fertig.has(a)) a--; while (b < anzahl && !fertig.has(b)) b++;
      if (a >= 0 && b < anzahl && b - a <= 2 && (a === b || (fertig.get(a).tiefe && fertig.get(b).tiefe))) return [a, fertig.get(a), b, fertig.get(b)];
      const k = naechstes(Math.round(s), fertig); return k === null ? null : [k, fertig.get(k), k, fertig.get(k)];
    },
  };
}

// Lichtstimmung über den vorgerechneten Bildern: nachgeschärft, Lampen mit Lichthof, im Stadion Abend statt Mittag,
// in der Kabine helles Licht. Das weisse Flutlicht vom Dach erhellt Ränge und Rasen, die grosse Tafel gibt einen Hauch der Vereinsfarben dazu.
const LICHT = `uniform sampler2D bild; uniform vec4 lage,ort; uniform vec2 punkt; uniform vec3 links,rechts; uniform float hell,abend,kabine,schein,flut,seite,anfang; varying vec2 v;
  float grau(vec3 c){ return dot(c,vec3(.3,.59,.11)); }
  void main(){ vec2 q=lage.xy+v*lage.zw; vec3 c=textureLod(bild,q,0.).rgb;
    vec3 um=(textureLod(bild,q+vec2(punkt.x,0.),0.).rgb+textureLod(bild,q-vec2(punkt.x,0.),0.).rgb+textureLod(bild,q+vec2(0.,punkt.y),0.).rgb+textureLod(bild,q-vec2(0.,punkt.y),0.).rgb)*.25;
    c=max(vec3(0.),c+(c-um)*.7);
    c=max(vec3(0.),c-anfang*vec3(.08,.04,.068)*mix(1.15,.4,smoothstep(0.,.8,v.y))*(1.-grau(c))); // weniger Dunst, wie im Film davor
    vec3 weit=textureLod(bild,q,3.).rgb*.5+textureLod(bild,q,4.6).rgb*.5; vec3 hof=weit*smoothstep(.55,1.,grau(weit));
    vec2 m=(v-.5)*vec2(min(seite,1.6)/1.6,1.); float rand=dot(m,m);
    float rot=smoothstep(.12,.4,c.r-max(c.g,c.b)*1.35), gruen=smoothstep(.02,.14,c.g-max(c.r,c.b)), blau=smoothstep(.05,.2,c.b-max(c.r*.95,c.g)), warm=smoothstep(.03,.12,c.r-c.b)*smoothstep(.42,.6,c.g)*(1.-rot)*(1.-gruen)*smoothstep(ort.y+ort.w*.62,ort.y+ort.w*.46,v.y);
    vec3 a=pow(c,vec3(1.62,1.5,1.36))*vec3(.74,.8,.84); a=mix(vec3(grau(a)),a,1.04)*(1.12-rand*1.6); a+=hof*.35;
    vec2 d=max(abs(v-ort.xy)-ort.zw,0.)*vec2(seite,1.); float nah=exp(-length(d)*4.2)*schein; a+=(c*(.55-gruen*.2)+.01)*mix(links,rechts,smoothstep(ort.x-ort.z,ort.x+ort.z,v.x))*nah;
    a+=pow(c,vec3(1.3))*vec3(.9,1.,1.04)*flut*(.3+.3*gruen)*(1.-rand*.95);
    a=mix(vec3(grau(a)),a,1.-.12*rot); a=mix(a,(1.-exp(-a*1.5))*.94,flut);
    // Beton neutral statt rosa, Schatten kühl, Banden und Logen leuchten
    float stein=(1.-rot)*(1.-gruen)*(1.-blau); a=mix(a,grau(a)*vec3(.95,1.,1.06),stein*(.62*flut+.8*(1.-flut))); a+=c*c*vec3(.35,.3,.75)*blau*flut*.8; a+=pow(c,vec3(1.8))*vec3(1.05,.66,.3)*warm*flut*.75;
    a=mix(a,a*a*(3.-2.*a),.38*flut); a+=vec3(.0,.006,.018)*flut*(1.-grau(a));
    // Lampen am Dach: Lichthof und feine waagrechte Streifen
    #define HELL(s,l) min(min(textureLod(bild,s,l).r,textureLod(bild,s,l).g),textureLod(bild,s,l).b)
    float strich=0.; for(int i=1;i<=5;i++){ float w=float(i)*.0085*lage.z; strich+=(max(HELL(q+vec2(w,0.),2.)-.7,0.)+max(HELL(q-vec2(w,0.),2.)-.7,0.))*(1.-float(i)*.16); }
    float lampe=max(HELL(q,1.5)-.62,0.)*2.4+max(HELL(q,3.2)-.36,0.)*1.4+max(HELL(q,4.6)-.24,0.)*.9, dach=smoothstep(ort.y-ort.w*.55,ort.y-ort.w*1.02,v.y); a+=(lampe+strich*.9)*vec3(.86,.94,1.1)*dach*flut;
    c=mix(c,a,abend);
    vec3 k=pow(c,vec3(1.5,1.47,1.4)); k=mix(vec3(grau(k)),k,1.18)*vec3(1.36,1.35,1.27)*(1.04-rand*.3); k=mix(k,1.-exp(-k*1.9),.45); k+=weit*smoothstep(.8,1.,grau(weit))*.06;
    c=mix(c,k,kabine); gl_FragColor=vec4(max(c,0.)*hell,1.); }`;

export async function flug({ leinwand, kamerawerte, beimStart, freigabe }) {
  await document.fonts.load(schrift(40)).catch(() => {});
  const { bilder, landung, kabine, gross, plaetze } = kamerawerte, N = bilder.length;
  const renderer = new THREE.WebGLRenderer({ canvas: leinwand, antialias: true, powerPreference: "high-performance" });
  renderer.autoClear = false;
  const raum = new THREE.Scene(), kamera = new THREE.PerspectiveCamera(50, 1, 0.1, 2000); kamera.up.set(0, 0, 1);

  // Das Filmbild füllt die Fläche wie object-fit: cover
  const textur = new THREE.Texture(); textur.magFilter = THREE.LinearFilter; textur.minFilter = THREE.LinearMipmapLinearFilter; textur.generateMipmaps = true; textur.flipY = false;
  const u = { bild: { value: textur }, lage: { value: new THREE.Vector4(0, 0, 1, 1) }, hell: { value: 1 }, punkt: { value: new THREE.Vector2(1 / 1280, 1 / 720) }, abend: { value: 0 }, kabine: { value: 0 }, seite: { value: 1 },
    ort: { value: new THREE.Vector4(0.5, 0.5, 0.1, 0.1) }, links: { value: new THREE.Color() }, rechts: { value: new THREE.Color() }, schein: { value: 0 }, flut: { value: 0 }, anfang: { value: 0 } };
  const grund = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false,
    vertexShader: "varying vec2 v; void main(){ v=vec2(uv.x,1.-uv.y); gl_Position=vec4(position.xy,1.,1.); }", fragmentShader: LICHT }));
  grund.frustumCulled = false; grund.renderOrder = -10; raum.add(grund);

  const setze = (netz, m, w) => { // Fläche mit Mitte m, die in Richtung w in den Raum schaut
    const n = new THREE.Vector3(-Math.sin(w), Math.cos(w), 0), oben = new THREE.Vector3(0, 0, 1);
    netz.position.set(...m); netz.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(oben.clone().cross(n), oben, n));
  };
  const tafel = grosseTafel(gross.b); setze(tafel.netz, gross.m, 0); raum.add(tafel.netz);
  const lampen = flutlicht(gross); raum.add(lampen.gruppe);
  const tafeln = plaetze.map((p) => { const t = platzTafel(p.b, p.h); setze(t.netz, p.m, p.w); t.heim = { ort: t.netz.position.clone(), dreh: t.netz.quaternion.clone() }; t.hell = 0; raum.add(t.netz); t.netz.visible = false; return t; });

  // Die leuchtenden Tafeln spiegeln sich matt im Boden der Kabine
  const boden = new THREE.Group(); raum.add(boden);
  tafeln.forEach((t, n) => {
    const p = plaetze[n], m = new THREE.Mesh(new THREE.PlaneGeometry(p.b * 1.5, p.h * 1.5), new THREE.ShaderMaterial({ uniforms: { bild: t.u.bild, an: { value: 0 } }, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: "varying vec2 v; void main(){ v=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }",
      fragmentShader: "uniform sampler2D bild; uniform float an; varying vec2 v; void main(){ vec2 q=(v-.5)*1.5; float x=smoothstep(.72,.3,abs(q.x)), y=smoothstep(.75,-.1,q.y+.5)*smoothstep(-.75,-.45,q.y); vec2 k=clamp(q,-.46,.46)+.5; vec3 c=textureLod(bild,k,4.2).rgb*.6+textureLod(bild,k,5.4).rgb*.9; c=max(vec3(0.),mix(vec3(dot(c,vec3(.33))),c,1.7)); float m=max(c.r,max(c.g,c.b)); gl_FragColor=vec4(c/max(m,.001),min(m,1.)*an*x*y*.5); }" }));
    setze(m, [p.m[0], p.m[1], 2 * BODEN - p.m[2]], p.w); m.scale.y = -1; m.renderOrder = -5; t.spiegel = m; boden.add(m);
  });

  let format = null, breit = 1, hoch = 1, schaerfe = 1, fein = 1.25, langsam = 0, davor = 0, gezeigt = -1, stelle = 0, sichtbar = true, neu = true;
  let tafelStart = null, gemeldet = false, zoom = 0, gezoomt = null, darueber = null, aus = new Set();
  const folge = bildfolge(N, [landung, kabine], () => { neu = true; }, (i) => !!kamerawerte.tiefe?.[format]?.[i]), mitte = zwischenbild(renderer);
  const ruhebild = new Map(); // scharfe Standbilder für die beiden Stationen
  function schaerfer(i) {
    const name = `${FORMATE[format].ordner}${i === landung ? "rasen" : sag("kabine", "en-kabine")}.webp`;
    if (!ruhebild.has(name)) { ruhebild.set(name, null); fetch(name).then((a) => (a.ok ? a.blob() : Promise.reject(new Error(a.status)))).then(createImageBitmap).then((b) => { ruhebild.set(name, b); gezeigt = -1; neu = true; }).catch(() => {}); }
    return ruhebild.get(name);
  }

  // Kamerawerte an jeder Stelle, zwischen den Bildern mit einer weichen Kurve
  function werte(s) {
    const i = Math.min(N - 2, Math.floor(s)), t = s - i; if (!t) return bilder[i]; if (t === 1) return bilder[i + 1];
    const [a, b, c, d] = [Math.max(0, i - 1), i, i + 1, Math.min(N - 1, i + 2)].map((n) => bilder[n]);
    return b.map((x, n) => x + 0.5 * t * (c[n] - a[n] + t * (2 * a[n] - 5 * x + 4 * c[n] - d[n] + t * (3 * (x - c[n]) + d[n] - a[n]))));
  }
  function richteKamera(i) {
    const [x, y, z, zx, zy, zz, quer, hochkant] = werte(i), f = FORMATE[format].seite, a = breit / hoch, tan = Math.tan(((format === "quer" ? quer : hochkant) * Math.PI) / 360);
    const seite = a < f ? tan / f : tan / a; // halbe Bildhöhe im Abstand 1
    kamera.position.set(x, y, z); kamera.lookAt(zx, zy, zz); kamera.aspect = a; kamera.fov = (2 * Math.atan(seite) * 180) / Math.PI;
    kamera.clearViewOffset(); kamera.updateProjectionMatrix(); kamera.updateMatrixWorld();
    return a < f ? [(1 - a / f) / 2, 0, a / f, 1] : [0, (1 - f / a) / 2, 1, f / a];
  }
  const ecke = new THREE.Vector3();
  function flaeche(t, wo = t.heim) { // Rechteck der Tafel in Bildpunkten
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; const p = plaetze[tafeln.indexOf(t)];
    for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      ecke.set((a * p.b) / 2, (b * p.h) / 2, 0).applyQuaternion(wo.dreh).add(wo.ort).project(kamera);
      const x = ((ecke.x + 1) / 2) * breit, y = ((1 - ecke.y) / 2) * hoch; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    return { x: x0, y: y0, b: x1 - x0, h: y1 - y0 };
  }

  function groesse() {
    const b = leinwand.clientWidth, h = leinwand.clientHeight;
    if (!b || !h) return;
    breit = b; hoch = h; const neuesFormat = b / h < 0.85 ? "hoch" : "quer";
    if (neuesFormat !== format) { format = neuesFormat; gezeigt = -1; mitte.leere(); folge.lade(FORMATE[format].ordner); }
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, b > 1300 ? 1.5 : 2) * schaerfe); renderer.setSize(b, h, false); neu = true;
    api.beiGroesse?.();
  }

  // Lichtschein der grossen Tafel: Lage im Bild und die beiden Vereinsfarben, die beim Wechsel weich übergehen
  const ton = [new THREE.Color(), new THREE.Color()]; let paar = "";
  function beleuchte(kraft, dt) {
    u.schein.value = kraft; if (!kraft) return;
    const [mx, my, mz] = gross.m, a = ecke.set(mx - gross.b / 2, my, mz + gross.h / 2).project(kamera), x0 = a.x, y0 = a.y, b = ecke.set(mx + gross.b / 2, my, mz - gross.h / 2).project(kamera);
    u.ort.value.set((x0 + b.x) / 4 + 0.5, 0.5 - (y0 + b.y) / 4, Math.abs(b.x - x0) / 4, Math.abs(b.y - y0) / 4);
    const t = RUHIG.matches ? 1 : 1 - 0.02 ** dt; u.links.value.lerp(ton[0], t); u.rechts.value.lerp(ton[1], t);
  }
  const merke = (s) => { if (paar === s.heim + s.gast) return; paar = s.heim + s.gast; ton[0].setStyle(farbe(s.heim)); ton[1].setStyle(farbe(s.gast)); };

  const jetzt = () => performance.now() / 1000;
  function zeichne() {
    const uhr = jetzt(), dt = Math.min(0.05, uhr - davor); davor = uhr;
    let i = klemme(stelle) * (N - 1); for (const halt of [landung, N - 1]) if (Math.abs(i - halt) < 0.01) i = halt;
    const steht = i === landung || i === N - 1, still = steht ? schaerfer(i) : null;
    let k = i;
    if (still) {
      if (textur.image !== still) { if (textur.image && (textur.image.width !== still.width || textur.image.height !== still.height)) textur.dispose(); textur.image = still; textur.needsUpdate = true; }
      u.bild.value = textur; u.punkt.value.set(1 / still.width, 1 / still.height);
    } else {
      const paar = folge.hole(i, i >= gezeigt ? 1 : -1); if (!paar) return false;
      const [a, bildA, b, bildB] = paar; if (a === b) k = a;
      mitte.zeichne({ i: a, bild: bildA, werte: bilder[a], bereich: kamerawerte.tiefe?.[format]?.[a] }, { i: b, bild: bildB, werte: bilder[b], bereich: kamerawerte.tiefe?.[format]?.[b] }, a === b ? 0 : (i - a) / (b - a), werte(k), FORMATE[format].seite, (w) => w[format === "quer" ? 6 : 7], fein);
      u.bild.value = mitte.textur; u.punkt.value.set(1 / bildA.farbe.width, 1 / bildA.farbe.height);
    }
    gezeigt = k; const lage = richteKamera(k);

    u.seite.value = breit / hoch; u.kabine.value = stufe(kabine - 16, kabine + 2, k); u.abend.value = stufe(26, 58, k) * (1 - stufe(landung + 26, kabine - 12, k) * 0.6) * (1 - u.kabine.value);

    // Die grosse Tafel geht an, sobald der Blick auf sie frei ist
    const sichtTafel = k >= kamerawerte.freieSicht && k < kabine;
    if (sichtTafel) { tafelStart ??= uhr; if (!gemeldet) { gemeldet = true; beimStart?.(); } } else if (k < kamerawerte.freieSicht) tafelStart = null;
    tafel.netz.visible = sichtTafel; if (sichtTafel) RUHIG.matches ? tafel.bild(60, 60) : tafel.bild(uhr - tafelStart, uhr);
    beleuchte(sichtTafel ? (RUHIG.matches ? 1 : stufe(0.2, 1.4, uhr - tafelStart)) * (1 - stufe(landung + 14, landung + 30, k)) : 0, dt);

    u.flut.value = lampen.zeige(sichtTafel ? stufe(kamerawerte.freieSicht, kamerawerte.freieSicht + 14, k) * (1 - stufe(landung + 14, landung + 30, k)) : 0, RUHIG.matches ? 0 : uhr, renderer.getPixelRatio());

    // In der Kabine: Tafeln einschalten, die gewählte kommt von der Wand auf den Betrachter zu
    const inKabine = stufe(kabine, kabine + 6, k); zoom = RUHIG.matches ? (gezoomt === null ? 0 : 1) : klemme(zoom + (gezoomt === null ? -dt : dt) / 0.75); const e = stufe(0, 1, zoom);
    if (zoom === 0) api.zuletzt = null;
    tafeln.forEach((t, n) => {
      if (!inKabine) { t.spiegel.visible = false; t.bild(uhr, 0, false); t.netz.visible = false; t.hell = 0; return; }
      const wahl = n === (gezoomt ?? api.zuletzt), ziel = aus.has(n) ? 0.12 : darueber !== null && darueber !== n && !e ? 0.72 : 1;
      t.netz.visible = !t.leer; t.hell = RUHIG.matches ? ziel : mische(t.hell, ziel, 1 - 0.0001 ** dt); if (Math.abs(t.hell - ziel) < 0.01) t.hell = ziel;
      const f = wahl ? e : 0;
      t.netz.position.copy(t.heim.ort); t.netz.quaternion.copy(t.heim.dreh); t.netz.scale.setScalar(1); t.netz.traverse((o) => { o.renderOrder = (o.userData.ordnung ??= o.renderOrder) + (f ? 20 : 0); }); t.schein.visible = true; t.spiegel.visible = !t.leer; t.spiegel.material.uniforms.an.value = t.hell * inKabine * (1 - e);
      if (f) {
        const abstand = 3, halb = Math.tan((kamera.fov * Math.PI) / 360) * abstand, p = plaetze[n], frei = api.rand?.() ?? { oben: 80, unten: 110 };
        const g = Math.min((2 * halb * (hoch - frei.oben - frei.unten)) / hoch / p.h, (2 * halb * kamera.aspect * 0.86) / p.b), mitte = (frei.unten - frei.oben) / 2 / hoch * 2 * halb;
        ecke.set(0, mitte, -abstand).applyMatrix4(kamera.matrixWorld); t.netz.position.lerp(ecke, f); t.netz.quaternion.slerp(kamera.quaternion, f); t.netz.scale.setScalar(mische(1, g, f));
      } else if (n === darueber && !RUHIG.matches && !e) t.netz.scale.setScalar(1.05);
      t.bild(uhr, wahl ? 1 : t.hell * inKabine, !RUHIG.matches && (f > 0 || n === darueber));
    });
    if (e) lampen.gruppe.visible = false;
    // Dabei rückt das Bild der Kabine mit heran und wird dunkler
    if (e) {
      const t = tafeln[gezoomt ?? api.zuletzt], r = flaeche(t), z = 1 + 0.9 * e, mx = mische(breit / 2, r.x + r.b / 2, e * 0.5) / breit, my = mische(hoch / 2, r.y + r.h / 2, e * 0.5) / hoch;
      const x = klemme(mx - 0.5 / z, 0, 1 - 1 / z), y = klemme(my - 0.5 / z, 0, 1 - 1 / z);
      lage[0] += x * lage[2]; lage[1] += y * lage[3]; lage[2] /= z; lage[3] /= z;
      tafeln.forEach((o) => { if (o !== t) o.netz.visible = false; }); u.hell.value = 1;
      zeigeHintergrund(lage, x, y, z, e, t); return true;
    }
    // Der Film davor schaut etwas tiefer: Am Anfang rückt das Bild so heran, dass das Stadion beim Überblenden stehen bleibt
    u.anfang.value = 1 - stufe(5, 26, k);
    if (format === "quer") { const z = 1 - 1 / (1 + 0.03 * u.anfang.value); lage[0] += (z * lage[2]) / 2; lage[1] += z * lage[3]; lage[2] *= 1 - z; lage[3] *= 1 - z; }
    u.lage.value.set(...lage); u.hell.value = 1; renderer.clear(); renderer.render(raum, kamera);
    return true;
  }
  // Zwei Durchgänge: erst der herangeholte Raum mit seinen Tafeln, dann davor die gewählte Tafel ohne Verschiebung
  function zeigeHintergrund(lage, x, y, z, e, t) {
    u.lage.value.set(...lage); renderer.clear();
    tafeln.forEach((o) => { o.netz.visible = o !== t && !o.leer; }); u.hell.value = 1 - 0.72 * e;
    const hell = tafeln.map((o) => o.u.an.value); tafeln.forEach((o) => { o.u.an.value *= 1 - 0.8 * e; });
    kamera.setViewOffset(breit, hoch, x * breit, y * hoch, breit / z, hoch / z); renderer.render(raum, kamera);
    kamera.clearViewOffset(); tafeln.forEach((o, n) => { o.u.an.value = hell[n]; o.netz.visible = o === t; }); grund.visible = boden.visible = false; renderer.render(raum, kamera); grund.visible = boden.visible = true;
  }

  const api = {
    zuletzt: null, beiGroesse: null, rand: null,
    /** Stelle im Flug, 0 bis 1 */
    fliege(s) { if (s !== stelle) { stelle = s; neu = true; } },
    get bild() { return gezeigt; }, get landung() { return landung / (N - 1); }, get format() { return format; },
    tafel: {
      spiel(s, dir) { merke(s); if (tafelStart === null || RUHIG.matches || !gemeldet) { tafel.spiel(s); tafelStart = null; } else tafel.wechsle(s, jetzt(), dir); neu = true; },
      nochmal(s) { tafel.spiel(s); if (tafelStart !== null) tafelStart = jetzt(); neu = true; },
    },
    /** Belegt die Plätze in der Kabine. Weniger als zehn Spiele hängen in der Mitte. */
    belege(spiele) { const ab = Math.floor((tafeln.length - spiele.length) / 2); tafeln.forEach((t, n) => { t.leer = !spiele[n - ab]; t.zeige(spiele[n - ab] ?? null); }); neu = true; return ab; },
    dunkel(menge) { aus = menge; neu = true; },
    zeige(n) { darueber = n; neu = true; },
    zoome(n) { if (n === null) api.zuletzt = gezoomt; else if (n !== gezoomt) { api.zuletzt = n; if (gezoomt !== null) zoom = 0.45; tafeln[n].nochmal(jetzt()); } gezoomt = n; neu = true; },
    /** Rechtecke der Plätze an einer Stelle des Flugs, für die unsichtbaren Knöpfe darüber */
    rechtecke(s = 1) { if (!format) return []; richteKamera(klemme(s) * (N - 1)); return tafeln.map((t) => flaeche(t)); },
    sichtbar(an) { sichtbar = an; neu = true; },
    bereit: null,
  };
  beiNeuemBild(() => { tafeln.forEach((t) => { if (!t.leer) t.neu(); }); neu = true; });
  new ResizeObserver(groesse).observe(leinwand); groesse();
  // Die Bilder laden schon, die Grafikkarte kommt erst nach dem Auftritt des Löwen dran und bereitet alles im Hintergrund vor
  await freigabe; await Promise.race([Promise.all([mitte.vorbereite(), renderer.compileAsync(raum, kamera)]), new Promise((r) => setTimeout(r, 5000))]);
  let da; api.bereit = new Promise((r) => { da = r; });
  const schleife = () => {
    requestAnimationFrame(schleife);
    if (!sichtbar || document.hidden || !format || ((RUHIG.matches || stelle === 0) && !neu)) return; // ganz oben ist der Flug noch nicht zu sehen
    const n = jetzt(), dt = n - davor; neu = false;
    if (zeichne()) da?.(); else neu = true;
    // Ruckelt es länger, wird das Bild gröber gerechnet statt langsamer
    if (dt < 0.2) langsam = dt > 0.026 ? langsam + 1 : Math.max(0, langsam - 1);
    if (langsam > 30) { langsam = 0; if (fein > 1) fein = 1; else if (schaerfe > 0.5) { schaerfe -= 0.25; fein -= 0.15; groesse(); } }
  };
  requestAnimationFrame(schleife);
  return api;
}
