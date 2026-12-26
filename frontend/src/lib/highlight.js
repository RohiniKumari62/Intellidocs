const words = (text) => new Set((text.toLowerCase().match(/[\p{L}\p{N}]{2,}/gu) ?? []).filter((w) => w.length > 3 || /\d/.test(w)).map((w) => w.slice(0, 6)));

/** PDFs break lines at the page edge. Join those, but keep real breaks after headings and short lines. */
const reflow = (text) => text.replace(/([^\n]{45,}[^.!?:\n])\n(?=\S)/g, "$1 ").replace(/([^.!?:\n]{12,})\n(?=\p{Ll})/gu, "$1 ");

/** Split a passage into sentences and mark the ones that share the most words with the answer. */
export function markSupport(passage, answer = "") {
  const wanted = words(answer.replace(/\[\d+\]/g, ""));
  const parts = (reflow(passage).match(/[^.!?\n]+(?:[.!?](?!\s|$)[^.!?\n]*)*[.!?]*\s*|\s+/g) ?? [passage]).map((text) => {
    const mine = words(text);
    return { text, score: [...mine].filter((w) => wanted.has(w)).length / Math.sqrt(mine.size || 1) };
  });
  const best = Math.max(0, ...parts.map((p) => p.score));
  return parts.map((p) => ({ text: p.text, marked: best > 0 && p.score >= best * 0.6 }));
}
