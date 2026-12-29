import { kleineTafel } from "./led.js";
import { eloGrafik } from "./elo.js";
import { EN, sag } from "./sprache.js";

const $ = (id) => document.getElementById(id), wurzel = document.documentElement;
const AUSGAENGE = sag(["Heimsieg", "Unentschieden", "Auswärtssieg"], ["Home win", "Draw", "Away win"]);

// Aufbau eines Bereichs wie auf den Projektseiten der Hauptseite: Zeile, Schlagzeile, Einleitung, Kennzahlen
const schlagzeile = (zeile, titel, text, kennzahlen = []) => `<div class="band nhero"><div class="wrap"><p class="note">${zeile}</p><h1>${titel}</h1>
  <p class="vorspann">${text}</p>${kennzahlen.length ? `<div class="kpis">${kennzahlen.map(([wert, was]) => `<div class="kpi"><div class="big">${wert}</div><span>${was}</span></div>`).join("")}</div>` : ""}</div></div>`;
const abschnitt = (id, titel, text, inhalt) => `<div class="band" id="${id}"><div class="wrap"><h2>${titel}</h2><p class="vorspann">${text}</p>${inhalt}</div></div>`;

// --- Zahlen und Zeiten. Zeiten erscheinen überall in Schweizer Zeit, mit Sommerzeit. -------------------

const zahl = (x, stellen = 0, vorzeichen = false) => {
  const r = Number(x.toFixed(stellen)) || 0;
  const text = Math.abs(r).toFixed(stellen).replace(/\B(?=(\d{3})+(?!\d))(?<!\.\d*)/g, sag("’", ",")).replace(".", sag(",", "."));
  return (r < 0 ? "−" : vorzeichen && r > 0 ? "+" : "") + text;
};
const prozent = (p, stellen = 0) => `${zahl(100 * p, stellen)}${sag("\u00a0", "")}%`;
const datum = (t, optionen) => new Intl.DateTimeFormat(sag("de-CH", "en-GB"), { timeZone: "Europe/Zurich", ...optionen }).format(new Date(t));
const tag = (t) => datum(t, { weekday: "long", day: "numeric", month: "long" }).replace(/(\d\.) /, "$1\u00a0");
const uhr = (t) => datum(t, { hour: "2-digit", minute: "2-digit" });
const versatz = (t) => new Intl.DateTimeFormat("en", { timeZone: "Europe/Zurich", timeZoneName: "shortOffset" }).formatToParts(new Date(t)).find((x) => x.type === "timeZoneName").value.replace("GMT", "UTC");
const kurz = (t) => (EN ? datum(t, { weekday: "short", day: "numeric", month: "short" }).replace(",", "") : datum(t, { weekday: "short", day: "numeric", month: "numeric" }));
const sicher = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const ausgang = ([h, g]) => (h > g ? 0 : h === g ? 1 : 2);

// --- Das Spielfeld -----------------------------------------------------------------------

// Die Wahrscheinlichkeiten stehen auf einer kleinen LED-Anzeige. Die Zahlen gibt es für Vorleseprogramme auch als Text.
const inWorten = (s) => sag(`Sieg ${s.heim} ${prozent(s.p[0])}, Unentschieden ${prozent(s.p[1])}, Sieg ${s.gast} ${prozent(s.p[2])}`,
  `${s.heim} win ${prozent(s.p[0])}, draw ${prozent(s.p[1])}, ${s.gast} win ${prozent(s.p[2])}`);
const GEGEN = sag("gegen", "against"), KEIN_TIPP = sag("Kein Tipp", "No prediction");
const paarung = (s) => `${sicher(s.heim)} ${sag("–", "v")} ${sicher(s.gast)}`;
const wannSpiel = (s) => sag(`${kurz(s.anpfiff)}, ${uhr(s.anpfiff)} Uhr`, `${kurz(s.anpfiff)} at ${uhr(s.anpfiff)}`);
const stand = (tore) => tore.join(sag(":", "–"));

// Die Wappen sind in 3D vorgerechnet: Jede Datei zeigt 21 Ansichten nebeneinander, von links bis rechts gedreht.
const WAPPEN = new Set(["arsenal", "aston-villa", "bournemouth", "brentford", "brighton", "chelsea", "coventry", "crystal-palace", "everton", "fulham",
  "hull", "ipswich", "leeds", "liverpool", "man-city", "man-united", "newcastle", "nottm-forest", "sunderland", "tottenham"]);
const wappenDatei = (name) => { const d = name.toLowerCase().replace(/[^a-z ]/g, "").replace(/ +/g, "-"); return WAPPEN.has(d) ? `wappen/${d}.webp` : null; };
// Fertig verkleinerte Wappen für die Rangliste. Der Browser rechnet die grossen Bilder sonst unscharf herunter.
const kleinesWappen = (datei) => `image-set(${[34, 68, 102].map((px, i) => `url(${datei.replace("wappen/", "wappen/klein/").replace(".webp", `-${px}.webp`)}) ${i + 1}x`).join(",")})`;
const wappen = (name, seite) => { const d = wappenDatei(name); return d ? `<span class="wappen ${seite}" data-datei="${d}" aria-hidden="true"></span>` : ""; };

function bahn(s, i) {
  const wann = s.tore ? `${s.tore.join(sag(" zu ", " to "))}, ${sag("beendet", "finished")}` : wannSpiel(s);
  return `<li class="bahn"><div class="schirm"><canvas role="img" aria-label="${sicher(`${s.heim} ${GEGEN} ${s.gast}, ${wann}. ${s.p ? inWorten(s) : KEIN_TIPP}`)}"></canvas>${wappen(s.heim, "heim")}${wappen(s.gast, "gast")}
    <div aria-hidden="true"><span class="name heim">${sicher(s.heim)}</span><span class="name gast">${sicher(s.gast)}</span><span class="klein datum">${kurz(s.anpfiff)}</span><span class="klein ${s.p ? "remis" : "ohne"}">${s.p ? sag("Remis", "Draw") : sag("kein Tipp", "no prediction")}</span></div></div>
    <button type="button" class="waehlen" data-spiel="${i}" aria-label="${sag(`${sicher(s.heim)} gegen ${sicher(s.gast)} gross zeigen`, `Enlarge ${sicher(s.heim)} against ${sicher(s.gast)}`)}"></button></li>`;
}

// Die Bühne: Stadion von aussen, Rasen mit grosser Tafel, Kabine mit allen Spielen
const ZEICHEN = (art, pfad) => `<svg class="${art}" viewBox="0 0 24 24" aria-hidden="true">${pfad}</svg>`;
const KNOPF = (was, name, zeichen) => `<button type="button" class="zug" ${was} aria-label="${name}">${zeichen}</button>`;
const PFEILE = (was) => `${KNOPF(`data-${was}="-1"`, sag("Vorheriges Spiel", "Previous match"), ZEICHEN("strich", '<path d="M15.5 3.5 7 12l8.500 8.500"/>'))}<p></p>${KNOPF(`data-${was}="1"`, sag("Nächstes Spiel", "Next match"), ZEICHEN("strich", '<path d="M8.500 3.500 17 12l-8.500 8.500"/>'))}`;
// Die Knöpfe des Startbilds stehen in der HTML-Datei, damit sie vor allem anderen erscheinen
const START = document.querySelector(".s-start").innerHTML;
// Die Knöpfe werden mit den Daten neu gesetzt. Sie blenden dort weiter ein, wo sie gerade stehen, statt von vorn zu beginnen.
const knopfZeit = () => {
  const knopf = document.querySelector(".s-start .btn"), lauf = knopf?.getAnimations().find((a) => a.animationName);
  return lauf ? Math.round(lauf.currentTime ?? 0) + (parseFloat(getComputedStyle(knopf).getPropertyValue("--schon")) || 0) : 9999;
};
const buehne = (titel, filter, knopf) => `<div class="flug-bild"><canvas class="flug-film" aria-hidden="true"></canvas>
  <div class="station s-start an" style="--schon: ${knopfZeit()}ms">${START.replace(/(data-hinab="">)[^<]*/, `$1${knopf}`)}</div>
  <div class="station s-rasen" inert><div class="tafel-leiste">${PFEILE("schritt")}<button type="button" class="zug pause" aria-label="${sag("Automatischen Wechsel anhalten", "Pause rotation")}">${ZEICHEN("halt", '<rect x="6" y="4.5" width="4" height="15" rx="1.6"/><rect x="14" y="4.5" width="4" height="15" rx="1.6"/>')}${ZEICHEN("weiter", '<path d="M8 5.600v12.800a1 1 0 0 0 1.500.860l10.600-6.400a1 1 0 0 0 0-1.720L9.500 4.740A1 1 0 0 0 8 5.600Z"/>')}</button><button type="button" class="btn" data-kabine>${sag("Alle Spiele", "All matches")}</button></div></div>
  <div class="station s-kabine" inert><div class="fhead" id="tipps"><h1>${titel}</h1>${filter}</div><div class="plaetze"></div><span class="hinunter" aria-hidden="true">${ZEICHEN("strich", '<path d="m4.500 8.500 7.500 7.500 7.500-7.500"/>')}</span></div>
  <div class="station s-gross" role="dialog" aria-label="${sag("Spiel gross", "Match close-up")}" inert><div class="tafel-leiste">${PFEILE("nachbar")}${KNOPF("data-zu", sag("Schliessen", "Close"), ZEICHEN("strich", '<path d="m5.500 5.500 13 13m0-13-13 13"/>'))}</div></div>
</div><div class="flug-weg"><i class="halt-hier"></i></div>`;

// Anteil des Scrollwegs: Start, Flug auf den Rasen, Halt vor der Tafel, Flug in die Kabine, Halt
const WEG = [0.02, 0.4, 0.53, 0.94];
// Die grosse Tafel geht alle 3 Sekunden weich zum nächsten Spiel. Nach einer eigenen Wahl bleibt sie länger stehen.
// Ab hier sind die Tafeln der Kabine an und lassen sich anklicken, auch während man noch hineinfliegt
const KABINE = 0.945;
const TAKT = 3000, HALTEN = 10000;
async function belebeFlug(ziel, spiele) {
  const teil = ziel.querySelector(".flug"), weg = ziel.querySelector(".flug-weg"), liste = ziel.querySelector(".liste"), [start, rasen, kabine, gross] = ["start", "rasen", "kabine", "gross"].map((n) => ziel.querySelector(`.s-${n}`));
  const plaetze = ziel.querySelector(".plaetze"), pause = ziel.querySelector(".pause"), raumEl = $("raum");
  const fuerTafel = (s) => ({ ...s, bilder: [wappenDatei(s.heim), wappenDatei(s.gast)], datum: kurz(s.anpfiff), zeit: s.tore ? stand(s.tore) : uhr(s.anpfiff), eingetreten: s.tore ? ausgang(s.tore) : null });
  const karten = [...ziel.querySelectorAll(".bahn")], mitTipp = spiele.map((s, i) => i).filter((i) => spiele[i].p);
  const beschreibe = (s) => `<strong>${paarung(s)}</strong><span>${s.p ? sicher(inWorten(s)) : KEIN_TIPP}</span>`;
  let film = null, aktuell = mitTipp[0] ?? null, angehalten = RUHIG.matches, uhrwerk = 0, stelle = 0, soll = 0, davor = 0, wo = "", offen = null, seite = 0, ab = 0, rueck = null;

  // --- Grosse Tafel auf dem Rasen
  const nachbar = (schritt) => mitTipp[(mitTipp.indexOf(aktuell) + schritt + mitTipp.length) % mitTipp.length];
  const plane = (ms = TAKT) => {
    clearTimeout(uhrwerk);
    if (!angehalten) uhrwerk = setTimeout(() => { if (wo === "rasen" && !document.hidden && !haelt && !rasen.querySelector(":focus-visible") && mitTipp.length > 1) waehle(nachbar(1)); plane(); }, ms);
  };
  const waehle = (i, richtung = 1) => { aktuell = i; rasen.querySelector("p").innerHTML = `<strong>${paarung(spiele[i])}</strong><span class="nurton">${sicher(inWorten(spiele[i]))}</span>`; film?.tafel.spiel(fuerTafel(spiele[i]), richtung); };
  const zeigePause = () => { pause.classList.toggle("an", angehalten); pause.setAttribute("aria-label", angehalten ? sag("Automatischen Wechsel starten", "Start rotation") : sag("Automatischen Wechsel anhalten", "Pause rotation")); };
  // Die Maus hält den Wechsel nur an, wenn sie sich über der Leiste bewegt. Nach dem Flug liegt sie dort oft zufällig.
  let haelt = false; const leiste = rasen.querySelector(".tafel-leiste");
  leiste.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse" && (e.movementX || e.movementY)) haelt = true; });
  leiste.addEventListener("pointerleave", () => { haelt = false; });
  if (aktuell === null) rasen.hidden = true; else waehle(aktuell);
  zeigePause();
  rasen.addEventListener("click", (e) => {
    const k = e.target.closest("[data-schritt]"), text = rasen.querySelector("p");
    if (k) { text.setAttribute("aria-live", "polite"); waehle(nachbar(Number(k.dataset.schritt)), Number(k.dataset.schritt)); setTimeout(() => text.removeAttribute("aria-live"), 500); plane(HALTEN); }
    else if (e.target.closest(".pause")) { angehalten = !angehalten; zeigePause(); plane(600); }
  });

  // --- Die Spiele in der Kabine
  const seiten = Math.ceil(spiele.length / 10);
  function belege() {
    const hier = spiele.slice(seite * 10, seite * 10 + 10); ab = film.belege(hier.map(fuerTafel));
    plaetze.innerHTML = hier.map((s, n) => `<button type="button" data-platz="${seite * 10 + n}" aria-label="${sicher(`${s.heim} ${GEGEN} ${s.gast}, ${wannSpiel(s)}. ${s.p ? inWorten(s) : KEIN_TIPP}. ${sag("Heranholen", "Zoom in")}`)}"></button>`).join("")
      + (seiten > 1 ? `<button type="button" class="btn ghost mehr" data-seite>${sag("Weitere Spiele", "More matches")}</button>` : "");
    lege(); filtere();
  }
  const platz = (i) => i - seite * 10 + ab;
  function lege() { const r = film.rechtecke(stelle < KABINE ? 1 : stelle); plaetze.querySelectorAll("[data-platz]").forEach((k) => { const q = r[platz(Number(k.dataset.platz))]; if (q) k.style.cssText = `left:${q.x}px;top:${q.y}px;width:${q.b}px;height:${q.h}px`; }); }
  let tagwahl = "";
  const passt = (i) => !tagwahl || kurz(spiele[i].anpfiff) === tagwahl;
  function filtere() {
    karten.forEach((z, i) => { z.hidden = !passt(i); });
    plaetze.querySelectorAll("[data-platz]").forEach((k) => { k.disabled = !passt(Number(k.dataset.platz)); });
    film?.dunkel(new Set(spiele.map((s, i) => i).filter((i) => Math.floor(i / 10) === seite && !passt(i)).map(platz)));
  }
  const zeige = (k) => { const i = k ? Number(k.dataset.platz) : null; film?.zeige(i === null ? null : platz(i)); };
  plaetze.addEventListener("pointerover", (e) => { if (e.pointerType === "mouse") zeige(e.target.closest("[data-platz]")); });
  plaetze.addEventListener("pointerleave", () => zeige(null));
  plaetze.addEventListener("focusin", (e) => zeige(e.target.closest("[data-platz]")));
  function oeffne(i, von) {
    if (Math.floor(i / 10) !== seite) { seite = Math.floor(i / 10); belege(); }
    if (von) rueck = von;
    offen = i; zeige(null); film.zoome(platz(i)); gross.querySelector("p").innerHTML = beschreibe(spiele[i]); teil.classList.add("nah"); stationen();
    if (von) gross.querySelector("[data-zu]").focus({ preventScroll: true });
  }
  function schliesse(fokus) { if (offen === null) return; offen = null; film.zoome(null); teil.classList.remove("nah"); stationen(); if (fokus) rueck?.focus({ preventScroll: true }); }
  const weiter = (schritt) => { const o = spiele.map((s, i) => i).filter(passt); oeffne(o[(o.indexOf(offen) + schritt + o.length) % o.length]); };
  ziel.addEventListener("click", (e) => {
    const p = e.target.closest("[data-platz], [data-spiel]"), n = e.target.closest("[data-nachbar]"), t = e.target.closest("[data-tag]");
    if (t) { tagwahl = t.dataset.tag; ziel.querySelectorAll("[data-tag]").forEach((k) => k.setAttribute("aria-pressed", k === t)); filtere(); dispatchEvent(new Event("scroll")); }
    else if (e.target.closest("[data-seite]")) { seite = (seite + 1) % seiten; belege(); }
    else if (p && film) oeffne(Number(p.dataset.platz ?? p.dataset.spiel), p);
    else if (n) weiter(Number(n.dataset.nachbar));
    else if (offen !== null && !e.target.closest(".tafel-leiste") || e.target.closest("[data-zu]")) schliesse(true);
  });
  addEventListener("keydown", (e) => { if (offen === null) return; if (e.key === "Escape") schliesse(true); else if (e.key === "ArrowRight" || e.key === "ArrowLeft") weiter(e.key === "ArrowRight" ? 1 : -1); });

  // --- Scrollen
  const strecke = () => weg.offsetHeight;
  // Ein Klick fliegt in Ruhe zur nächsten Station. Eigenes Scrollen bricht den Flug ab.
  let reise = 0;
  function zuStelle(anteil, dauer = 4200) {
    document.documentElement.classList.remove("haltepunkt"); rollt = null; const von = scrollY, nach = teil.offsetTop + anteil * strecke(), nr = ++reise; let ab0 = null;
    if (RUHIG.matches) return scrollTo(0, nach);
    const zug = (jetzt) => { if (nr !== reise) return; ab0 ??= jetzt; const t = Math.min(1, (jetzt - ab0) / dauer), e = t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) ** 2; scrollTo({ top: von + (nach - von) * e, behavior: "instant" }); if (t < 1) requestAnimationFrame(zug); };
    requestAnimationFrame(zug);
  }
  for (const art of ["wheel", "touchstart", "keydown", "hashchange"]) addEventListener(art, () => { reise++; }, { passive: true });
  ziel.addEventListener("click", (e) => { if (e.target.closest("[data-hinab]")) { e.preventDefault(); if (film) zuStelle((WEG[1] + WEG[2]) / 2); else if (teil.classList.contains("ohne-flug")) ziel.querySelector(".liste").scrollIntoView(); else gleichLos = true; } else if (e.target.closest("[data-kabine]")) zuStelle(1); });
  // --- Widerstand am Ende der Kabine: Das Scrollen rollt hier weich aus, erst ein neues Scrollen führt weiter nach unten.
  // Während des ganzen Flugs rollt die Seite selbst statt der Browser. Er lässt sich mitten im Schwung nicht mehr bremsen
  // und würde über die Grenze hinausschiessen.
  let durch = false, ankunft = 0, letztes = 0, staerke = 0, rollt = null;
  let gleichLos = false; // schon geklickt, bevor der Flug bereit war
  const grenze = () => Math.floor(teil.offsetTop + strecke());
  function rolle(nach) {
    const g = grenze(), neu = rollt === null; rollt = Math.max(0, Math.min(g, nach)); if (!neu) return;
    if (RUHIG.matches) { scrollTo({ top: rollt, behavior: "instant" }); rollt = null; return; }
    let ort = scrollY, davor = performance.now();
    const zug = (jetzt) => {
      if (rollt === null) return;
      const dt = Math.min(0.05, Math.max(0, jetzt - davor) / 1000); davor = jetzt; ort += (rollt - ort) * (1 - Math.exp(-dt * 13)); const fertig = Math.abs(rollt - ort) < 0.6; if (fertig) ort = rollt;
      scrollTo({ top: ort, behavior: "instant" }); if (fertig) rollt = null; else requestAnimationFrame(zug);
    };
    requestAnimationFrame(zug);
  }
  function rad(e) {
    const jetzt = e.timeStamp, y = scrollY, g = grenze(), weite = e.deltaY * (e.deltaMode === 1 ? 32 : e.deltaMode === 2 ? innerHeight : 1);
    if (!film || e.ctrlKey || offen !== null || !weite || y > g + 2) { rollt = null; return; }
    if (!e.cancelable) { rollt = null; if (weite > 0 && y + weite > g) durch = true; return; } // der Browser rollt schon, dann ohne Halt weiter
    if (weite < 0) { e.preventDefault(); durch = false; ankunft = 0; letztes = jetzt; staerke = 0; rolle((rollt ?? y) + weite); return; }
    // Neu ist ein Scrollen nach einer kurzen Pause oder wenn es deutlich stärker wird als der auslaufende Schwung.
    // Wer ohne Pause kräftig weiterdreht, kommt nach knapp einer Sekunde ebenfalls durch.
    const frisch = jetzt - letztes > 130 || (weite > 24 && weite > staerke * 1.6 && jetzt - ankunft > 300);
    letztes = jetzt; staerke = weite;
    if (durch) return;
    if (y >= g - 2 && rollt === null) { if ((frisch && (!ankunft || jetzt - ankunft > 260)) || (ankunft && weite >= 40 && jetzt - ankunft > 900)) { durch = true; return; } ankunft ||= jetzt; e.preventDefault(); return; }
    e.preventDefault(); const nach = (rollt ?? y) + weite; if (nach >= g) ankunft ||= jetzt; rolle(nach);
  }
  addEventListener("keydown", (e) => {
    const weite = { ArrowDown: 40, PageDown: innerHeight * 0.875, " ": innerHeight * 0.875, End: 0 }[e.key], y = scrollY, g = grenze();
    if (!film || weite === undefined || e.shiftKey || offen !== null || (e.key === " " && e.target.closest?.("a, button, summary")) || y > g + 2) return;
    if (e.key === "End" || (y >= g - 2 && !e.repeat)) { durch = true; return; }
    if (!durch && (rollt ?? y) + weite >= g) { e.preventDefault(); ankunft ||= e.timeStamp; rolle(g); }
  });
  addEventListener("pointerdown", () => { rollt = null; }, { passive: true });
  // Am Handy bremst der Browser selbst: Der Haltepunkt gilt nur für ein Wischen, das oberhalb beginnt
  addEventListener("touchstart", () => { document.documentElement.classList.toggle("haltepunkt", !!film && offen === null && scrollY < grenze() - 6); }, { passive: true });
  addEventListener("wheel", rad, { passive: false });
  addEventListener("scroll", () => {
    const y = scrollY, g = grenze(); if (y < g - 4) { durch = false; ankunft = 0; }
    teil.classList.toggle("am-ende", Math.abs(y - g) < 4);
  }, { passive: true });
  function stationen() {
    const s = stelle, L = film?.landung ?? 0.5, neu = s < 0.012 ? "start" : Math.abs(s - L) < 0.02 ? "rasen" : s > KABINE ? "kabine" : "";
    const zustand = offen !== null ? "gross" : neu;
    if (neu !== wo) { wo = neu; if (neu === "rasen") plane(TAKT); }
    for (const [n, el] of Object.entries({ start, rasen, kabine, gross })) { const an = n === zustand; el.classList.toggle("an", an); el.inert = !an; }
    toene();
  }
  // Vor der hellen Kabine wird die Schrift der Leiste dunkel, solange das Kabinenbild hinter ihr steht
  function toene() {
    // Sobald die Liste kommt, wird die Kabine dunkel und ihre Überschrift geht in die der Liste über
    const schmal = teil.classList.contains("schmal"), sichtbar = teil.classList.contains("fliegt") && offen === null ? (innerHeight - liste.getBoundingClientRect().top) / innerHeight : 0;
    teil.classList.toggle("mit-liste", sichtbar > 0.12);
    document.body.classList.toggle("hell", stelle > 0.885 && offen === null && !schmal && sichtbar < 0.13);
    document.body.classList.toggle("ueber-text", schmal ? stelle > 0.885 : liste.getBoundingClientRect().top < 84); // Text, der unter der Leiste durchläuft, wird unscharf
  }
  addEventListener("scroll", toene, { passive: true });
  function lies() {
    const p = Math.max(0, (scrollY - teil.offsetTop) / Math.max(1, strecke())), L = film.landung;
    soll = p < WEG[0] ? 0 : p < WEG[1] ? (L * (p - WEG[0])) / (WEG[1] - WEG[0]) : p < WEG[2] ? L : p < WEG[3] ? L + ((1 - L) * (p - WEG[2])) / (WEG[3] - WEG[2]) : 1;
    if (RUHIG.matches) soll = soll < L / 2 ? 0 : soll < (1 + L) / 2 ? L : 1; // ohne Flug: direkt von Station zu Station
    if (offen !== null && soll < 0.93) schliesse(false);
    // Die Liste schiebt sich vor die Kabine
    teil.style.setProperty("--decke", Math.min(1, Math.max(0, (p - 1) * strecke() / innerHeight + 0.1)).toFixed(3));
  }
  function schritt(jetzt) {
    requestAnimationFrame(schritt); if (wurzel.classList.contains("geht")) return; // beim Verlassen der Seite steht das Bild still
    const dt = Math.min(0.05, (jetzt - davor) / 1000); davor = jetzt; const vorher = soll; lies();
    if (Math.abs(soll - vorher) > 0.5) { stelle = soll; wo = ""; } // Sprung über das Menü: ohne Flug
    const rest = soll - stelle; if (rest === 0 && wo) return;
    stelle = RUHIG.matches || Math.abs(rest) < 0.00003 ? soll : stelle + rest * (1 - Math.exp(-dt * 7));
    film.fliege(stelle); stationen(); if (wo === "kabine") lege();
    // Der Löwe fliegt am Betrachter vorbei, dahinter übernimmt der Flug
    const t = Math.min(1, stelle / 0.07); teil.style.setProperty("--film", Math.min(1, t * 1.6).toFixed(3)); vorbei = t; raum?.flieg(t); if (raumEl.classList.toggle("weg", t >= 1) !== verdeckt) { verdeckt = !verdeckt; spieleFilm(); }
  }
  stationen(); const vonOben = hoehe === null && !bereich() && scrollY <= 4;
  try {
    await zuSehen; const antwort = await fetch("flug/kamera.json"); if (!antwort.ok) throw new Error(antwort.status);
    const werte = await antwort.json(); if (werte.nurQuer && innerWidth / innerHeight < 0.85) throw new Error("Hochformat fehlt noch");
    const { flug } = await import("./flug.js");
    film = await flug({ leinwand: ziel.querySelector(".flug-film"), kamerawerte: werte, beimStart: () => plane(6000), freigabe: !vonOben ? null : Promise.race([loeweDa, regung]) });
    film.rand = () => ({ oben: 84, unten: gross.querySelector(".tafel-leiste").offsetHeight + 44 }); film.beiGroesse = () => { const b = ziel.querySelector(".flug-bild"); teil.classList.toggle("schmal", b.clientWidth < 960 || b.clientWidth / b.clientHeight < 1.52); lege(); };
    if (aktuell !== null) waehle(aktuell); belege(); film.beiGroesse(); teil.classList.add("fliegt"); document.body.classList.add("mit-flug");
    springe(); // der Weg des Flugs hat die Seite verlängert
    if (hoehe !== null) for (const ms of [50, 200, 500]) setTimeout(() => { if (hoehe !== null) springe(); }, ms); // der Browser verschiebt die Seite beim Umbau noch einmal
    setTimeout(enthuelle, 260);
    new IntersectionObserver(([e]) => film.sichtbar(e.isIntersecting)).observe(ziel.querySelector(".flug-bild"));
    addEventListener("verlassen", () => film.sichtbar(false)); addEventListener("pageshow", (e) => { if (e.persisted) film.sichtbar(true); });
    lies(); if (!vonOben || soll > 0.35) stelle = soll; wo = ""; // beim Neuladen mitten auf der Seite gleich an der richtigen Stelle, nach dem ersten Scrollen oben weich los
    requestAnimationFrame(schritt); if (gleichLos) zuStelle((WEG[1] + WEG[2]) / 2);
  } catch (fehler) {
    console.warn("Der Flug ist auf diesem Gerät nicht verfügbar. Die Spiele stehen als Liste darunter.", fehler);
    enthuelle(); document.body.classList.remove("mit-flug"); const y = scrollY, h = strecke(); teil.classList.add("ohne-flug"); if (y > 4) scrollTo({ top: Math.max(0, y - h), behavior: "instant" }); if (gleichLos) ziel.querySelector(".liste").scrollIntoView(); ziel.querySelectorAll(".waehlen").forEach((k) => k.remove());
  }
}

// Die Wappen schauen dem Mauszeiger nach. Ohne Maus drehen sie sich beim Scrollen.
function belebeWappen(ziel) {
  const alle = [...ziel.querySelectorAll(".wappen")].map((el) => ({ el, seite: el.classList.contains("heim") ? 1 : -1, winkel: 0, nah: false }));
  const liste = ziel.querySelector(".bahnen");
  let maus = null, laeuft = false;
  const zeige = (w) => w.el.style.setProperty("--ansicht", Math.round((w.winkel + 40) / 4));
  const schritt = () => {
    let weiter = false;
    for (const w of alle) {
      if (!w.nah) continue;
      const r = w.el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      const soll = RUHIG.matches ? 16 * w.seite
        : maus ? 40 * Math.tanh((maus.x - x) / 320) * Math.min(1, 0.35 + 90 / (Math.abs(maus.y - y) + 1))
          : w.seite * Math.max(-36, Math.min(36, 14 + (y / innerHeight - 0.5) * 70));
      const rest = soll - w.winkel;
      w.winkel = Math.abs(rest) < 0.3 || RUHIG.matches ? soll : w.winkel + rest * 0.12;
      if (w.winkel !== soll) weiter = true;
      zeige(w);
    }
    laeuft = weiter;
    if (weiter) requestAnimationFrame(schritt);
  };
  const an = () => { if (!laeuft) { laeuft = true; requestAnimationFrame(schritt); } };
  // Geladen wird ein Wappen erst, wenn es bald zu sehen ist
  const waechter = new IntersectionObserver((e) => {
    for (const { target, isIntersecting } of e) {
      const w = alle.find((v) => v.el === target);
      w.nah = isIntersecting;
      if (isIntersecting) target.style.backgroundImage = `url("${target.dataset.datei}")`;
    }
    an();
  }, { rootMargin: "500px 0px" });
  alle.forEach((w) => { w.winkel = 16 * w.seite; zeige(w); waechter.observe(w.el); });
  liste.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") { maus = { x: e.clientX, y: e.clientY }; an(); } });
  liste.addEventListener("pointerleave", () => { maus = null; an(); });
  addEventListener("scroll", () => { an(); }, { passive: true });
}

// --- Die Bühne: der Löwenkopf vor dem Film von Wembley ------------------------------------

let verdeckt = false, vorbei = 0; // der Drohnenfilm liegt hinter dem Flug
let raum = null; // die 3D-Szene, sobald sie geladen ist
let loeweSteht; const loeweDa = new Promise((r) => { loeweSteht = r; }), regung = new Promise((r) => { for (const art of ["wheel", "touchstart", "keydown", "pointerdown"]) addEventListener(art, r, { once: true, passive: true }); });
const RUHIG = matchMedia("(prefers-reduced-motion: reduce)");
// Chrome und Edge bereiten die Seite schon im Portfolio vor (portfolio/index.html). Film, Löwe und Flug warten, bis sie wirklich zu sehen ist.
const zuSehen = document.prerendering ? new Promise((r) => document.addEventListener("prerenderingchange", r, { once: true })) : Promise.resolve();

// --- Kommende Spiele ---------------------------------------------------------------------

const HELD_ENDE = `<div class="held">${START.replace(/href="#tipps" data-hinab="">[^<]*/, `href="#bilanz">${sag("Zur Live-Bilanz", "See the live record")}`)}</div>`;

function zeigeSpiele({ runde, rangliste }) {
  if (!runde) {
    $("ansicht-spiele").innerHTML = HELD_ENDE + schlagzeile("Premier League", sag("Die Saison ist zu Ende", "The season is over"),
      sag(`Alle Spiele sind beendet. Die Auswertung steht in der <a href="#bilanz">Live-Bilanz</a>.`, `Every match has been played. You can see how the model did in the <a href="#bilanz">live record</a>.`));
    return;
  }
  const erstes = runde.spiele[0].anpfiff, letztes = runde.spiele.at(-1).anpfiff;
  const lang = (t) => datum(t, { day: "numeric", month: "long" });
  const [t1, m1] = lang(erstes).split(" "), [t2, m2] = lang(letztes).split(" ");
  const bis = Number.parseInt(t2) - Number.parseInt(t1) === 1 ? sag("und", "and") : sag("bis", "to");
  const termin = m1 !== m2 ? `${t1} ${m1} ${sag("bis", "to")} ${t2} ${m2}` : t1 === t2 ? lang(erstes) : `${t1} ${bis} ${t2} ${m1}`;
  // Massgeblich ist der Spieltag der meisten Spiele. Nachholspiele aus anderen Spieltagen werden im Text erwähnt.
  const anzahl = new Map();
  runde.spiele.forEach((s) => { if (s.spieltag) anzahl.set(s.spieltag, (anzahl.get(s.spieltag) ?? 0) + 1); });
  const spieltag = [...anzahl].sort((a, b) => b[1] - a[1])[0]?.[0];
  const andere = spieltag ? runde.spiele.filter((s) => s.spieltag !== spieltag).length : 0;
  const wann = andere ? sag(`${andere === 1 ? "Ein Spiel stammt" : `${andere} Spiele stammen`} aus einem anderen Spieltag. `, `${andere === 1 ? "One match is" : `${andere} matches are`} from another matchweek. `) : "";
  const text = {
    vorschau: sag(`Das ist eine Vorschau. Die gültigen Tipps erscheinen am ${tag(runde.ab)} ab ${uhr(runde.ab)} Uhr und bleiben danach unverändert.`,
      `This is a preview. The final predictions go up on ${tag(runde.ab)}, from ${uhr(runde.ab)}, and won’t change after that.`),
    live: runde.release && sag(`Diese Tipps sind seit ${tag(runde.release.zeit)}, ${uhr(runde.release.zeit)} Uhr <a href="${sicher(runde.release.adresse)}">öffentlich gespeichert</a> und werden nicht mehr geändert.`,
      `These predictions were <a href="${sicher(runde.release.adresse)}">saved publicly</a> on ${tag(runde.release.zeit)} at ${uhr(runde.release.zeit)} and won’t be changed.`),
    verpasst: sag("Die Frist für diese Tipps ist verstrichen. Deshalb gibt es keine Live-Tipps, und die Spiele zählen nicht in der Auswertung.",
      "The deadline for these predictions has passed. There are no live predictions, and the matches don’t count towards the record."),
  }[runde.art];
  const unvollstaendig = runde.vermerk === "unvollständig" ? sag(" Bei der Berechnung fehlte mindestens ein früheres Ergebnis.", " At least one earlier result was missing when they were calculated.") : "";
  const tipps = runde.spiele.filter((s) => s.p), was = tipps.length ? sag("Alle Tipps", "predictions") : sag("Alle Spiele", "matches");
  const titel = spieltag ? sag(`${was} des ${spieltag}. Spieltages`, `Matchweek ${spieltag} ${was}`) : sag(`${was} vom ${termin}`, `All ${was} for ${termin}`);
  // Bei mehreren Tagen lässt sich die Liste nach Tag filtern
  const tage = [...new Set(runde.spiele.map((s) => kurz(s.anpfiff)))];
  const filter = tage.length > 1 ? `<div class="seg" role="group" aria-label="${sag("Tag", "Day")}">${[sag("Alle", "All"), ...tage].map((t, i) => `<button type="button" data-tag="${i ? t : ""}" aria-pressed="${!i}">${t}</button>`).join("")}</div>` : "";
  const ziel = $("ansicht-spiele");
  const hinweis = `<p class="note">${wann}${text ?? ""}${unvollstaendig} ${sag("Alle Zeiten in Schweizer Zeit", "All times are Swiss time")} (${versatz(erstes)}).</p>`;
  ziel.innerHTML = `<div class="flug">${buehne(titel, filter, tipps.length ? sag("Zu den Tipps", "See the predictions") : sag("Zu den Spielen", "See the matches"))}
    <div class="liste"><div class="wrap"><div class="fhead"><h2>${titel}</h2>${filter}</div><ol class="bahnen">${runde.spiele.map(bahn).join("")}</ol></div></div></div>
    <div class="hinweis"><div class="wrap">${hinweis}</div></div>`;
  belebeWappen(ziel);
  document.fonts.load('800 23px "Sofia Sans Condensed"').catch(() => {}).then(() => ziel.querySelectorAll(".schirm canvas").forEach((c, i) => {
    const s = runde.spiele[i];
    kleineTafel(c, { ...s, zeit: s.tore ? stand(s.tore) : uhr(s.anpfiff), eingetreten: s.tore ? ausgang(s.tore) : null });
  }));
  belebeFlug(ziel, runde.spiele);
}

// --- Elo-Rangliste -----------------------------------------------------------------------

function zeigeRangliste({ rangliste, letztes_spiel }) {
  const { teams } = rangliste, ziel = $("ansicht-rangliste");
  ziel.innerHTML = `<div class="band elo" id="elo"><div class="wrap"><h2>${sag(`${sicher(teams[0].team)} führt die Elo-Rangliste an`, `${sicher(teams[0].team)} lead the Elo rankings`)}</h2>
    <p class="vorspann">${sag(`Stand nach allen Spielen bis ${tag(letztes_spiel)}. Ein Durchschnittsteam hat rund 1’500 Punkte.`, `After all matches up to ${tag(letztes_spiel)}. An average team has about 1,500 points.`)}</p>
    <figure class="wand"><figcaption class="elo-text"></figcaption><div class="elo-bild"><ol>${teams.map((t, i) => `<li><button type="button" aria-label="${sicher(`${sag("Rang", "Rank")} ${i + 1}: ${t.team}, ${zahl(t.rating)} ${sag("Punkte", "points")}, ${zahl(t.aenderung, 0, true)} ${sag("seit Saisonstart", "since the start of the season")}`)}">
      <i>${i + 1}</i><span class="elo-wappen"${wappenDatei(t.team) ? ` data-datei="${wappenDatei(t.team)}" style="background-image:${kleinesWappen(wappenDatei(t.team))}"` : ""}></span><b>${sicher(t.team)}</b><strong>${zahl(t.rating)}</strong><em>${zahl(t.aenderung, 0, true)}</em></button></li>`).join("")}</ol></div></figure></div></div>`;
  eloGrafik(ziel.querySelector("figure"), rangliste, { zahl, datum });
}

// --- Live-Bilanz -------------------------------------------------------------------------

// Diese Begriffe stehen auf Deutsch in den Daten
const BEGRIFFE = {
  "Elo-Modell": "Elo model", "Liga-Häufigkeiten": "League averages", "Gleichverteilung": "Equal chances",
  "Heimsieg": "Home win", "Unentschieden": "Draw", "Auswärtssieg": "Away win",
  "Tipp nach der Frist veröffentlicht": "Prediction saved after the deadline", "Kein Tipp für diesen Zeitraum": "No prediction for this round",
};
const begriff = (text) => (EN ? BEGRIFFE[text] ?? text.replace(/^(\d+) bis (\d+) %$/, "$1–$2%") : text);
const anzahlSpiele = (n, fall = "Spiele") => `${n} ${n === 1 ? sag("Spiel", "match") : sag(fall, "matches")}`;

function kennzahlen(k) {
  return `<div class="breit"><table><thead><tr><th scope="col">${anzahlSpiele(k.spiele)}</th><th scope="col" class="z">${sag("Log Loss", "Log loss")}</th><th scope="col" class="z">${sag("Brier Score", "Brier score")}</th><th scope="col" class="z">${sag("Trefferquote", "Hit rate")}</th></tr></thead><tbody>
    ${k.tabelle.map((z) => `<tr><th scope="row">${begriff(z.name)}</th><td class="z">${zahl(z.log_loss, 3)}</td><td class="z">${zahl(z.brier, 3)}</td><td class="z">${prozent(z.treffer, 1)}</td></tr>`).join("")}
    </tbody></table></div>`;
}

// Das Modell gegen den Liga-Schnitt. Vor dem ersten Ergebnis steht dort der abgeschlossene Test (ergebnisse/3_kennzahlen.csv), danach die laufende Saison.
const TEST = { spiele: 760, tabelle: [{ name: "Elo-Modell", log_loss: 1.0168, treffer: 0.4987 }, { name: "Liga-Häufigkeiten", log_loss: 1.0834, treffer: 0.4171 }] };
function duell(live) {
  const { spiele, tabelle } = live ?? TEST;
  const [elo, liga] = ["Elo-Modell", "Liga-Häufigkeiten"].map((name) => tabelle.find((z) => z.name === name));
  // Bei wenigen Spielen täuschen Nachkommastellen eine Genauigkeit vor
  const seite = (z, name, vorn) => `<div${vorn ? ` class="vorn"` : ""}><b>${prozent(z.treffer, spiele < 100 ? 0 : 1).replace(/\s*%/, "<small>%</small>")}</b><span>${name}</span></div>`;
  const titel = live ? sag(`Trefferquote nach ${anzahlSpiele(spiele, "Spielen")}`, `Hit rate after ${anzahlSpiele(spiele)}`) : sag("Trefferquote im Test", "Hit rate in the test");
  const satz = live ? sag(`Log Loss ${zahl(elo.log_loss, 3)} gegen ${zahl(liga.log_loss, 3)}, tiefer ist besser`, `Log loss ${zahl(elo.log_loss, 3)} against ${zahl(liga.log_loss, 3)}, lower is better`)
    : sag("760 Spiele aus den Saisons 2024/25 und 2025/26", "760 matches from the 2024/25 and 2025/26 seasons");
  return `<div class="bahn duell"><div class="anzeige"><h3>${titel}</h3><div class="ziffern">${seite(elo, begriff("Elo-Modell"), elo.treffer > liga.treffer)}<i>${sag("gegen", "vs")}</i>${seite(liga, sag("Liga-Schnitt", "League average"), liga.treffer > elo.treffer)}</div><p>${satz}</p></div></div>`;
}
const VORSICHT = `<p class="note">${sag("Das Gesamturteil fällt erst nach Saisonende. Eine einzelne Runde sagt fast nichts: Bei zehn Spielen schwankt die Trefferquote um bis zu 31 Prozentpunkte nach oben oder unten.",
  "The overall verdict has to wait until the season ends. A single round tells you almost nothing: over ten matches, the hit rate can swing by up to 31 percentage points either way.")}</p>`;

function zeigeBilanz({ bilanz, modell }) {
  const ziel = $("ansicht-bilanz");
  if (!bilanz) {
    ziel.innerHTML = abschnitt("live", sag("Live-Bilanz", "Live record"), sag("Noch ist kein Tipp gewertet. Sobald die ersten Spiele beendet sind, muss das Elo-Modell den Liga-Schnitt schlagen.", "No predictions have been scored yet. Once the first matches finish, the Elo model has to beat the league average."), duell() + VORSICHT);
    return;
  }
  const g = bilanz.gesamt;
  let urteil = sag("Die ersten Tipps sind veröffentlicht. Noch ist kein getipptes Spiel beendet.", "The first predictions are out. None of those matches has finished yet.");
  if (g) {
    const besser = g.differenz < 0;
    const spanne = g.intervall && `${sag(`Das 95-%-Intervall reicht von ${zahl(g.intervall[0], 3, true)} bis ${zahl(g.intervall[1], 3, true)}.`, `The 95% interval for the difference runs from ${zahl(g.intervall[0], 3, true)} to ${zahl(g.intervall[1], 3, true)}.`)} ${g.intervall[0] < 0 && g.intervall[1] > 0 ? sag("Es enthält die Null, die Hauptfrage ist also offen.", "It includes zero, so the main question is still open.") : ""}`;
    urteil = `${sag(`Bisher liegt das Elo-Modell beim Log Loss um ${zahl(Math.abs(g.differenz), 3)} ${besser ? "besser" : "schlechter"} als die Liga-Häufigkeiten.`, `So far, the Elo model’s log loss is ${zahl(Math.abs(g.differenz), 3)} ${besser ? "better" : "worse"} than the league averages.`)} ${spanne || sag("Für eine Aussage sind es noch zu wenige Spiele.", "There aren’t enough matches yet to draw a conclusion.")}`;
  }
  const status = { gewertet: "", offen: sag("offen", "to be played"), verschoben: sag("verschoben", "rescheduled"), "zu spät": sag("zu spät, zählt nicht", "too late, doesn’t count") };
  const zeilen = [...bilanz.tipps].reverse().map((s) => {
    const tipp = s.p.indexOf(Math.max(...s.p));
    return `<tr><td>${s.anpfiff ? kurz(s.anpfiff) : sag("offen", "TBC")}</td><th scope="row">${paarung(s)}</th><td class="z">${s.tore ? stand(s.tore) : status[s.status]}</td>
      ${s.p.map((p, i) => `<td class="z">${i === tipp ? `<strong>${prozent(p)}</strong>` : prozent(p)}</td>`).join("")}</tr>`;
  });
  // Zu spät gespeicherte Tipps stehen auch in der Tabelle, zählen aber nicht
  const alle = bilanz.tipps.some((s) => s.status === "zu spät") ? sag("Alle gewerteten Tipps", "All scored predictions") : sag("Alle Tipps", "All predictions");
  const fussnote = zeilen.length ? `<p class="fussnote">${alle} ${sag("wurden vor dem Anpfiff", "were")} <a href="${sicher(bilanz.tipps[0].adresse.replace(/\/tag\/.*/, ""))}">${sag("öffentlich gespeichert", "saved publicly")}</a>${sag(".", " before kick-off.")}</p>` : "";
  const kal = g && g.spiele >= 50 ? `<h3>${sag("Kalibrierung", "Calibration")}</h3><p>${sag("Von allen Prognosen in einer Gruppe sollte etwa der prognostizierte Anteil eintreten.", "In each group, about as many predictions should come true as the average prediction says.")}</p>
    <div class="breit"><table><thead><tr>${sag(["Ausgang", "Prognose", "Spiele", "Mittlere Prognose", "Eingetreten"], ["Outcome", "Prediction", "Matches", "Average prediction", "Came true"]).map((t, i) => `<th scope="col"${i > 1 ? ` class="z"` : ""}>${t}</th>`).join("")}</tr></thead><tbody>
    ${bilanz.kalibrierung.map((k) => `<tr><th scope="row">${begriff(k.ausgang)}</th><td>${begriff(k.gruppe)}</td><td class="z">${k.spiele}</td><td class="z">${prozent(k.prognose, 1)}</td><td class="z">${prozent(k.beobachtet, 1)}</td></tr>`).join("")}</tbody></table></div>` : "";
  ziel.innerHTML = abschnitt("live", g ? `${sag("Live-Bilanz nach", "Live record after")} ${anzahlSpiele(g.spiele, "Spielen")}` : sag("Live-Bilanz", "Live record"),
    urteil + (bilanz.vorlaeufig ? sag(" Der Stand ist vorläufig, das Gesamturteil folgt nach Saisonende.", " These figures are provisional until the season ends.") : ""), `${duell(g)}${VORSICHT}${g ? kennzahlen(g) : ""}${bilanz.ohne_unvollstaendige ? `<h3>${sag("Ohne unvollständige Tipps", "Without incomplete predictions")}</h3>${kennzahlen(bilanz.ohne_unvollstaendige)}` : ""}${kal}
    <details${zeilen.length > 20 ? "" : " open"}><summary><h3>${sag("Alle Live-Tipps", "All live predictions")}</h3></summary><p>${sag("Fett ist der Tipp, also der Ausgang mit der höchsten Wahrscheinlichkeit.", "The number in bold is the prediction, the outcome with the highest probability.")}</p>
    <div class="breit"><table class="tipps"><thead><tr><th scope="col">${sag("Datum", "Date")}</th><th scope="col">${sag("Spiel", "Match")}</th><th scope="col" class="z">${sag("Ergebnis", "Result")}</th>${AUSGAENGE.map((a) => `<th scope="col" class="z">${a}</th>`).join("")}</tr></thead><tbody>${zeilen.join("")}</tbody></table></div>${fussnote}</details>
    ${bilanz.ohne_tipp.length ? `<h3>${sag("Spiele ohne Tipp", "Matches without a prediction")}</h3><div class="breit"><table><thead><tr><th scope="col">${sag("Datum", "Date")}</th><th scope="col">${sag("Spiel", "Match")}</th><th scope="col">${sag("Grund", "Reason")}</th></tr></thead><tbody>
    ${bilanz.ohne_tipp.map((s) => `<tr><td>${kurz(s.anpfiff)}</td><th scope="row">${paarung(s)}</th><td>${sicher(begriff(s.grund))}</td></tr>`).join("")}</tbody></table></div>` : ""}`);
}

// --- Daten --------------------------------------------------------------------------------

// Das GitHub-Projekt rechnet die Werte mehrmals am Tag neu und lädt sie mit der Website hoch
async function ladeJson(adresse, wartezeit = 6000) {
  const antwort = await fetch(adresse, { cache: "no-cache", signal: AbortSignal.timeout(wartezeit) });
  if (!antwort.ok) throw new Error(antwort.status);
  return antwort.json();
}
async function holeDaten() {
  const spielplan = ladeJson("spieltage.json").catch(() => null), daten = await ladeJson("daten.json", 30000);
  // Nummer des Spieltags nach dem offiziellen Spielplan der Saison
  if (daten.runde) {
    const plan = await spielplan;
    if (plan?.saison === daten.saison) daten.runde.spiele.forEach((s) => { s.spieltag ??= plan.spiele[`${s.heim}|${s.gast}`]; });
  }
  return daten;
}
const enthuelle = () => document.documentElement.classList.remove("springt");
$("jahr").textContent = new Date().getFullYear();

// Auf schmalen Bildschirmen lässt sich die Leiste schieben, der aktuelle Eintrag steht zu Beginn in der Mitte
const leiste = $("tabs"), hierBin = leiste.querySelector("[aria-current]"), randDerLeiste = () => leiste.classList.toggle("end", leiste.scrollLeft + leiste.clientWidth >= leiste.scrollWidth - 4);
const mittig = () => { leiste.scrollTo({ left: hierBin.offsetLeft - (leiste.clientWidth - hierBin.offsetWidth) / 2, behavior: "instant" }); randDerLeiste(); }; mittig();
leiste.addEventListener("scroll", randDerLeiste, { passive: true }); addEventListener("resize", randDerLeiste);

// Die anderen Einträge führen auf die Hauptseite: Das Beige gleitet hinüber, der Inhalt blendet aus, dann wechselt die Seite.
// Ein Klick auf den aktuellen Eintrag führt nach oben, ohne neu zu laden.
document.querySelector("header").addEventListener("click", (e) => {
  const a = e.target.closest("#tabs a, .mono"); if (!a || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  if (a === hierBin) { e.preventDefault(); history.replaceState(null, "", location.pathname); scrollTo({ top: 0, behavior: "instant" }); return; }
  if (RUHIG.matches) return;
  e.preventDefault(); if (wurzel.classList.contains("geht")) return;
  const ziel = a.matches(".mono") ? leiste.querySelector("a") : a, pille = document.createElement("span"), innen = document.createElement("span"), lege = (b) => { pille.style.width = `${b.offsetWidth}px`; pille.style.transform = `translateX(${b.offsetLeft}px)`; innen.style.transform = `translateX(${-b.offsetLeft}px)`; };
  // Im Beige liegt die Leiste nochmals in dunkler Schrift und bleibt stehen, so ist jedes Wort immer lesbar
  for (const b of leiste.querySelectorAll("a")) innen.append(Object.assign(document.createElement("span"), { textContent: b.textContent })); innen.className = "innen"; pille.append(innen); pille.ariaHidden = "true";
  pille.className = "pille"; lege(hierBin); leiste.prepend(pille); pille.getBoundingClientRect();
  hierBin.removeAttribute("aria-current"); ziel.setAttribute("aria-current", "page"); wurzel.classList.add("geht"); dispatchEvent(new Event("verlassen")); lege(ziel);
  leiste.scrollTo({ left: ziel.offsetLeft - (leiste.clientWidth - ziel.offsetWidth) / 2, behavior: "smooth" });
  setTimeout(() => { location.href = a.href; }, 490);
});
// Zurück im Browser zeigt die Seite so, wie sie verlassen wurde
addEventListener("pageshow", (e) => { if (!e.persisted) return; wurzel.classList.remove("geht"); leiste.querySelector(".pille")?.remove(); leiste.querySelector("[aria-current]")?.removeAttribute("aria-current"); hierBin.setAttribute("aria-current", "page"); mittig(); });

// --- Start -------------------------------------------------------------------------------

// Alles steht auf einer Seite: Spiele, Elo-Rangliste, Live-Bilanz. Die Adressen #rangliste und #bilanz springen zu ihrem Abschnitt.
const ABSCHNITTE = { rangliste: "elo", bilanz: "live" };
const bereich = () => ABSCHNITTE[location.hash.slice(1)];
// Nach einem Wechsel der Sprache geht es an derselben Stelle der Seite weiter
let hoehe = null; try { hoehe = sessionStorage.getItem("hoehe"); sessionStorage.removeItem("hoehe"); } catch { /* ohne Speicher von oben */ }
const springe = () => { if (hoehe !== null) scrollTo({ top: Number(hoehe), behavior: "instant" }); else $(bereich())?.scrollIntoView({ behavior: "instant" }); };
function gehe(fokus) {
  if (fokus) $("inhalt").focus({ preventScroll: true });
  if (bereich() || hoehe !== null) springe(); else if (fokus) scrollTo({ top: 0, behavior: "instant" });
}

// Der Löwe lädt neben den Daten her
const szeneDa = import("./szene.js").then(({ szene }) => szene($("raum"), $("loewe"))); szeneDa.catch(() => {});
try {
  const daten = await holeDaten();
  [zeigeSpiele, zeigeRangliste, zeigeBilanz].forEach((f) => f(daten));
  // daten.warnung ist für den Betrieb gedacht (Protokoll auf GitHub) und erscheint nicht auf der Seite.
} catch (fehler) {
  console.error(fehler);
  $("warnung").textContent = sag("Die Daten konnten nicht geladen werden. Bitte die Seite neu laden.", "The data couldn’t be loaded. Please reload the page.");
  $("warnung").hidden = false;
  document.body.classList.add("ohne-daten"); document.querySelector("[data-hinab]")?.remove(); // ohne Daten gibt es keine Tipps, Paper und GitHub bleiben
}
document.body.classList.toggle("mit-held", Boolean(document.querySelector(".held, .flug, .s-start")));
document.body.classList.remove("laedt");
if (!document.querySelector(".flug")) { document.body.classList.remove("mit-flug"); enthuelle(); } else setTimeout(enthuelle, 3000);
gehe(false);
addEventListener("hashchange", () => { hoehe = null; gehe(true); });
for (const art of ["wheel", "touchstart", "keydown", "pointerdown"]) addEventListener(art, () => { hoehe = null; }, { passive: true });

// Der Film läuft nur, solange er zu sehen ist, und steht still, wenn das Gerät weniger Bewegung wünscht.
let imBild = true;
function spieleFilm() { const film = $("film"); if (imBild && !verdeckt && !RUHIG.matches) film.play().catch(() => {}); else film.pause(); }
new IntersectionObserver(([e]) => { imBild = e.isIntersecting; spieleFilm(); }).observe($("film"));
RUHIG.addEventListener("change", spieleFilm); zuSehen.then(spieleFilm);

// Die 3D-Szene kommt zuletzt. Ohne WebGL bleibt die Seite vollständig nutzbar.
try {
  raum = await szeneDa;
  raum.modus(document.body.classList.contains("mit-held") ? "buehne" : "rand");
  raum.flieg(vorbei); // Beginnt die Seite weiter unten, ist der Löwe schon vorbei und wird nicht gezeichnet
  document.body.classList.add("bereit");
  // Zuerst das Stadion, dann die Knöpfe, dann der Löwe. Vom Portfolio her steht das Stadion schon da, dann geht es gleich los.
  await zuSehen; const nach = wurzel.classList.contains("steht") ? 250 : 450, offen = performance.now() - (performance.getEntriesByType("navigation")[0]?.activationStart ?? 0);
  setTimeout(() => { raum.auftritt(); setTimeout(loeweSteht, RUHIG.matches ? 0 : 1350); }, Math.max(0, nach - offen, nach - knopfZeit()));
  addEventListener("pageshow", (e) => { if (e.persisted) raum.auftritt(); });
} catch (fehler) {
  loeweSteht();
  console.warn("Die 3D-Ansicht ist auf diesem Gerät nicht verfügbar.", fehler);
}
