// Degree overlay: the same rules as the exported video.
import type { Chord, Progression } from "../types/analysis";

export const CHAIN_LENGTH = 4;
const NUMERAL = /^([♭♯]?[IViv]+)(.*)$/;

/** "♭VIImaj7" -> ["♭VII", "maj7"]: the degree and the chord suffix. */
export function splitNumeral(numeral: string): [string, string] {
  const match = NUMERAL.exec(numeral);
  return match ? [match[1], match[2]] : [numeral, ""];
}

/** The last degrees (without suffix) up to and including chord `index`, repeats collapsed. */
export function chainBefore(chords: Chord[], index: number, length = CHAIN_LENGTH): string[] {
  const chain: string[] = [];
  for (let i = index; i >= 0 && chain.length < length; i--) {
    const degree = chords[i].numeral ? splitNumeral(chords[i].numeral!)[0] : "";
    if (degree && chain[0] !== degree) chain.unshift(degree);
  }
  return chain;
}

export function progressionAt(progressions: Progression[], time: number): Progression | null {
  return progressions.find((p) => p.time <= time && time < p.end) ?? null;
}
