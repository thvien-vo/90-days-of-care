const NEGATION = /(^|\s)(không|chẳng|chả|chưa|hết|đỡ)(\s+(còn|có|bị|thấy))*\s*$/i;

/** Tách câu để tô triệu chứng. Triệu chứng bị phủ định, như "không chóng mặt", thì không tô. Chỉ để nhìn, không dùng để xếp mức. */
export function highlight(text: string, words: string[]): { text: string; mark: boolean }[] {
  const clean = text.normalize("NFC");
  const found = words.filter(Boolean).map((w) => w.normalize("NFC").replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!found.length) return [{ text: clean, mark: false }];
  const parts: { text: string; mark: boolean }[] = [];
  let from = 0;
  for (const m of clean.matchAll(new RegExp(`(?<!\\p{L})(${found.join("|")})(?!\\p{L})`, "giu"))) {
    if (NEGATION.test(clean.slice(0, m.index))) continue;
    if (m.index > from) parts.push({ text: clean.slice(from, m.index), mark: false });
    parts.push({ text: m[0], mark: true });
    from = m.index + m[0].length;
  }
  if (from < clean.length) parts.push({ text: clean.slice(from), mark: false });
  return parts;
}
