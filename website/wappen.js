// Der Löwenkopf als freistehendes 3D-Objekt: violettes Email auf einer Silberplatte, die seinem Umriss folgt. Der Löwenkopf ist das Zeichen
// der Premier League, nachgezeichnet nach einer Vorlage. Es ist eine Marke der Premier League.
// Farbe, Kanten, Material und Relief liegen fertig berechnet in loewe/, damit die Seite beim Öffnen nicht stockt.

import * as THREE from "./lib/three.module.min.js";

const B = 1000, H = 1150, EINHEIT = 560, NX = 220, NY = 253;

// Umriss der Silberplatte, etwas grösser als der Löwe und ohne Löcher
const PLATTE = "117.1,247.8 116.4,247.7 115.6,247.7 114.7,247.6 113.8,247.5 110.3,247.1 106.8,246.4 103.3,245.5 99.8,244.5 96.5,243.3 91.7,241.3 88.7,239.6 87.1,237.9 86.6,235.8 86.8,233.1 87.7,228.4 88.4,223.8 89,219.8 89.4,216.5 89.5,214.3 88.8,210.6 86.9,207.6 84.1,205.5 80.7,204.6 77,205 76,205.3 75,205.9 73.9,206.7 72.2,208.2 69.9,210.4 66.9,213.1 64.8,214.9 63.2,215.9 62,216.2 60.8,216 57.6,213.2 54.7,207 52.3,198.3 50.6,187.5 49.7,175.6 49.7,172.1 49.6,169.6 49.4,168 49.3,166.9 49.1,166.1 48,163.8 46.4,161.9 44.4,160.5 42.1,159.6 39.6,159.2 37.4,159 35.8,158.2 34.8,156.9 34.4,155 34.5,152.4 35.6,146.2 37.3,139.5 39.6,132.6 42.4,125.8 45.6,119.5 47.1,116.5 47.9,113.9 48,111.5 47.3,109.2 46,106.8 45.1,105 44.8,103.3 45.3,101.4 46.6,98.8 48.8,95.2 54,87.6 59.9,80.2 65.9,73.7 71.5,68.6 76.2,65.4 79.1,63.5 81.2,61.3 82.4,58.7 82.8,55.8 82.3,52.6 81.4,50 80,46.7 78.3,43.2 76.5,39.7 74.6,36.5 73.5,34.6 72.8,33.2 72.6,32.1 72.6,31.1 73,30.1 73.4,29.4 74,28.8 74.7,28.4 75.5,28.1 76.3,28 78.6,27.6 80.8,26.5 82.8,24.8 84.4,22.7 85.5,20.4 85.9,19 86.3,18 86.7,17.3 87.2,16.8 87.9,16.5 89.1,16.1 90.2,16.1 91.6,16.6 93.6,17.8 96.5,19.7 100,22.1 102.7,23.5 104.8,24.2 106.8,24.3 109,23.8 110.9,23 112.5,21.8 113.9,20.2 115.1,18.1 116.3,15.4 117.3,12.7 118.1,10.9 118.8,9.8 119.7,9.1 120.8,8.7 122,8.5 123.1,8.9 124.2,9.7 125.5,11.2 126.9,13.4 128.8,16.3 130.7,18.4 132.6,19.7 134.6,20.5 136.9,20.7 138.9,20.6 140.7,19.9 142.6,18.7 144.9,16.7 147.6,13.7 149.6,11.6 151,10.2 152.1,9.3 152.9,8.8 153.8,8.6 154.6,8.6 155.5,8.8 156.3,9.2 157.1,9.8 157.6,10.4 159.6,13.3 161.4,15.3 163.4,16.5 165.7,17.1 168.4,17.2 169.9,17.1 171,17.3 172,17.6 172.7,18.1 173.2,18.8 173.7,19.7 173.9,20.5 173.7,21.7 173.3,23.4 172.4,26 170.8,31.3 169.7,36 169,40.2 168.9,43.7 169.2,46.2 169.9,48 170.9,49.4 172.3,50.8 174.3,52.1 177,53.6 179.4,54.9 182,56.4 184.4,58 186.7,59.7 188.7,61.2 189.9,62.4 190.9,63.5 191.5,64.7 192,66.1 192.3,67.7 192.5,69.3 192.9,71 193.4,72.8 194,74.7 194.8,77 195.8,79.6 196.3,81.4 196.6,82.6 196.6,83.7 196.5,84.9 196.3,87.9 196.6,90.5 197.6,92.9 199,95 201.1,96.9 202.3,97.8 203.2,98.6 204,99.5 204.8,100.6 205.9,102.2 214.7,118.3 220.5,134.6 223.5,151.1 223.5,167.8 220.6,184.9 219.5,189 218.5,191.7 217.5,193.3 216.1,194.3 214.1,194.9 211.6,195.7 209.7,196.8 208.2,198.4 206.9,200.6 205.7,203.8 201.8,213.1 197,221.6 191.2,229.5 184.3,236.7 176.2,243.6 173.9,245.2 172,246 170.5,246 169,245.2 167.4,243.6 165.2,241.5 162.9,240.3 160.3,239.8 157.5,240.1 154.1,241.2 147.5,243.7 141.5,245.5 135.7,246.8 129.6,247.5 123,247.9 121.5,247.9 120.1,247.9 118.9,247.9 118,247.9".split(" ").map((p) => p.split(",").map(Number));
const [GROSS, LINKS, OBEN] = [4.25, 500 - 4.25 * 129, 575 - 4.25 * 128];

async function hole(name) { const a = await fetch(`loewe/${name}`); if (!a.ok) throw new Error(`${name}: ${a.status}`); return a; }
// Entpackt das Bild neben der Seite her, unverändert bis auf den letzten Farbwert
async function textur(name, farbe) {
  const t = new THREE.Texture(await createImageBitmap(await (await hole(name)).blob(), { premultiplyAlpha: "none", colorSpaceConversion: "none" }));
  t.flipY = false; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8;
  if (farbe) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

export async function wappen() {
  const [farbe, kanten, stoff, relief] = await Promise.all([textur("farbe.webp", true), textur("kanten.webp"), textur("stoff.webp"), hole("relief.json").then((a) => a.json())]);
  // Leichte Wölbung des ganzen Kopfes
  const bogen = (x, y) => 70 * (1 - ((x - 500) / 480) ** 2) - 45 * ((y - 560) / 600) ** 2;

  // Vorderseite: ein gewölbtes Gitter mit echtem Relief, ausgeschnitten entlang des Umrisses. Die Höhen stehen zeilenweise als Schritte zum Nachbarn.
  const ort = [], richtung = [], uv = [], index = [], n = new THREE.Vector3();
  for (let j = 0, k = 0; j <= NY; j++) for (let i = 0, h = 0; i <= NX; i++) {
    const x = (i / NX) * (B - 1), y = (j / NY) * (H - 1); h += relief[k++];
    ort.push((x - 500) / EINHEIT, (575 - y) / EINHEIT, h / 20 / EINHEIT);
    n.set((140 * (x - 500)) / 480 ** 2, (-90 * (y - 560)) / 600 ** 2, 1).normalize(); richtung.push(n.x, n.y, n.z);
    uv.push(x / B, 1 - y / H);
    if (i < NX && j < NY) { const a = j * (NX + 1) + i, b = a + NX + 1; index.push(a, b, a + 1, b, b + 1, a + 1); }
  }
  const front = new THREE.BufferGeometry();
  front.setAttribute("position", new THREE.Float32BufferAttribute(ort, 3)); front.setAttribute("normal", new THREE.Float32BufferAttribute(richtung, 3));
  front.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); front.setIndex(index);
  const material = new THREE.MeshPhysicalMaterial({ map: farbe, normalMap: kanten, metalnessMap: stoff, roughnessMap: stoff, metalness: 1, roughness: 1, clearcoat: 0.6, clearcoatRoughness: 0.08, alphaTest: 0.5 });

  // Körper: der Umriss mit Dicke und runder Kante, derselben Wölbung angepasst
  const form = new THREE.Shape(PLATTE.map(([x, y]) => new THREE.Vector2((LINKS + GROSS * x - 500) / EINHEIT, (575 - OBEN - GROSS * y) / EINHEIT)));
  const koerper = new THREE.ExtrudeGeometry(form, { depth: 0.15, bevelSize: 0.022, bevelThickness: 0.03, bevelOffset: -0.006, bevelSegments: 5 });
  koerper.translate(0, 0, -0.182);
  const p = koerper.attributes.position;
  for (let i = 0; i < p.count; i++) p.setZ(i, p.getZ(i) + bogen(500 + EINHEIT * p.getX(i), 575 - EINHEIT * p.getY(i)) / EINHEIT);
  const gruppe = new THREE.Group();
  gruppe.add(new THREE.Mesh(front, material), new THREE.Mesh(koerper, new THREE.MeshPhysicalMaterial({ color: "#e4e4ee", metalness: 1, roughness: 0.2 })));
  return gruppe;
}
