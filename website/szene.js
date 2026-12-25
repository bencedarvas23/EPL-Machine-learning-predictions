// Der Löwenkopf in 3D vor dem Film von Wembley. Er schwebt und neigt sich zur Maus.

import * as THREE from "./lib/three.module.min.js";
import { wappen } from "./wappen.js";

const RUHIG = matchMedia("(prefers-reduced-motion: reduce)");
const mische = (a, b, t) => a + (b - a) * t;
const AUFTRITT = 1.35; // Sekunden, bis der Löwe an seinem Platz steht

export async function szene(buehne, leinwand) {
  const renderer = new THREE.WebGLRenderer({ canvas: leinwand, alpha: true, antialias: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.3;
  const raum = new THREE.Scene(), kamera = new THREE.PerspectiveCamera(28, 1, 0.1, 60);
  kamera.position.z = 14;

  // Abendlicht: glühender Westhimmel rechts, blauer Himmel oben und links, warmes Licht der Stadt von unten
  const studio = new THREE.Scene();
  studio.background = new THREE.Color("#1b1a26");
  for (const [x, y, z, b, h, farbe, s] of [[0, 9, 3, 10, 6, "#b9c4ee", 6], [9, 3, 3, 3, 8, "#ff9a5c", 10], [-9, 2, 4, 3, 9, "#a9b6ea", 5], [0, -8, 2, 12, 4, "#ffb978", 1.8], [3, 4, 10, 3, 3, "#ffe0c4", 4], [-5, 3, 11, 7, 6, "#d5d6ee", 2.2], [5, -3, 11, 6, 5, "#e8b79c", 1.3]]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(b, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(farbe).multiplyScalar(s), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); studio.add(m);
  }
  const pmrem = new THREE.PMREMGenerator(renderer);
  raum.environment = pmrem.fromScene(studio, 0.03).texture; raum.environmentIntensity = 0.66; pmrem.dispose();
  const sonne = new THREE.DirectionalLight("#ffb27a", 2.2); sonne.position.set(6, 5, 6); raum.add(sonne);

  const loewe = await wappen();
  loewe.rotation.order = "YXZ";
  raum.add(loewe);
  // Ein Lichtstreifen, der regelmässig über das Metall wandert
  const glanz = new THREE.PointLight("#fff0e0", 0, 0, 1.4);
  raum.add(glanz);

  let modus = "buehne", breit = 1, hoch = 1, schmal = false, naehe = 0, sichtbar = true, letzte = 0, ankunft = 0, da = RUHIG.matches ? 1 : 0, bereit = false;
  const maus = { x: 0, y: 0 }, blick = { x: 0, y: 0 }, lage = { x: 0, y: 0, r: 1 }, ziel = { x: 0, y: 0, r: 1 };

  // Beim Auftritt steigt der Löwe aus dem Stadion auf und dreht sich dabei nach vorne
  const deckkraft = () => { leinwand.style.opacity = Math.min(1, da / 0.22) * (naehe ? Math.max(0, 1 - Math.max(0, naehe - 0.35) / 0.5) : 1); };
  function richte() {
    if (modus === "buehne") Object.assign(ziel, schmal ? { x: 0, y: -hoch * 0.015, r: Math.min(breit * 0.33, hoch * 0.25) } : { x: 0, y: hoch * 0.035, r: Math.min(hoch * 0.26, breit * 0.17) });
    else Object.assign(ziel, { x: breit * 0.13, y: 0, r: hoch * 0.3 });
    loewe.visible = modus === "buehne" || !schmal; // am Handy läge er sonst unter der Überschrift
  }

  function groesse() {
    const b = buehne.clientWidth, h = buehne.clientHeight;
    if (!b || !h) return;
    schmal = innerWidth <= 960; kamera.aspect = b / h; kamera.updateProjectionMatrix();
    hoch = 2 * kamera.position.z * Math.tan((kamera.fov * Math.PI) / 360); breit = hoch * kamera.aspect;
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); renderer.setSize(b, h, false);
    richte(); Object.assign(lage, ziel); if (bereit) bild(performance.now());
  }

  function bild(jetzt) {
    const dt = Math.min(0.05, (jetzt - letzte) / 1000) || 0.016, zeit = jetzt / 1000, ruhe = RUHIG.matches, folge = 1 - 0.95 ** (dt * 60);
    letzte = jetzt;
    blick.x += (maus.x - blick.x) * folge; blick.y += (maus.y - blick.y) * folge;
    for (const k of ["x", "y", "r"]) lage[k] = ruhe ? ziel[k] : mische(lage[k], ziel[k], 1 - 0.92 ** (dt * 60));

    if (da < 1) { da = ruhe ? 1 : Math.min(1, da + dt / AUFTRITT); deckkraft(); }
    const rest = (1 - da) ** 3; // schnell los, weich ankommen
    loewe.position.set(lage.x, lage.y - rest * hoch * 0.17 + (ruhe ? 0 : Math.sin(zeit * 1.05) * hoch * 0.009), 0);
    loewe.scale.setScalar(lage.r * (1 - 0.62 * rest)); loewe.position.z = naehe ** 1.6 * 9;
    loewe.rotation.set(-0.04 + blick.y * 0.6 + (ruhe ? 0 : Math.sin(zeit * 0.5) * 0.05), -0.2 + blick.x * 1.3 + (ruhe ? 0 : Math.sin(zeit * 0.6) * 0.16) - rest * 2.2, 0);
    const lauf = ruhe ? 0.4 : ((zeit - ankunft + 5) % 5) / 2.2; // der erste Streifen kommt mit dem Auftritt
    glanz.position.set(lage.x + (lauf * 3.4 - 1.7) * lage.r, lage.y + (0.9 - lauf * 0.5) * lage.r, lage.r * 0.9);
    glanz.intensity = lauf < 1 ? 16 * Math.sin(Math.PI * lauf) : 0;
    renderer.render(raum, kamera);
  }

  const schleife = (jetzt) => { if (bereit && sichtbar && naehe < 1 && !/geht|ruht/.test(document.documentElement.className)) bild(jetzt); requestAnimationFrame(schleife); };
  new ResizeObserver(groesse).observe(buehne);
  new IntersectionObserver(([e]) => { sichtbar = e.isIntersecting; }).observe(buehne);
  addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse") return;
    const r = buehne.getBoundingClientRect();
    maus.x = (e.clientX - r.left) / r.width - 0.5; maus.y = Math.min(0.6, (e.clientY - r.top) / r.height - 0.5);
  });
  document.documentElement.addEventListener("pointerleave", () => { maus.x = maus.y = 0; });
  groesse();
  // Die Grafikkarte bereitet alles im Hintergrund vor, erst danach wird gezeichnet
  deckkraft(); await renderer.compileAsync(raum, kamera);
  if (!RUHIG.matches) requestAnimationFrame(schleife);

  return {
    /** Lässt den Löwen erscheinen, auch ein zweites Mal */
    auftritt() { if (bereit && naehe) return; da = RUHIG.matches ? 1 : 0; ankunft = performance.now() / 1000 + AUFTRITT * 0.55; bereit = true; deckkraft(); if (naehe < 1) bild(performance.now()); },
    /** Vorbeiflug: 0 ist die Ausgangslage, bei 1 ist der Löwe am Betrachter vorbei */
    flieg(t) { if (t === naehe) return; naehe = t; deckkraft(); if (RUHIG.matches) bild(performance.now()); },
    modus(neu) { if (neu === modus) return; modus = neu; richte(); if (RUHIG.matches) bild(performance.now()); },
  };
}
