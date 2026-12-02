import type { CSSProperties } from "react";
import type { MusicalKey, Notes } from "../../types/analysis";
import { countUpTo } from "../../utils/stats";
import { pitchClassName, prefersFlats } from "../../utils/labels";

interface Props {
  notes: Notes;
  time: number;
  musicalKey: MusicalKey | null;
  color: string;
}

const PITCH_CLASS_COUNT = 12;
const ACCIDENTAL_PITCH_CLASSES = new Set([1, 3, 6, 8, 10]);

export default function CurrentNotes({ notes, time, musicalKey, color }: Props) {
  const active = new Set<number>();
  const started = countUpTo(notes.start, time);
  for (let index = 0; index < started; index++) {
    if (notes.end[index] > time) active.add(notes.pitch[index] % PITCH_CLASS_COUNT);
  }

  const flatSpelling = prefersFlats(musicalKey);
  const labels = [...active].sort((a, b) => a - b).map((pitchClass) => pitchClassName(pitchClass, flatSpelling));

  return (
    <div
      className="neon-panel current-notes"
      style={{ "--neon": color } as CSSProperties}
      role="img"
      aria-label={`Current notes: [${labels.join(" ")}]`}
    >
      <span className="neon-label">Current notes</span>
      <div className="current-notes__row" aria-hidden="true">
        <span className="current-notes__bracket">[</span>
        {Array.from({ length: PITCH_CLASS_COUNT }, (_, pitchClass) => {
          const label = active.has(pitchClass) ? pitchClassName(pitchClass, flatSpelling) : "";
          const accidental = ACCIDENTAL_PITCH_CLASSES.has(pitchClass);
          return (
            <span
              key={pitchClass}
              className={`current-notes__slot${accidental ? " current-notes__slot--accidental" : ""}`}
            >
              {label}
            </span>
          );
        })}
        <span className="current-notes__bracket">]</span>
      </div>
    </div>
  );
}
