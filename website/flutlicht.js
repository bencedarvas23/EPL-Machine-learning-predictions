// Das Flutlicht hängt wie in grossen Stadien am Dachrand, ausserhalb des Blickfelds. Zu sehen sind nur
// die mässigen Lichtstrahlen, die von dort auf den Rasen fallen, und ein heller Rand an der grossen Tafel.
import * as THREE from "./lib/three.module.min.js";
import { stufe } from "./tafel.js";

// Vom Dachrand (x, y, z) auf den Rasen (x, y), Breite unten in Metern, Stärke
const STRAHLEN = [
  [[31, -60, 34], [7, -37], 11, 1], [[34, -59, 34.5], [14, -36], 6, 0.7], [[41, -56, 36], [18, -36], 11, 0.8], [[44, -55, 36.5], [27, -35], 6, 0.6],
  [[23, -61, 34], [19, -38], 7, 0.6], [[9, -62, 52], [14, -38], 8, 0.7], [[15, -62, 52], [1, -38], 7, 0.5],
];
const licht = (uniforms, vertexShader, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader, transparent: true, blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, side: THREE.DoubleSide });

export function flutlicht(gross) {
  const gruppe = new THREE.Group(), u = { an: { value: 0 }, uhr: { value: 0 } }, [mx, my, mz] = gross.m;
  for (const [von, auf, breite, kraft] of STRAHLEN) for (const s of [-1, 1]) {
    // Jeder Strahl ist eine Fläche, die sich um ihre Längsachse immer zur Kamera dreht
    const strahl = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 1, 24), licht({ ...u, von: { value: new THREE.Vector3(mx + s * von[0], von[1], von[2]) }, auf: { value: new THREE.Vector3(mx + s * auf[0], auf[1], 0) }, breite: { value: breite }, kraft: { value: kraft } },
      "uniform vec3 von,auf; uniform float breite; varying vec2 v; void main(){ v=vec2(uv.x*2.-1.,1.-uv.y); vec3 p=mix(von,auf,v.y), q=normalize(cross(auf-von,cameraPosition-p)); gl_Position=projectionMatrix*viewMatrix*vec4(p+q*v.x*mix(1.4,breite,v.y)*.5,1.); }",
      `uniform float an,uhr,kraft; varying vec2 v; float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5); } float r(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+1.),f.x),f.y); }
      void main(){ float x=v.x, t=v.y, dunst=.7+.6*r(vec2(x*1.6+uhr*.08,t*4.-uhr*.12)); float k=exp(-x*x*3.4)*(1.-smoothstep(.65,1.,abs(x)))*(exp(-t*.95)*.5+.03)*smoothstep(0.,.16,t)*(1.-smoothstep(.6,1.,t)); gl_FragColor=vec4(vec3(.85,.92,1.)*k*dunst*kraft*an,1.); }`));
    strahl.frustumCulled = false; strahl.renderOrder = -2; gruppe.add(strahl);
  }
  // Feiner Staub, der langsam durchs Licht zieht
  const zahl = 150, orte = new Float32Array(zahl * 3), art = new Float32Array(zahl); for (let i = 0; i < zahl; i++) { orte.set([(Math.random() - 0.5) * 44, -44 + Math.random() * 26, Math.random() * 22], i * 3); art[i] = Math.random(); }
  const form = new THREE.BufferGeometry(); form.setAttribute("position", new THREE.BufferAttribute(orte, 3)); form.setAttribute("art", new THREE.BufferAttribute(art, 1));
  const staub = new THREE.Points(form, licht({ ...u, dichte: { value: 1 } }, "uniform float uhr,dichte; attribute float art; varying float hell; void main(){ vec3 p=position+vec3(sin(uhr*.13+art*40.)*1.6,cos(uhr*.1+art*70.)*1.2,0.); p.z=mod(p.z-uhr*(.12+art*.22),22.); hell=(.35+.65*art)*(.6+.4*sin(uhr*(.5+art)+art*90.))*smoothstep(0.,3.,p.z)*smoothstep(22.,17.,p.z); vec4 m=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*m; gl_PointSize=dichte*(1.2+art*2.2)*24./max(4.,-m.z); }",
    "uniform float an; varying float hell; void main(){ float r=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vec3(.9,.95,1.)*exp(-r*r*4.)*hell*.42*an,1.); }"));
  staub.frustumCulled = false; staub.renderOrder = 4; gruppe.add(staub);
  // Licht von oben auf dem Gehäuse der Tafel
  const b = gross.b * 1.055, h = gross.h * 1.085, rand = new THREE.Mesh(new THREE.PlaneGeometry(b, h), licht(u, "varying vec2 v; void main(){ v=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }",
    `uniform float an; varying vec2 v; void main(){ vec2 g=vec2(${b.toFixed(2)},${h.toFixed(2)}), e=abs((v-.5)*g)-vec2(${gross.b.toFixed(2)},${gross.h.toFixed(2)})*.5; gl_FragColor=vec4(vec3(.88,.94,1.)*smoothstep(-.02,.06,max(e.x,e.y))*(.05+.3*v.y*v.y)*an,1.); }`));
  rand.position.set(mx, my + 0.25, mz); rand.rotation.set(Math.PI / 2, Math.PI, 0); rand.renderOrder = 3; gruppe.add(rand);

  return {
    gruppe,
    /** Stärke 0 bis 1. Gibt sie zurück, damit auch das Bild dahinter heller wird. */
    zeige(kraft, uhr, dichte) { staub.material.uniforms.dichte.value = dichte; gruppe.visible = kraft > 0; u.an.value = kraft; u.uhr.value = uhr % 1000; return kraft; },
  };
}
