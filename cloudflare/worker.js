// Liefert die fertige Website aus dist/. Cloudflare gibt vorhandene Dateien direkt aus und
// startet dieses Programm nur für Ordner-Adressen (/, /epl/), unbekannte Adressen, die Filme und nach Zeitplan.
import GROESSEN from "./filme.json"; // schreibt website_bauen.py: Grösse jedes Films in Bytes

export default {
  async fetch(anfrage, env) {
    const adresse = new URL(anfrage.url);
    if (anfrage.method !== "GET" && anfrage.method !== "HEAD") return new Response("Nicht erlaubt", { status: 405, headers: { Allow: "GET, HEAD" } });
    if (adresse.pathname === "/epl") { adresse.pathname = "/epl/"; return Response.redirect(adresse, 301); }

    if (adresse.pathname.endsWith("/")) adresse.pathname += "index.html";
    const bereich = anfrage.headers.get("Range");
    const antwort = await env.ASSETS.fetch(new Request(adresse, anfrage));
    if (antwort.status === 404) return nichtGefunden(anfrage, env, adresse);
    return bereich && antwort.status === 200 ? ausschnitt(antwort, bereich, anfrage, GROESSEN[adresse.pathname]) : antwort;
  },

  // Nach Zeitplan (wrangler.jsonc): startet die Live-Prognosen auf GitHub. GitHub lässt eigene geplante
  // Starte manchmal aus. Ob etwas zu tun ist, entscheidet automatik.py, mehrfaches Starten schadet nicht.
  async scheduled(ereignis, env) {
    if (!env.GITHUB_TOKEN) return console.warn("GITHUB_TOKEN fehlt, kein Start auf GitHub");
    const antwort = await fetch(env.GITHUB_LAUF, {
      method: "POST",
      headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "bence-website" },
      body: JSON.stringify({ ref: "main" }),
      signal: AbortSignal.timeout(20000),
    });
    if (!antwort.ok) throw new Error(`GitHub hat den Start abgelehnt: ${antwort.status} ${(await antwort.text()).slice(0, 300)}`);
    console.log("Live-Prognosen auf GitHub gestartet");
  },
};

async function nichtGefunden(anfrage, env, adresse) {
  const seite = await env.ASSETS.fetch(new URL("/404.html", adresse));
  return new Response(anfrage.method === "HEAD" ? null : seite.body, { status: 404, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}

// Safari spielt Filme nur ab, wenn der Server einzelne Ausschnitte liefert (Status 206).
// Cloudflare schickt für Dateien immer das Ganze, deshalb schneidet dieses Programm zu.
async function ausschnitt(antwort, bereich, anfrage, laenge) {
  const treffer = /^bytes=(\d*)-(\d*)$/.exec(bereich.trim());
  if (!laenge || !treffer || (!treffer[1] && !treffer[2])) return antwort;
  const von = treffer[1] ? Number(treffer[1]) : Math.max(0, laenge - Number(treffer[2]));
  const bis = treffer[1] && treffer[2] ? Math.min(Number(treffer[2]), laenge - 1) : laenge - 1;
  const kopf = new Headers(antwort.headers);
  kopf.set("Accept-Ranges", "bytes");
  if (von > bis) {
    await antwort.body?.cancel();
    kopf.set("Content-Range", `bytes */${laenge}`); kopf.delete("Content-Length");
    return new Response(null, { status: 416, headers: kopf });
  }
  kopf.set("Content-Range", `bytes ${von}-${bis}/${laenge}`);
  kopf.set("Content-Length", String(bis - von + 1));
  if (anfrage.method === "HEAD") return new Response(null, { status: 206, headers: kopf });
  if (von === 0 && bis === laenge - 1) return new Response(antwort.body, { status: 206, headers: kopf });

  const { readable, writable } = new FixedLengthStream(bis - von + 1);
  schneide(antwort.body.getReader(), writable.getWriter(), von, bis).catch(() => {}); // der Browser hat abgebrochen
  return new Response(readable, { status: 206, headers: kopf });
}

async function schneide(leser, ziel, von, bis) {
  try {
    for (let stelle = 0; stelle <= bis;) {
      const { done, value } = await leser.read();
      if (done) break;
      const teil = value.subarray(Math.max(0, von - stelle), Math.max(0, bis + 1 - stelle));
      stelle += value.length;
      if (teil.length) await ziel.write(teil);
    }
    await ziel.close();
  } finally { await leser.cancel(); }
}
