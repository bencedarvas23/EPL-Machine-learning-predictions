// Dieselbe Rechnung wie live/modell.py und live/rating.py. tests/test_website.py vergleicht beide.

export function wahrscheinlichkeiten(modell, differenz) {
  const x = (differenz - modell.mittelwert) / modell.streuung;
  const z = modell.grundwerte.map((b, k) => b + modell.gewichte[k] * x);
  const e = z.map((v) => Math.exp(v));
  const summe = e.reduce((a, b) => a + b, 0);
  // Für die Anzeige: Unentschieden als Bezugspunkt mit dem Wert null
  return { p: e.map((v) => v / summe), z: z.map((v) => v - z[1]) };
}

export function erwartung(modell, differenz) {
  return 1 / (1 + 10 ** (-(differenz + modell.H) / 400));
}

export function aenderungen(modell, differenz) {
  const E = erwartung(modell, differenz);
  return [1, 0.5, 0].map((S) => modell.K * (S - E));
}
