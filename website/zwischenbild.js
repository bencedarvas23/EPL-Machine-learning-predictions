// Zwischenbilder für den Flug: Aus zwei vorgerechneten Bildern und ihren Tiefenkarten entsteht das Bild
// für jede Kameraposition dazwischen. So folgt der Flug dem Scrollen stufenlos statt in 160 Schritten.
import * as THREE from "./lib/three.module.min.js";

const SHADER = `uniform sampler2D farbeA,farbeB,tiefeA,tiefeB; uniform float t; uniform vec3 ort,vor,seit,auf; uniform vec2 weit,punkt; uniform vec3 orte[2],vors[2],seiten[2],aufs[2]; uniform vec2 weiten[2]; uniform vec4 bereich[2]; varying vec2 q;
  float hol(sampler2D s,vec2 p,vec4 b){ return texture2D(s,p).r*(b.y-b.x)+b.x; } // Kehrwert des Abstands
  // Sucht den Punkt im Quellbild, der auf dem Sehstrahl liegt: von vorne nach hinten in Schritten von gut einem Bildpunkt,
  // damit auch dünne Seile und Streben gefunden werden. Grün und Blau enthalten dafür die nächste und fernste Tiefe, die dort während der Bewegung vorkommen kann.
  vec3 messe(sampler2D tiefe,float e,vec3 o,vec3 v,vec3 s,vec3 h,vec2 w,vec4 b,vec3 strahl,out float m){ vec3 X=ort+strahl/e-o; float z=dot(X,v); vec2 p=vec2(dot(X,s)/w.x,-dot(X,h)/w.y)/z*.5+.5; m=max(hol(tiefe,p,b)*z,1e-3); return vec3(p,z); }
  vec4 suche(sampler2D tiefe,vec3 o,vec3 v,vec3 s,vec3 h,vec2 w,vec4 b,vec3 strahl){
    vec2 rand=texture2D(tiefe,q).gb*(b.w-b.z)+b.z; float gross=rand.x*1.004, klein=rand.y*.996, m, me;
    vec3 pg=messe(tiefe,gross,o,v,s,h,w,b,strahl,m), pk=messe(tiefe,klein,o,v,s,h,w,b,strahl,m);
    int zahl=int(clamp(ceil(length((pg.xy-pk.xy)/punkt)/1.2),1.,72.)); vec4 best=vec4(q,0.,klein); float fehler=9.; m=1.;
    for(int i=0;i<=72;i++){ if(i>zahl) break; float e=mix(gross,klein,float(i)/float(zahl)); vec3 p=messe(tiefe,e,o,v,s,h,w,b,strahl,m);
      if(i<zahl&&abs(m-1.)>(gross-klein)/float(zahl)/e*1.2+.004) continue;
      for(int n=0;n<3;n++){ e=clamp(1./max(1./e+p.z*(1./m-1.),1e-4),klein*.9,gross*1.1); p=messe(tiefe,e,o,v,s,h,w,b,strahl,m); } me=abs(m-1.);
      if(me<fehler*.8){ fehler=me; vec2 r=min(p.xy,1.-p.xy); float g=p.z>0.?smoothstep(0.,.14,min(r.x,r.y))/(1.+me*me*6400.)+.001:.001; best=vec4(p.xy,g+.0001,e); } if(me<.006) break; }
    return best; }
  void main(){ if(t<=0.){ gl_FragColor=texture2D(farbeA,q); return; }
    vec2 n=vec2(q.x*2.-1.,1.-q.y*2.); vec3 strahl=vor+n.x*weit.x*seit+n.y*weit.y*auf;
    vec4 a=suche(tiefeA,orte[0],vors[0],seiten[0],aufs[0],weiten[0],bereich[0],strahl), b=suche(tiefeB,orte[1],vors[1],seiten[1],aufs[1],weiten[1],bereich[1],strahl);
    float v=clamp((a.w-b.w)/max(a.w,b.w)*12.,-1.,1.), wa=a.z*(1.-t)*(v>0.?1.:1.+v*.9), wb=b.z*t*(v<0.?1.:1.-v*.9);
    gl_FragColor=(texture2D(farbeA,a.xy)*wa+texture2D(farbeB,b.xy)*wb)/(wa+wb); }`;

export function zwischenbild(renderer) {
  const u = { t: { value: 0 }, weit: { value: new THREE.Vector2() }, punkt: { value: new THREE.Vector2() } };
  for (const n of ["farbeA", "farbeB", "tiefeA", "tiefeB"]) u[n] = { value: null };
  for (const n of ["ort", "vor", "seit", "auf"]) u[n] = { value: new THREE.Vector3() };
  for (const n of ["orte", "vors", "seiten", "aufs"]) u[n] = { value: [new THREE.Vector3(), new THREE.Vector3()] };
  u.weiten = { value: [new THREE.Vector2(), new THREE.Vector2()] }; u.bereich = { value: [new THREE.Vector4(), new THREE.Vector4()] };
  const netz = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, vertexShader: "varying vec2 q; void main(){ q=uv; gl_Position=vec4(position.xy,0.,1.); }", fragmentShader: SHADER }));
  netz.frustumCulled = false; const szene = new THREE.Scene().add(netz), kamera = new THREE.Camera();
  const ziel = new THREE.WebGLRenderTarget(16, 9, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });

  // Die letzten Bilder bleiben auf der Grafikkarte, beim Weiterfliegen kommt so immer nur eines dazu
  const lager = new Map();
  const textur = (bild, filter) => { const t = new THREE.Texture(bild); t.flipY = false; t.generateMipmaps = false; t.minFilter = t.magFilter = filter; t.needsUpdate = true; return t; };
  function lege(i, bild) {
    let e = lager.get(i); if (e && e.bild !== bild) { wirf(i); e = null; }
    if (!e) e = { bild, farbe: textur(bild.farbe, THREE.LinearFilter), tiefe: bild.tiefe ? textur(bild.tiefe, THREE.NearestFilter) : null };
    lager.delete(i); lager.set(i, e); if (lager.size > 4) wirf(lager.keys().next().value); return e;
  }
  function wirf(i) { const e = lager.get(i); lager.delete(i); e.farbe.dispose(); e.tiefe?.dispose(); }

  const oben = new THREE.Vector3(0, 0, 1), blick = (w, winkel, seite, [ort, vor, seit, auf, weit]) => {
    ort.set(w[0], w[1], w[2]); vor.set(w[3], w[4], w[5]).sub(ort).normalize(); seit.crossVectors(vor, oben).normalize(); auf.crossVectors(seit, vor); const x = Math.tan((winkel * Math.PI) / 360); weit.set(x, x / seite);
  };
  let stand = "";
  return {
    textur: ziel.texture,
    vorbereite() { renderer.setRenderTarget(ziel); const fertig = renderer.compileAsync(szene, kamera); renderer.setRenderTarget(null); return fertig; },
    leere() { [...lager.keys()].forEach(wirf); stand = ""; },
    /** Zeichnet die Stelle s zwischen den Bildern a und b. a, b: { i, bild, werte, bereich } */
    zeichne(a, b, t, werte, seite, winkel, feinheit) {
      const breite = Math.round(a.bild.farbe.width * feinheit), hoehe = Math.round(a.bild.farbe.height * feinheit), neu = [a.i, b.i, t, breite, hoehe].join(); if (neu === stand) return; stand = neu;
      if (ziel.width !== breite || ziel.height !== hoehe) ziel.setSize(breite, hoehe);
      const A = lege(a.i, a.bild), B = t > 0 ? lege(b.i, b.bild) : A;
      u.farbeA.value = A.farbe; u.farbeB.value = B.farbe; u.tiefeA.value = A.tiefe ?? A.farbe; u.tiefeB.value = B.tiefe ?? B.farbe; u.t.value = t; u.punkt.value.set(1 / a.bild.farbe.width, 1 / a.bild.farbe.height);
      if (t > 0) { blick(werte, winkel(werte), seite, [u.ort.value, u.vor.value, u.seit.value, u.auf.value, u.weit.value]); [a, b].forEach((e, n) => { blick(e.werte, winkel(e.werte), seite, ["orte", "vors", "seiten", "aufs", "weiten"].map((k) => u[k].value[n])); u.bereich.value[n].set(...e.bereich); }); }
      renderer.setRenderTarget(ziel); renderer.render(szene, kamera); renderer.setRenderTarget(null);
    },
  };
}
