// Texts of the overlays, matching backend/app/video/labels.py so preview and video agree.
import type { Language, MusicalKey } from "../types/analysis";

const TEXTS = {
  chord: { en: "Chord" },
  key: { en: "Key" },
  modulation: { en: "Key change" },
  notesPerSecond: { en: "Notes per second" },
  total: { en: "Total" },
  record: { en: "Record" },
  newRecord: { en: "New record" },
  degree: { en: "Degree" },
  inKey: { en: "in" },
  circleOfFifths: { en: "Circle of fifths" },
  songWrapped: { en: "Song Wrapped" },
} satisfies Record<string, Record<Language, string>>;

export function text(name: keyof typeof TEXTS, language: Language): string {
  return TEXTS[name][language];
}

/** "Bb" -> "B♭", "F#m7" -> "F♯m7"; only right after a note letter, so "m7b5" stays. */
export function displayAccidentals(name: string): string {
  return name.replace(/([A-G])([#b])/g, (_, letter: string, accidental: string) =>
    letter + (accidental === "#" ? "♯" : "♭"),
  );
}

/** Format a key name, such as "D minor" or "B♭ major". */
export function keyName(key: MusicalKey, language: Language): string {
  const tonic = displayAccidentals(key.tonic);
  return `${tonic} ${key.mode}`;
}

const SHARP_PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const FLAT_PITCH_CLASSES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"];

export function pitchClassName(pitchClass: number, preferFlats: boolean): string {
  const names = preferFlats ? FLAT_PITCH_CLASSES : SHARP_PITCH_CLASSES;
  return displayAccidentals(names[pitchClass % 12]);
}

export function prefersFlats(key: MusicalKey | null): boolean {
  if (!key) return false;
  return key.mode === "major"
    ? ["Db", "Eb", "F", "Ab", "Bb"].includes(key.tonic)
    : ["C", "D", "Eb", "F", "G", "Bb"].includes(key.tonic);
}

