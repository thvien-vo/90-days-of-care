import type { Row } from "../pages/Radar";

const SIZE = 640;
const R = 290;
const MAX_PRR = 12;

/** Màn hình radar: mỗi chấm là một người có triệu chứng, càng gần tâm thì PRR càng cao. */
export function RadarScope({ rows, chosen, threshold, onChoose }: { rows: Row[]; chosen: Row; threshold: number; onChoose: (r: Row) => void }) {
  const spots = [...rows].sort((a, b) => a.symptom.localeCompare(b.symptom, "vi") || a.drug.localeCompare(b.drug));
  return (
    <figure className="scope">
      <svg viewBox={`${-SIZE / 2} ${-SIZE / 2} ${SIZE} ${SIZE}`} role="group" aria-label="Màn hình radar">
        <circle r={R + 12} cx="9" cy="9" className="scope-shadow" />
        <circle r={R + 12} className="scope-face" />
        <circle r={radius(threshold)} className="scope-ring scope-limit" />
        <circle r={radius(6)} className="scope-ring" />
        <path d={`M${-R} 0H${R}M0 ${-R}V${R}`} className="scope-ring" />
        <path d={`M0 0L${R + 10} 0A${R + 10} ${R + 10} 0 0 0 ${(R + 10) * 0.82} ${-(R + 10) * 0.57}Z`} className="scope-sweep" />
        {spots.map((r, i) => {
          const angle = (i / spots.length) * Math.PI * 2 - 0.9;
          const far = radius(r.prr ?? 0);
          const x = Math.cos(angle) * far;
          const y = Math.sin(angle) * far;
          return (
            <g
              key={`${r.drug}|${r.symptom}`}
              className={r.signal ? "blip blip-signal" : "blip"}
              data-chosen={r === chosen || undefined}
              transform={`translate(${x} ${y})`}
              role="button"
              tabIndex={0}
              aria-label={`${r.drug}, ${r.symptom}: ${r.a} ca${r.signal ? ", có tín hiệu" : ""}`}
              onClick={() => onChoose(r)}
              onKeyDown={(e) => {
                if (e.key !== "Enter" && e.key !== " ") return;
                e.preventDefault();
                onChoose(r);
              }}
            >
              <title>{`${r.drug}, ${r.symptom}: ${r.a} ca`}</title>
              <circle r={clusterSize(r.a, r.signal)} className="blip-area" />
              {Array.from({ length: r.a }, (_, n) => (
                <circle key={n} {...dot(n, r.signal)} className="blip-dot" />
              ))}
            </g>
          );
        })}
      </svg>
      <figcaption>Mỗi chấm là một người có triệu chứng. Càng gần tâm, triệu chứng càng gặp nhiều hơn ở thuốc đó. Vòng nét đứt là mức PRR bằng {threshold}.</figcaption>
    </figure>
  );
}

const radius = (prr: number) => R * (1 - Math.min(prr, MAX_PRR) / (MAX_PRR + 2.6)) - 6;
const spacing = (signal: boolean) => (signal ? 15 : 7);

/** Xếp chấm theo vòng xoắn hoa hướng dương để không đè lên nhau. */
function dot(n: number, signal: boolean) {
  const angle = n * 2.39996;
  const r = spacing(signal) * Math.sqrt(n);
  return { cx: r * Math.cos(angle), cy: r * Math.sin(angle), r: signal ? 11 : 5 };
}
const clusterSize = (n: number, signal: boolean) => spacing(signal) * Math.sqrt(n) + (signal ? 16 : 12);
