import { aenderungen, wahrscheinlichkeiten } from "./rechnen.js";

const $ = (id) => document.getElementById(id);
const AUSGAENGE = ["Heimsieg", "Unentschieden", "Auswärtssieg"];
const LEGENDE = `<div class="legende"><div>${["--kreide", "--remis", "--bernstein"]
  .map((f, i) => `<span style="--farbe:var(${f})">${AUSGAENGE[i]}</span>`).join("")}</div></div>`;

// --- Zahlen und Zeiten. Zeiten erscheinen in der Zeitzone des Geräts. -------------------

const zahl = (x, stellen = 0, vorzeichen = false) => {
  const r = Number(x.toFixed(stellen)) || 0;
  const text = Math.abs(r).toFixed(stellen).replace(/\B(?=(\d{3})+(?!\d))(?<!\.\d*)/g, "’").replace(".", ",");
  return (r < 0 ? "−" : vorzeichen && r > 0 ? "+" : "") + text;
};
const prozent = (p, stellen = 0) => `${zahl(100 * p, stellen)}\u00a0%`;
const datum = (t, optionen) => new Intl.DateTimeFormat("de-CH", optionen).format(new Date(t));
const tag = (t) => datum(t, { weekday: "long", day: "numeric", month: "long" });
const uhr = (t) => datum(t, { hour: "2-digit", minute: "2-digit" });
const kurz = (t) => datum(t, { weekday: "short", day: "numeric", month: "numeric" });
const sicher = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const ausgang = ([h, g]) => (h > g ? 0 : h === g ? 1 : 2);

// --- Das Spielfeld -----------------------------------------------------------------------

function balken(p, tore = null) {
  const spitze = Math.max(...p);
  const teile = p.map((wert, i) => {
    const klassen = ["hua"[i], wert === spitze && "spitze", tore && ausgang(tore) === i && "eingetreten"];
    return `<span class="${klassen.filter(Boolean).join(" ")}" style="width:${100 * wert}%"><b>${prozent(wert)}</b></span>`;
  });
  const text = p.map((wert, i) => `${AUSGAENGE[i]} ${prozent(wert)}`).join(", ");
  return `<div class="balken-zelle"><div class="balken" role="img" aria-label="${text}">${teile.join("")}</div></div>`;
}

function bahn(s) {
  const mitte = s.p ? balken(s.p, s.tore) : `<div class="balken-zelle"><span class="kein-balken">ohne Tipp</span></div>`;
  const zeit = `<span>${kurz(s.anpfiff)}</span> ${s.tore ? `<span class="stand">${s.tore[0]}:${s.tore[1]}</span>` : `<span>${uhr(s.anpfiff)} Uhr</span>`}`;
  return `<li class="bahn"><div class="zeit">${zeit}</div><div class="heim">${sicher(s.heim)}</div>${mitte}<div class="gast">${sicher(s.gast)}</div></li>`;
}

// --- Kommende Spiele ---------------------------------------------------------------------

function zeigeSpiele({ runde, spaeter }) {
  if (!runde) {
    $("ansicht-spiele").innerHTML = `<h1>Die Saison ist zu Ende</h1><p class="vorspann">Alle Spiele sind beendet. Die Auswertung steht in der <a href="#bilanz">Live-Bilanz</a>.</p>`;
    return;
  }
  const erstes = runde.spiele[0].anpfiff, letztes = runde.spiele.at(-1).anpfiff;
  const lang = (t) => datum(t, { day: "numeric", month: "long" });
  const [t1, m1] = lang(erstes).split(" "), [t2, m2] = lang(letztes).split(" ");
  const bis = Number.parseInt(t2) - Number.parseInt(t1) === 1 ? "und" : "bis";
  const titel = `Die Spiele vom ${m1 !== m2 ? `${t1} ${m1} bis ${t2} ${m2}` : t1 === t2 ? lang(erstes) : `${t1} ${bis} ${t2} ${m1}`}`;
  const text = {
    vorschau: `Das ist eine Vorschau. Die gültigen Tipps erscheinen am ${tag(runde.ab)} ab ${uhr(runde.ab)} Uhr und bleiben danach unverändert.`,
    live: runde.release && `Diese Tipps sind seit ${tag(runde.release.zeit)}, ${uhr(runde.release.zeit)} Uhr <a href="${sicher(runde.release.adresse)}">öffentlich gespeichert</a> und werden nicht mehr geändert.`,
    verpasst: "Die Frist für diese Runde ist verstrichen. Deshalb gibt es keine Live-Tipps, und die Spiele zählen nicht in der Auswertung.",
  }[runde.art];
  const unvollstaendig = runde.vermerk === "unvollständig" ? "<p>Bei der Berechnung fehlte mindestens ein früheres Ergebnis.</p>" : "";
  const weitere = spaeter.length ? `<details><summary>Spätere Spiele (${spaeter.length})</summary>
    <p class="leise">Für diese Spiele gibt es noch keinen Tipp, weil sich die Ratings bis dahin ändern. Termine können verschoben werden.</p>
    <div class="breit"><table><thead><tr><th scope="col">Anpfiff</th><th scope="col">Heim</th><th scope="col">Gast</th></tr></thead><tbody>
    ${spaeter.map((s) => `<tr><td>${s.anpfiff ? `${kurz(s.anpfiff)}, ${uhr(s.anpfiff)}` : "offen"}</td><td>${sicher(s.heim)}</td><td>${sicher(s.gast)}</td></tr>`).join("")}
    </tbody></table></div></details>` : "";
  $("ansicht-spiele").innerHTML = `<h1>${titel}</h1><p class="vorspann">${text}</p>${unvollstaendig}
    <div class="feld"><div class="kreis"></div>${LEGENDE}<ol class="bahnen">${runde.spiele.map(bahn).join("")}</ol></div>
    <p class="leise">Reicht der helle Balken über die Mittellinie, gewinnt das Heimteam laut Modell in mehr als der Hälfte der Fälle. Zeiten in der Zeitzone dieses Geräts.</p>${weitere}`;
}

// --- Elo-Rangliste -----------------------------------------------------------------------

function zeigeRangliste({ rangliste, letztes_spiel }) {
  const { teams, tage } = rangliste;
  $("ansicht-rangliste").innerHTML = `<h1>Elo-Rangliste</h1>
    <p class="vorspann">Stand nach allen Spielen bis ${tag(letztes_spiel)}. Ein Durchschnittsteam hat rund 1’500 Punkte.</p>
    <div class="zwei"><div class="breit"><table class="rang"><thead><tr><th scope="col" class="z">Rang</th><th scope="col">Team</th>
    <th scope="col" class="z">Rating</th><th scope="col" class="z">Seit Saisonstart</th></tr></thead><tbody>
    ${teams.map((t, i) => `<tr data-i="${i}"><td class="z">${i + 1}</td><th scope="row"><button type="button">${sicher(t.team)}</button></th>
      <td class="z">${zahl(t.rating)}</td><td class="z">${zahl(t.aenderung, 0, true)}</td></tr>`).join("")}
    </tbody></table></div><figure class="verlauf"></figure></div>`;
  const tabelle = $("ansicht-rangliste").querySelector("tbody");
  const waehle = (i) => {
    tabelle.querySelectorAll("tr").forEach((z) => {
      z.classList.toggle("aktiv", Number(z.dataset.i) === i);
      z.querySelector("button").setAttribute("aria-pressed", Number(z.dataset.i) === i);
    });
    zeichneVerlauf($("ansicht-rangliste").querySelector(".verlauf"), teams, tage, i);
  };
  tabelle.addEventListener("click", (e) => { const z = e.target.closest("tr"); if (z) waehle(Number(z.dataset.i)); });
  waehle(0);
}

function zeichneVerlauf(figur, teams, tage, aktiv) {
  const B = 640, H = 520, links = 48, rechts = 14, oben = 22, unten = 30;
  const alle = teams.flatMap((t) => t.verlauf);
  const min = Math.floor(Math.min(...alle) / 50) * 50, max = Math.ceil(Math.max(...alle) / 50) * 50;
  const x = (i) => links + (i * (B - links - rechts)) / Math.max(1, tage.length - 1);
  const y = (v) => oben + ((max - v) * (H - oben - unten)) / (max - min);
  const pfad = (v) => v.map((r, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(r).toFixed(1)}`).join("");
  const stufen = Array.from({ length: (max - min) / 100 + 1 }, (_, i) => Math.ceil(min / 100) * 100 + 100 * i).filter((v) => v <= max);
  const monate = tage.map((t, i) => [t, i]).filter(([t, i]) => t && (i === 1 || t.slice(0, 7) !== tage[i - 1]?.slice(0, 7)));
  const t = teams[aktiv];
  figur.innerHTML = `<figcaption><strong>${sicher(t.team)}</strong> <span class="leise" id="verlauf-text"></span></figcaption>
    <svg viewBox="0 0 ${B} ${H}" role="img" aria-label="Verlauf der Ratings seit Saisonstart. ${sicher(t.team)}: von ${zahl(t.verlauf[0])} auf ${zahl(t.rating)} Punkte.">
    ${stufen.map((v) => `<line class="gitter" x1="${links}" x2="${B - rechts}" y1="${y(v)}" y2="${y(v)}"/><text x="${links - 8}" y="${y(v) + 4}" text-anchor="end">${zahl(v)}</text>`).join("")}
    ${monate.map(([m, i]) => `<text x="${x(i)}" y="${H - 6}" text-anchor="middle">${datum(m, { month: "short" })}</text>`).join("")}
    ${teams.map((u, i) => (i === aktiv ? "" : `<path class="linie" d="${pfad(u.verlauf)}"/>`)).join("")}
    <path class="linie aktiv" d="${pfad(t.verlauf)}"/><circle class="punkt" r="6"/><text class="wert" text-anchor="middle"></text></svg>`;
  const svg = figur.querySelector("svg"), punkt = svg.querySelector(".punkt"), wert = svg.querySelector(".wert");
  const zeige = (i) => {
    const px = x(i), py = y(t.verlauf[i]);
    punkt.setAttribute("cx", px); punkt.setAttribute("cy", py);
    wert.setAttribute("x", Math.min(Math.max(px, links + 20), B - rechts - 20));
    wert.setAttribute("y", py - 14 < oben ? py + 24 : py - 14);
    wert.textContent = zahl(t.verlauf[i]);
    $("verlauf-text").textContent = i === 0 ? "vor dem ersten Spiel der Saison" : `nach den Spielen bis ${datum(tage[i], { day: "numeric", month: "long" })}`;
  };
  const naechster = (e) => {
    const r = svg.getBoundingClientRect();
    const i = Math.round((((e.clientX - r.left) * B) / r.width - links) / (x(1) - x(0) || 1));
    zeige(Math.min(Math.max(i, 0), tage.length - 1));
  };
  svg.addEventListener("pointermove", naechster);
  svg.addEventListener("pointerdown", naechster);
  svg.addEventListener("pointerleave", () => zeige(tage.length - 1));
  zeige(tage.length - 1);
}

// --- Spielsimulator ----------------------------------------------------------------------

function zeigeSimulator({ rangliste, modell }) {
  const teams = [...rangliste.teams].sort((a, b) => a.team.localeCompare(b.team, "de"));
  const auswahl = (name) => `<select id="${name}">${teams.map((t) => `<option>${sicher(t.team)}</option>`).join("")}</select>`;
  $("ansicht-simulator").innerHTML = `<h1>Spielsimulator</h1>
    <p class="vorspann">Zwei Teams wählen und sehen, was das Modell mit den heutigen Ratings erwartet. Simulierte Spiele zählen nicht als Live-Tipps.</p>
    <form class="wahl"><label for="sim-heim">Heimteam${auswahl("sim-heim")}</label><button type="button" id="sim-tausch">Heimrecht tauschen</button><label for="sim-gast">Gastteam${auswahl("sim-gast")}</label></form>
    <div class="feld einzeln"><div class="kreis"></div>${LEGENDE}<div class="bahnen"><div class="bahn" id="sim-bahn"></div></div></div>
    <div id="sim-rechnung" aria-live="polite"></div>`;
  const heim = $("sim-heim"), gast = $("sim-gast");
  [heim.value, gast.value] = [rangliste.teams[0].team, rangliste.teams[1].team];
  let vorher = [heim.value, gast.value];
  const rechne = () => {
    // Dasselbe Team auf beiden Seiten: die Seiten tauschen
    if (heim.value === gast.value) [heim.value, gast.value] = [vorher[1], vorher[0]];
    vorher = [heim.value, gast.value];
    const [h, g] = vorher.map((name) => teams.find((t) => t.team === name));
    const d = h.rating - g.rating, { p, z } = wahrscheinlichkeiten(modell, d), delta = aenderungen(modell, d);
    $("sim-bahn").innerHTML = `<div class="heim">${sicher(h.team)}</div>${balken(p)}<div class="gast">${sicher(g.team)}</div>`;
    const summe = z.reduce((a, v) => a + Math.exp(v), 0);
    $("sim-rechnung").innerHTML = `<h2>So kommt das Ergebnis zustande</h2>
      <p>${sicher(h.team)} hat ${zahl(h.rating)} Punkte, ${sicher(g.team)} ${zahl(g.rating)}. Die Differenz beträgt ${zahl(d, 0, true)}. Der Heimvorteil steckt im ersten Wert <i>z</i>.</p>
      <div class="breit"><table><thead><tr><th scope="col">Ausgang</th><th scope="col" class="z"><i>z</i></th><th scope="col" class="z"><i>e</i><sup><i>z</i></sup></th>
      <th scope="col" class="z">geteilt durch ${zahl(summe, 3)}</th><th scope="col" class="z">Rating ${sicher(h.team)} danach</th><th scope="col" class="z">Rating ${sicher(g.team)} danach</th></tr></thead><tbody>
      ${AUSGAENGE.map((a, k) => `<tr><th scope="row">${a}</th><td class="z">${zahl(z[k], 3)}</td><td class="z">${zahl(Math.exp(z[k]), 3)}</td><td class="z">${prozent(p[k], 1)}</td>
        <td class="z">${zahl(h.rating + delta[k])} (${zahl(delta[k], 1, true)})</td><td class="z">${zahl(g.rating - delta[k])} (${zahl(-delta[k], 1, true)})</td></tr>`).join("")}
      </tbody></table></div>`;
  };
  heim.addEventListener("change", rechne);
  gast.addEventListener("change", rechne);
  $("sim-tausch").addEventListener("click", () => { [heim.value, gast.value] = [gast.value, heim.value]; rechne(); });
  rechne();
}

// --- Live-Bilanz -------------------------------------------------------------------------

function kennzahlen(k) {
  return `<div class="breit"><table><thead><tr><th scope="col">${k.spiele} ${k.spiele === 1 ? "Spiel" : "Spiele"}</th><th scope="col" class="z">Log Loss</th><th scope="col" class="z">Brier Score</th><th scope="col" class="z">Trefferquote</th></tr></thead><tbody>
    ${k.tabelle.map((z) => `<tr><th scope="row">${z.name}</th><td class="z">${zahl(z.log_loss, 3)}</td><td class="z">${zahl(z.brier, 3)}</td><td class="z">${prozent(z.treffer, 1)}</td></tr>`).join("")}
    </tbody></table></div>`;
}

function zeigeBilanz({ bilanz, runde }) {
  const ziel = $("ansicht-bilanz");
  if (!bilanz) {
    const wann = runde?.art === "vorschau" ? ` Die nächsten Tipps erscheinen am ${tag(runde.ab)}.` : "";
    ziel.innerHTML = `<h1>Noch kein gewerteter Tipp</h1>
      <p class="vorspann">Hier steht nach jedem Spiel, wie gut die veröffentlichten Tipps waren.${wann}</p>
      <h2>Woran sich das Modell messen muss</h2>
      <div class="breit"><table><thead><tr><th scope="col">Vergleich</th><th scope="col">Frage</th></tr></thead><tbody>
      <tr><th scope="row">Gleichverteilung</th><td>Ist das Modell besser als blindes Raten mit je einem Drittel?</td></tr>
      <tr><th scope="row">Liga-Häufigkeiten</th><td>Ist es besser als die festen Anteile der letzten 25 Saisons? Das ist die Hauptfrage.</td></tr>
      <tr><th scope="row">Buchmacherquoten</th><td>Wie nahe kommt es an die Erwartung des Marktes? Dieser Vergleich folgt später.</td></tr></tbody></table></div>
      <p>Das Gesamturteil fällt erst nach Saisonende. Eine einzelne Runde sagt fast nichts: Bei zehn Spielen schwankt die Trefferquote um bis zu 31 Prozentpunkte nach oben oder unten.</p>`;
    return;
  }
  const g = bilanz.gesamt;
  let urteil = "Die ersten Tipps sind veröffentlicht. Noch ist kein getipptes Spiel beendet.";
  if (g) {
    const besser = g.differenz < 0;
    const spanne = g.intervall && `Das 95-%-Intervall reicht von ${zahl(g.intervall[0], 3, true)} bis ${zahl(g.intervall[1], 3, true)}. ${g.intervall[0] < 0 && g.intervall[1] > 0 ? "Es enthält die Null, die Hauptfrage ist also offen." : ""}`;
    urteil = `Bisher liegt das Elo-Modell beim Log Loss um ${zahl(Math.abs(g.differenz), 3)} ${besser ? "besser" : "schlechter"} als die Liga-Häufigkeiten. ${spanne || "Für eine Aussage sind es noch zu wenige Spiele."}`;
  }
  const status = { gewertet: "", offen: "offen", verschoben: "verschoben", "zu spät": "zu spät, zählt nicht" };
  const zeilen = [...bilanz.tipps].reverse().map((s) => {
    const o = s.tore && s.status === "gewertet" ? ausgang(s.tore) : null;
    return `<tr><td>${s.anpfiff ? kurz(s.anpfiff) : "offen"}</td><th scope="row">${sicher(s.heim)} – ${sicher(s.gast)}</th><td class="z">${s.tore ? `${s.tore[0]}:${s.tore[1]}` : status[s.status]}</td>
      ${s.p.map((p, i) => `<td class="z">${i === o ? `<strong>${prozent(p)}</strong>` : prozent(p)}</td>`).join("")}<td><a href="${sicher(s.adresse)}">Nachweis</a></td></tr>`;
  });
  const kal = g && g.spiele >= 50 ? `<h2>Kalibrierung</h2><p>Von allen Prognosen in einer Gruppe sollte etwa der prognostizierte Anteil eintreten.</p>
    <div class="breit"><table><thead><tr><th scope="col">Ausgang</th><th scope="col">Prognose</th><th scope="col" class="z">Spiele</th><th scope="col" class="z">Mittlere Prognose</th><th scope="col" class="z">Eingetreten</th></tr></thead><tbody>
    ${bilanz.kalibrierung.map((k) => `<tr><th scope="row">${k.ausgang}</th><td>${k.gruppe}</td><td class="z">${k.spiele}</td><td class="z">${prozent(k.prognose, 1)}</td><td class="z">${prozent(k.beobachtet, 1)}</td></tr>`).join("")}</tbody></table></div>` : "";
  ziel.innerHTML = `<h1>${g ? `Live-Bilanz nach ${g.spiele} ${g.spiele === 1 ? "Spiel" : "Spielen"}` : "Live-Bilanz"}</h1>
    <p class="vorspann">${urteil}</p>${bilanz.vorlaeufig ? `<p class="leise">Vorläufiger Stand. Das Gesamturteil folgt nach Saisonende.</p>` : ""}
    ${g ? kennzahlen(g) : ""}${bilanz.ohne_unvollstaendige ? `<h2>Ohne unvollständige Tipps</h2>${kennzahlen(bilanz.ohne_unvollstaendige)}` : ""}${kal}
    <h2>Alle Live-Tipps</h2><p>Fett ist die Wahrscheinlichkeit, die der tatsächliche Ausgang erhalten hatte.</p>
    <div class="breit"><table><thead><tr><th scope="col">Datum</th><th scope="col">Spiel</th><th scope="col" class="z">Ergebnis</th>${AUSGAENGE.map((a) => `<th scope="col" class="z">${a}</th>`).join("")}<th scope="col">Release</th></tr></thead><tbody>${zeilen.join("")}</tbody></table></div>
    ${bilanz.ohne_tipp.length ? `<h2>Spiele ohne Tipp</h2><div class="breit"><table><thead><tr><th scope="col">Datum</th><th scope="col">Spiel</th><th scope="col">Grund</th></tr></thead><tbody>
    ${bilanz.ohne_tipp.map((s) => `<tr><td>${kurz(s.anpfiff)}</td><th scope="row">${sicher(s.heim)} – ${sicher(s.gast)}</th><td>${sicher(s.grund)}</td></tr>`).join("")}</tbody></table></div>` : ""}`;
}

// --- Start -------------------------------------------------------------------------------

const BEREICHE = ["spiele", "rangliste", "simulator", "bilanz", "methodik"];

function zeigeBereich(fokus) {
  const name = BEREICHE.includes(location.hash.slice(1)) ? location.hash.slice(1) : BEREICHE[0];
  BEREICHE.forEach((b) => { $(`ansicht-${b}`).hidden = b !== name; });
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.hash === `#${name}`) { a.setAttribute("aria-current", "page"); a.scrollIntoView({ block: "nearest", inline: "nearest" }); }
    else a.removeAttribute("aria-current");
  });
  const titel = $(`ansicht-${name}`).querySelector("h1")?.textContent;
  document.title = titel ? `${titel} | Premier-League-Prognosen` : "Premier-League-Prognosen";
  if (fokus) { scrollTo(0, 0); $("inhalt").focus({ preventScroll: true }); }
}

try {
  const antwort = await fetch("daten.json", { cache: "no-cache" });
  if (!antwort.ok) throw new Error(antwort.status);
  const daten = await antwort.json();
  [zeigeSpiele, zeigeRangliste, zeigeSimulator, zeigeBilanz].forEach((f) => f(daten));
  $("warnung").textContent = daten.warnung ?? "";
  $("warnung").hidden = !daten.warnung;
  $("datenstand").textContent = `Letztes berücksichtigtes Spiel: ${tag(daten.letztes_spiel)}. Zuletzt geändert am ${tag(daten.erstellt)}, ${uhr(daten.erstellt)} Uhr. Modell ${daten.modell.version}.`;
} catch (fehler) {
  console.error(fehler);
  $("warnung").textContent = "Die Daten konnten nicht geladen werden. Bitte die Seite neu laden.";
  $("warnung").hidden = false;
}
zeigeBereich(false);
addEventListener("hashchange", () => zeigeBereich(true));
