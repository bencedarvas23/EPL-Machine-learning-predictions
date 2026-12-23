// Deutsch oder Englisch: Die Sprache der Seite steht im lang-Attribut (index.html deutsch, en.html englisch)
export const EN = document.documentElement.lang.startsWith("en");
/** Nimmt den deutschen oder den englischen Text */
export const sag = (de, en) => (EN ? en : de);
