import { useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { useElementWidth } from "../../hooks/useElementWidth";
import { usePlayback } from "../../hooks/usePlayback";
import type { AnalysisResult, VideoKind, VideoSettings } from "../../types/analysis";
import { chordAt } from "../../utils/chords";
import { fontFamily, glowFactor, overlayDesign, overlayStyle } from "../../utils/style";
import { displayAccidentals } from "../../utils/labels";
import { circleAt } from "../../utils/games";
import { chainBefore, progressionAt } from "../../utils/harmony";
import { formatTime } from "../../utils/format";
import { keySegmentAt, noteRateAt, runningMax } from "../../utils/stats";
import { CircleOfFifths } from "./GameFields";
import CurrentNotes from "./CurrentNotes";
import HeatBar from "./HeatBar";
import {
  ChordField,
  HarmonyField,
  KeyField,
  NoteRateField,
} from "./OverlayFields";
import SpectrumCanvas from "./SpectrumCanvas";

interface Props {
  result: AnalysisResult;
  settings: VideoSettings;
  wrappedVisible: boolean;
  onWrappedVisibilityChange: (visible: boolean) => void;
}

type OverlayFeature = Exclude<VideoKind, "wrapped">;

const PREVIEW_FEATURES: { kind: VideoKind; label: string }[] = [
  { kind: "spectrum", label: "Frequency spectrum" },
  { kind: "note_rate", label: "Notes/s" },
  { kind: "key", label: "Key" },
  { kind: "chords", label: "Chord" },
  { kind: "harmony", label: "Degrees" },
  { kind: "circle", label: "Circle of fifths" },
  { kind: "current_notes", label: "Current notes" },
  { kind: "heatmap", label: "Key heatmap" },
  { kind: "wrapped", label: "Song Wrapped" },
];

function ScaledOverlay({ kind, settings, children }: { kind: VideoKind; settings: VideoSettings; children: ReactNode }) {
  const design = overlayDesign(settings, kind);
  return (
    <div
      className={`preview-overlay${design.showFrame ? "" : " preview-overlay--frameless"}${design.showTitle ? "" : " preview-overlay--hide-title"}${kind === "current_notes" ? " preview-overlay--current-notes" : ""}`}
      style={{ "--overlay-scale": design.scale, ...overlayStyle(design) } as CSSProperties}
    >
      {children}
    </div>
  );
}

/**
 * Live preview of selected exportable overlays on a dark "editor" background,
 * driven by one playback clock. The exported videos are transparent.
 */
export default function OverlayPreview({ result, settings, wrappedVisible, onWrappedVisibilityChange }: Props) {
  const screenRef = useRef<HTMLDivElement>(null);
  const width = useElementWidth(screenRef);
  const { time, playing, toggle, seek } = usePlayback(result.duration_seconds);
  const bestSoFar = useMemo(() => runningMax(result.note_rate.values), [result.note_rate.values]);
  const [visibleFeatures, setVisibleFeatures] = useState<Set<OverlayFeature>>(() => new Set(["spectrum"]));

  const { language } = settings;
  const chord = chordAt(result.chords, time);
  const chordIndex = chord ? result.chords.indexOf(chord) : -1;
  const chordKey = chord ? (keySegmentAt(result.keys.segments, chord.start)?.segment.key ?? result.keys.overall) : null;
  const showFeature = (feature: OverlayFeature) => visibleFeatures.has(feature);
  const showTopFields =
    showFeature("note_rate") ||
    showFeature("key") ||
    showFeature("chords") ||
    showFeature("harmony") ||
    showFeature("current_notes");
  const showCircle = showFeature("circle");
  const noteRateDesign = overlayDesign(settings, "note_rate");
  const keyDesign = overlayDesign(settings, "key");
  const chordDesign = overlayDesign(settings, "chords");
  const harmonyDesign = overlayDesign(settings, "harmony");
  const circleDesign = overlayDesign(settings, "circle");
  const currentNotesDesign = overlayDesign(settings, "current_notes");
  const spectrumDesign = overlayDesign(settings, "spectrum");
  const heatmapDesign = overlayDesign(settings, "heatmap");

  function onKeyDown(event: KeyboardEvent) {
    if (event.key === " " && event.target === event.currentTarget) {
      event.preventDefault();
      toggle();
    }
  }

  return (
    <div className="player" tabIndex={0} onKeyDown={onKeyDown} aria-label="Preview; press Space to play or pause">
      <div className="preview__feature-toggles" role="group" aria-label="Toggle preview features">
        {PREVIEW_FEATURES.map(({ kind, label }) => (
          <button
            key={kind}
            type="button"
            className="preview__feature-toggle"
            aria-pressed={kind === "wrapped" ? wrappedVisible : visibleFeatures.has(kind)}
            onClick={() => {
              if (kind === "wrapped") {
                onWrappedVisibilityChange(!wrappedVisible);
                return;
              }
              setVisibleFeatures((current) => {
                const next = new Set(current);
                if (next.has(kind)) next.delete(kind);
                else next.add(kind);
                return next;
              });
            }}
          >
            {label}
          </button>
        ))}
      </div>
      <div
        ref={screenRef}
        className="player__screen"
      >
        {showTopFields && (
          <div className="player__fields">
            {showFeature("note_rate") && (
              <ScaledOverlay kind="note_rate" settings={settings}>
                <NoteRateField
                  state={noteRateAt(result.note_rate, bestSoFar, result.notes, time)}
                  peak={result.note_rate.peak_value}
                  color={noteRateDesign.color}
                  language={language}
                />
              </ScaledOverlay>
            )}
            {showFeature("key") && (
              <ScaledOverlay kind="key" settings={settings}>
                <KeyField current={keySegmentAt(result.keys.segments, time)} color={keyDesign.color} language={language} />
              </ScaledOverlay>
            )}
            {showFeature("chords") && (
              <ScaledOverlay kind="chords" settings={settings}>
                <ChordField name={chord?.name ?? null} start={chord?.start ?? null} color={chordDesign.color} language={language} />
              </ScaledOverlay>
            )}
            {showFeature("harmony") && (
              <ScaledOverlay kind="harmony" settings={settings}>
                <HarmonyField
                  numeral={chord?.numeral ?? null}
                  start={chord?.start ?? null}
                  chain={chord ? chainBefore(result.chords, chordIndex) : []}
                  musicalKey={chordKey}
                  progression={chord ? progressionAt(result.progressions, time) : null}
                  color={harmonyDesign.color}
                  language={language}
                />
              </ScaledOverlay>
            )}
            {showFeature("current_notes") && (
              <ScaledOverlay kind="current_notes" settings={settings}>
                <CurrentNotes
                  notes={result.notes}
                  time={time}
                  musicalKey={keySegmentAt(result.keys.segments, time)?.segment.key ?? result.keys.overall}
                  color={currentNotesDesign.color}
                />
              </ScaledOverlay>
            )}
          </div>
        )}
        {showCircle && (
          <div className="player__fields">
            {showFeature("circle") && (
              <ScaledOverlay kind="circle" settings={settings}>
                <CircleOfFifths
                  state={circleAt(result.chords, chord, time)}
                  chordName={chord ? displayAccidentals(chord.name) : null}
                  color={circleDesign.color}
                  language={language}
                />
              </ScaledOverlay>
            )}
          </div>
        )}
        {showFeature("spectrum") && (
          <div className="player__stage">
            <ScaledOverlay kind="spectrum" settings={settings}>
              <SpectrumCanvas
                spectrum={result.spectrum}
                time={time}
                width={width}
                height={Math.round(Math.min(Math.max(width * 0.36, 200), 360))}
                color={spectrumDesign.color}
                showGrid={spectrumDesign.showGrid}
                displayStyle={spectrumDesign.spectrumStyle}
              />
            </ScaledOverlay>
          </div>
        )}
        {showFeature("heatmap") && (
          <ScaledOverlay kind="heatmap" settings={settings}>
            <HeatBar
              notes={result.notes}
              time={time}
              width={width}
              color={heatmapDesign.color}
              font={fontFamily(heatmapDesign.font)}
              glow={glowFactor(heatmapDesign.glow)}
            />
          </ScaledOverlay>
        )}
      </div>
      <div className="player__controls">
        <button type="button" className="button" onClick={toggle}>
          {playing ? "Pause" : "Play"}
        </button>
        <input
          type="range"
          className="player__seek"
          min={0}
          max={result.duration_seconds}
          step={0.01}
          value={time}
          aria-label="Position"
          onChange={(e) => seek(Number(e.target.value))}
        />
        <span className="player__time">
          {formatTime(time)} / {formatTime(result.duration_seconds)}
        </span>
      </div>
    </div>
  );
}
