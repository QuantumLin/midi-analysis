"""Shows the currently held pitch classes in fixed chromatic positions."""

from bisect import bisect_right

from PIL import Image

from app.analysis.key import KeyAnalysis
from app.midi.models import MidiData
from app.midi.pitch import pitch_class_name
from app.video.labels import Language, display_accidentals, text
from app.video.neon import add_neon, draw_text
from app.video.neon_overlay import LABEL_TRACKING, LABEL_WEIGHT, VALUE_WEIGHT, NeonOverlay

PITCH_CLASS_COUNT = 12
FADE_SECONDS = 0.04


class CurrentNotesRenderer(NeonOverlay):
    def __init__(self, width: int, height: int, color: tuple[int, int, int], language: Language):
        probe = NeonOverlay(width, height, color, 0, 0)
        self.content_width = width * 0.82
        self.bracket_width = self.content_width * 0.045
        self.slot_width = (self.content_width - 2 * self.bracket_width) / PITCH_CLASS_COUNT
        self.note_size = max(14, round(min(72 * probe.u, self.slot_width * 0.7)))
        content_height = probe.header_height + 22 * probe.u + self.note_size
        super().__init__(width, height, color, self.content_width, content_height)
        self.language = language

    def draw(self, state: tuple[tuple[tuple[int, float], ...], bool]) -> Image.Image:
        pitch_classes, prefer_flats = state
        canvas = self.new_canvas()
        header_baseline = self.draw_header(canvas, text("current_notes", self.language), None)
        note_baseline = header_baseline + 22 * self.u + self.note_size * 0.78
        brackets = self.new_mask()
        draw_text(brackets, self.left + self.bracket_width / 2, note_baseline, "[", self.note_size, VALUE_WEIGHT)
        draw_text(
            brackets,
            self.left + self.content_width - self.bracket_width / 2,
            note_baseline,
            "]",
            self.note_size,
            VALUE_WEIGHT,
        )
        add_neon(canvas, brackets, self.color, radius=self.note_size * 0.35, strength=1.0)
        for pitch_class, opacity in pitch_classes:
            label = display_accidentals(pitch_class_name(pitch_class, prefer_flats))
            center_x = self.left + self.bracket_width + (pitch_class + 0.5) * self.slot_width
            mask = self.new_mask()
            draw_text(mask, center_x, note_baseline, label, self.note_size, VALUE_WEIGHT)
            add_neon(canvas, mask, self.color, radius=self.note_size * 0.35, strength=opacity, core_alpha=opacity)
        return canvas


def current_note_states(midi: MidiData, keys: KeyAnalysis, fps: int) -> list[tuple[tuple[tuple[int, float], ...], bool]]:
    intervals: list[list[tuple[float, float]]] = [[] for _ in range(PITCH_CLASS_COUNT)]
    for note in midi.notes:
        if note.key_end > note.start:
            intervals[note.pitch % PITCH_CLASS_COUNT].append((note.start, note.key_end))
    for pitch_intervals in intervals:
        pitch_intervals.sort()
        merged: list[tuple[float, float]] = []
        for start, end in pitch_intervals:
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        pitch_intervals[:] = merged
    starts = [[start for start, _ in pitch_intervals] for pitch_intervals in intervals]

    states = []
    for frame in range(max(1, int(midi.duration * fps) + 1)):
        time = frame / fps
        visible = []
        for pitch_class, pitch_intervals in enumerate(intervals):
            index = bisect_right(starts[pitch_class], time) - 1
            if index < 0:
                continue
            start, end = pitch_intervals[index]
            if time < start or time >= end:
                continue
            opacity = min(1.0, (time - start) / FADE_SECONDS, (end - time) / FADE_SECONDS)
            if opacity > 0:
                visible.append((pitch_class, opacity))
        states.append((tuple(visible), keys.prefer_flats_at(time)))
    return states
