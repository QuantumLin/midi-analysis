// Circle of fifths at a moment, matching the exported video.
import type { Chord, CirclePosition } from "../types/analysis";

export const CIRCLE_TRAIL_LENGTH = 6;

export const samePosition = (a: CirclePosition, b: CirclePosition) => a.ring === b.ring && a.index === b.index;

export interface CircleState {
  current: CirclePosition | null; // the chord shown now
  trail: CirclePosition[]; // last positions, oldest first
  visits: Map<string, number>; // "major-0" -> visits so far
  maxVisits: number; // most visits of any position in the whole piece
}

export const positionKey = (p: { ring: string; index: number }) => `${p.ring}-${p.index}`;

export function circleAt(chords: Chord[], current: Chord | null, time: number): CircleState {
  const visits = new Map<string, number>();
  const all = new Map<string, number>();
  const trail: CirclePosition[] = [];
  for (const chord of chords) {
    const key = positionKey(chord.circle);
    all.set(key, (all.get(key) ?? 0) + 1);
    if (chord.start > time) continue;
    visits.set(key, (visits.get(key) ?? 0) + 1);
    if (!trail.length || !samePosition(trail[trail.length - 1], chord.circle)) trail.push(chord.circle);
  }
  return {
    current: current?.circle ?? null,
    trail: trail.slice(-CIRCLE_TRAIL_LENGTH),
    visits,
    maxVisits: Math.max(1, ...all.values()),
  };
}

