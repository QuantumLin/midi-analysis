import { useMemo, type CSSProperties } from "react";
import type { MusicalKey, Notes } from "../../types/analysis";
import { pitchClassName, prefersFlats } from "../../utils/labels";

interface Props {
  notes: Notes;
  time: number;
  musicalKey: MusicalKey | null;
  color: string;
}

const PITCH_CLASS_COUNT = 12;
const ACCIDENTAL_PITCH_CLASSES = new Set([1, 3, 6, 8, 10]);
const FADE_SECONDS = 0.04;

type NoteInterval = { start: number; end: number };

function pitchClassIntervals(notes: Notes): NoteInterval[][] {
  const intervals = Array.from({ length: PITCH_CLASS_COUNT }, () => [] as NoteInterval[]);
  for (let index = 0; index < notes.start.length; index++) {
    const start = notes.start[index];
    const end = notes.end[index];
    if (end > start) intervals[notes.pitch[index] % PITCH_CLASS_COUNT].push({ start, end });
  }

  return intervals.map((pitchIntervals) => {
    const merged: NoteInterval[] = [];
    for (const interval of pitchIntervals) {
      const previous = merged[merged.length - 1];
      if (previous && interval.start <= previous.end) {
        previous.end = Math.max(previous.end, interval.end);
      } else {
        merged.push({ ...interval });
      }
    }
    return merged;
  });
}

function opacityAt(intervals: NoteInterval[], time: number): number {
  let low = 0;
  let high = intervals.length;
  while (low < high) {
    const middle = (low + high) >>> 1;
    if (intervals[middle].start <= time) low = middle + 1;
    else high = middle;
  }
  const interval = intervals[low - 1];
  if (!interval || time < interval.start || time >= interval.end) return 0;
  return Math.min(1, (time - interval.start) / FADE_SECONDS, (interval.end - time) / FADE_SECONDS);
}

export default function CurrentNotes({ notes, time, musicalKey, color }: Props) {
  const intervals = useMemo(() => pitchClassIntervals(notes), [notes]);
  const opacities = intervals.map((pitchIntervals) => opacityAt(pitchIntervals, time));
  const flatSpelling = prefersFlats(musicalKey);
  const labels = opacities.flatMap((opacity, pitchClass) =>
    opacity > 0 ? [pitchClassName(pitchClass, flatSpelling)] : [],
  );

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
          const opacity = opacities[pitchClass];
          const label = opacity > 0 ? pitchClassName(pitchClass, flatSpelling) : "";
          const accidental = ACCIDENTAL_PITCH_CLASSES.has(pitchClass);
          return (
            <span
              key={pitchClass}
              className={`current-notes__slot${accidental ? " current-notes__slot--accidental" : ""}`}
              style={{ opacity }}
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
