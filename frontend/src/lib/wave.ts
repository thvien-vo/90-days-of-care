/** Chiều cao thanh sóng, từ 0 đến 1, tính từ âm thanh thật trong đoạn cần nghe. */
export function wavePeaks(samples: Float32Array, rate: number, fromMs: number, toMs: number, bars: number): number[] {
  const start = Math.floor((fromMs / 1000) * rate);
  const size = (Math.min(samples.length, Math.ceil((toMs / 1000) * rate)) - start) / bars;
  const levels = Array.from({ length: bars }, (_, i) => {
    let sum = 0;
    const a = Math.floor(start + i * size);
    const b = Math.max(a + 1, Math.floor(start + (i + 1) * size));
    for (let k = a; k < b; k++) sum += (samples[k] ?? 0) ** 2;
    return Math.sqrt(sum / (b - a));
  });
  const top = Math.max(...levels);
  return levels.map((v) => (top > 0 ? v / top : 0));
}
