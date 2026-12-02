// Circle of fifths and Song Wrapped in the preview, styled like the exported videos.
import type { CSSProperties } from "react";
import type { Language, WrappedCard } from "../../types/analysis";
import type { CircleState } from "../../utils/games";
import { positionKey, samePosition } from "../../utils/games";
import { text } from "../../utils/labels";

const MAJOR = ["C", "G", "D", "A", "E", "B", "F♯", "D♭", "A♭", "E♭", "B♭", "F"];
const MINOR = ["a", "e", "b", "f♯", "c♯", "g♯", "e♭", "b♭", "f", "c", "g", "d"];

const neonStyle = (color: string) => ({ "--neon": color }) as CSSProperties;

export function CircleOfFifths({
  state,
  chordName,
  color,
  language,
}: {
  state: CircleState;
  chordName: string | null;
  color: string;
  language: Language;
}) {
  const size = 280;
  const c = size / 2;
  const radius = { major: 118, minor: 78 };
  const dot = { major: 16, minor: 13 };
  const point = (ring: "major" | "minor", index: number) => {
    const angle = (2 * Math.PI * index) / 12 - Math.PI / 2;
    return [c + radius[ring] * Math.cos(angle), c + radius[ring] * Math.sin(angle)] as const;
  };
  const rings = (["major", "minor"] as const).flatMap((ring) =>
    Array.from({ length: 12 }, (_, index) => ({ ring, index, name: (ring === "major" ? MAJOR : MINOR)[index] })),
  );
  return (
    <div className="neon-panel" style={neonStyle(color)}>
      <span className="neon-label">{text("circleOfFifths", language)}</span>
      <svg className="circle" viewBox={`0 0 ${size} ${size}`} width={size} height={size} role="img">
        <circle cx={c} cy={c} r={radius.major} className="circle__guide" />
        <circle cx={c} cy={c} r={radius.minor} className="circle__guide" />
        <polyline
          className="circle__trail"
          points={state.trail.map((p) => point(p.ring, p.index).join(",")).join(" ")}
        />
        {rings.map((p) => {
          const [x, y] = point(p.ring, p.index);
          const visits = state.visits.get(positionKey(p)) ?? 0;
          const current = state.current !== null && samePosition(state.current, p);
          return (
            <g key={positionKey(p)} className={current ? "circle__dot circle__dot--current" : "circle__dot"}>
              <circle
                cx={x}
                cy={y}
                r={dot[p.ring]}
                style={{ fillOpacity: current ? 1 : (visits / state.maxVisits) * 0.55 }}
              />
              <text x={x} y={y} dy="0.36em" fontSize={p.ring === "major" ? 12 : 10}>
                {p.name}
              </text>
            </g>
          );
        })}
        {chordName && (
          <text x={c} y={c} dy="0.36em" className="circle__center">
            {chordName}
          </text>
        )}
      </svg>
    </div>
  );
}

export function WrappedPreview({
  cards,
  color,
  language,
  showTitle,
}: {
  cards: WrappedCard[];
  color: string;
  language: Language;
  showTitle: boolean;
}) {
  return (
    <div className="wrapped" style={neonStyle(color)}>
      <span className={`wrapped__title${showTitle ? "" : " wrapped__title--hidden"}`}>
        {text("songWrapped", language)}
      </span>
      <div className="wrapped__cards">
        {cards.map((card) => (
          <div key={card.id} className="neon-panel wrapped__card" style={neonStyle(color)}>
            <span className="neon-label">{card.title[language]}</span>
            <span className="wrapped__value">{card.value[language]}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
