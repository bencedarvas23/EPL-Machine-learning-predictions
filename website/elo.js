// Die Elo-Rangliste als eine Grafik: links der Verlauf aller Teams seit Saisonstart, rechts die Rangliste, beides verbunden.
import { farbe } from "./led.js";
import { sag } from "./sprache.js";

const NS = "http://www.w3.org/2000/svg";
const el = (name, werte = {}, text) => { const e = document.createElementNS(NS, name); for (const [k, v] of Object.entries(werte)) e.setAttribute(k, v); if (text !== undefined) e.textContent = text; return e; };

// Weiche Linie, die jeden Messpunkt genau trifft und dazwischen nicht überschwingt
function weich(p) {
  const n = p.length; if (n < 2) return "";
  const m = p.slice(1).map((q, i) => (q[1] - p[i][1]) / (q[0] - p[i][0]));
  const s = p.map((_, i) => (i === 0 ? m[0] : i === n - 1 ? m[n - 2] : m[i - 1] * m[i] <= 0 ? 0 : (2 * m[i - 1] * m[i]) / (m[i - 1] + m[i])));
  const f = (x) => x.toFixed(1);
  return p.reduce((d, q, i) => { if (!i) return `M${f(q[0])},${f(q[1])}`; const a = p[i - 1], h = (q[0] - a[0]) / 3; return `${d}C${f(a[0] + h)},${f(a[1] + s[i - 1] * h)} ${f(q[0] - h)},${f(q[1] - s[i] * h)} ${f(q[0])},${f(q[1])}`; }, "");
}

/**
 * figur: Element mit <ol> (eine Zeile je Team, in der Reihenfolge der Rangliste) und einem Textfeld .elo-text.
 * hilfe: { zahl, datum } für Schreibweise von Zahlen und Tagen.
 */
export function eloGrafik(figur, { teams, tage }, { zahl, datum }) {
  const svg = el("svg", { "aria-hidden": "true" }), zeilen = [...figur.querySelectorAll("li")], text = figur.querySelector(".elo-text"), letzter = tage.length - 1;
  const pokal = Object.assign(new Image(), { src: "bild/pokal.webp", alt: "", className: "elo-pokal" });
  figur.querySelector(".elo-bild").prepend(svg, pokal);
  let gewaehlt = 0, x, y, linien = [], punkte = [], wege = [], flaeche, zeiger, marke, wert, verlauf, breite = 0, plotEnde = 0, oben = 0, unten = 0;

  function baue() {
    const feld = figur.querySelector(".elo-bild"), B = feld.clientWidth, H = feld.clientHeight; if (!B || !H) return;
    const liste = figur.querySelector("ol"), eng = B < 620, links = eng ? 0 : 46, weg = eng ? 34 : 84;
    const alle = teams.flatMap((t) => t.verlauf), min = Math.min(...alle), max = Math.max(...alle);
    breite = B; plotEnde = liste.offsetLeft - weg; oben = eng ? 34 : 44; unten = H - 34;
    x = (i) => links + (i * (plotEnde - links)) / Math.max(1, letzter);
    y = (v) => oben + ((max - v) * (unten - oben)) / (max - min || 1);
    svg.setAttribute("viewBox", `0 0 ${B} ${H}`); svg.replaceChildren();

    const defs = el("defs"); verlauf = el("linearGradient", { id: "elo-licht", x1: 0, x2: 0, y1: 0, y2: 1 });
    verlauf.append(el("stop", { offset: 0, "stop-opacity": 0.26 }), el("stop", { offset: 0.42, "stop-opacity": 0 }));
    const schnitt = el("clipPath", { id: "elo-schnitt" }); schnitt.append(el("rect", { class: "elo-vorhang", x: -10, y: -10, width: plotEnde + 10, height: H + 20 }));
    defs.append(verlauf, schnitt); svg.append(defs);

    // Hilfslinien: alle 100 Punkte, 1’500 ist der Durchschnitt
    for (let v = Math.ceil(min / 100) * 100; v <= max; v += 100) {
      const mitte = v === 1500, yy = y(v);
      svg.append(el("line", { class: mitte ? "gitter mitte" : "gitter", x1: links, x2: plotEnde, y1: yy, y2: yy }));
      svg.append(el("text", eng ? { x: 0, y: yy - 5 } : { x: links - 12, y: yy + 4, "text-anchor": "end" }, zahl(v)));
    }
    let davor = -99;
    tage.forEach((t, i) => {
      if (!t || (i > 1 && t.slice(0, 7) === tage[i - 1]?.slice(0, 7)) || x(i) - davor < 34) return;
      davor = x(i); svg.append(el("text", { x: x(i), y: H - 6, "text-anchor": i ? "middle" : "start" }, datum(t, { month: "short" })));
    });

    const kurven = el("g", { "clip-path": "url(#elo-schnitt)" }), enden = el("g", { class: "elo-enden" });
    flaeche = el("path", { class: "flaeche", fill: "url(#elo-licht)" }); kurven.append(flaeche);
    linien = teams.map((t) => { const g = el("path", { class: "linie", d: weich(t.verlauf.map((v, i) => [x(i), y(v)])), stroke: farbe(t.team) }); kurven.append(g); return g; });
    // Vom Ende jeder Linie führt ein feiner Faden zur Zeile des Teams
    wege = teams.map((t, i) => {
      const z = zeilen[i], y1 = y(t.verlauf[letzter]), y2 = liste.offsetTop + z.offsetTop + z.offsetHeight / 2, x2 = liste.offsetLeft - 4, m = (plotEnde + x2) / 2;
      const g = el("path", { class: "faden", d: `M${plotEnde},${y1.toFixed(1)}C${m},${y1.toFixed(1)} ${m},${y2.toFixed(1)} ${x2},${y2.toFixed(1)}`, stroke: farbe(t.team) }); enden.append(g); return g;
    });
    punkte = teams.map((t, i) => { const g = el("circle", { class: "ende", cx: plotEnde, cy: y(t.verlauf[letzter]), r: i ? 4.5 : 0, fill: farbe(t.team) }); enden.append(g); return g; });
    zeiger = el("line", { class: "zeiger", y1: oben - 14, y2: unten + 8 }); marke = el("circle", { class: "marke", r: 6 }); wert = el("text", { class: "wert", "text-anchor": "middle" });
    svg.append(zeiger, kurven, enden, marke, wert);
    pokal.style.left = `${plotEnde}px`; pokal.style.top = `${y(teams[0].verlauf[letzter])}px`;
    zeige(gewaehlt, letzter);
  }

  function zeige(n, i) {
    if (!x) return;
    const t = teams[n], ton = farbe(t.team), px = x(i), py = y(t.verlauf[i]), amEnde = i === letzter;
    linien.forEach((g, k) => g.classList.toggle("an", k === n)); wege.forEach((g, k) => g.classList.toggle("an", k === n)); punkte.forEach((g, k) => { g.classList.toggle("an", k === n); if (k) g.setAttribute("r", k === n ? 7 : 4.5); });
    linien[n].parentNode.append(linien[n]); punkte[n].parentNode.append(punkte[n]);
    zeilen.forEach((z, k) => z.classList.toggle("an", k === n));
    figur.style.setProperty("--ton", ton); verlauf.querySelectorAll("stop").forEach((s) => s.setAttribute("stop-color", ton));
    flaeche.setAttribute("d", `${linien[n].getAttribute("d")}L${plotEnde},${unten}L${x(0)},${unten}Z`);
    for (const g of [zeiger, marke, wert]) g.style.display = amEnde ? "none" : "";
    zeiger.setAttribute("x1", px); zeiger.setAttribute("x2", px); marke.setAttribute("cx", px); marke.setAttribute("cy", py);
    wert.setAttribute("x", Math.min(Math.max(px, 24), plotEnde - 20)); wert.setAttribute("y", py - 16); wert.textContent = zahl(t.verlauf[i]);
    const wann = i === 0 ? sag("vor dem ersten Spiel der Saison", "before the first match of the season") : amEnde ? `${zahl(t.aenderung, 0, true)} ${sag("seit Saisonstart", "since the start of the season")}` : `${sag("nach den Spielen bis", "after matches up to")} ${datum(tage[i], { day: "numeric", month: "long" })}`;
    text.innerHTML = "<i></i><strong></strong> <b></b> <span></span>"; const [w, a, b, c] = text.children; const datei = zeilen[n].querySelector(".elo-wappen").dataset.datei; if (datei) w.style.backgroundImage = `url(${datei})`; a.textContent = t.team; b.textContent = `${zahl(t.verlauf[i])} ${sag("Punkte", "points")}`; c.textContent = wann;
  }

  function waehle(n) { gewaehlt = n; zeilen.forEach((z, k) => z.querySelector("button").setAttribute("aria-pressed", k === n)); zeige(n, letzter); }
  // Über der Grafik zählt die nächstgelegene Linie
  function treffer(e) {
    const r = svg.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top; if (px > plotEnde + 14) return null;
    const i = Math.min(letzter, Math.max(0, Math.round((px - x(0)) / (x(1) - x(0) || 1))));
    return [teams.reduce((b, t, k) => (Math.abs(y(t.verlauf[i]) - py) < Math.abs(y(teams[b].verlauf[i]) - py) ? k : b), 0), i];
  }
  svg.addEventListener("pointermove", (e) => { const z = treffer(e); if (z) zeige(...z); else zeige(gewaehlt, letzter); });
  svg.addEventListener("pointerdown", (e) => { const z = treffer(e); if (z) { waehle(z[0]); zeige(...z); } });
  svg.addEventListener("pointerleave", () => zeige(gewaehlt, letzter));
  zeilen.forEach((z, n) => {
    z.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") zeige(n, letzter); });
    z.addEventListener("pointerleave", () => zeige(gewaehlt, letzter));
    z.querySelector("button").addEventListener("click", () => waehle(n));
  });

  new ResizeObserver(() => { if (figur.querySelector(".elo-bild").clientWidth !== breite) baue(); }).observe(figur);
  document.fonts.ready.then(baue);
  // Beim ersten Blick zeichnen sich die Linien, danach landet der Pokal
  new IntersectionObserver((e, w) => { if (e.some((q) => q.isIntersecting)) { figur.classList.add("gezeichnet"); w.disconnect(); } }, { rootMargin: "0px 0px -30% 0px" }).observe(figur.querySelector(".elo-bild"));
  waehle(0);
}
