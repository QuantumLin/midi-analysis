"""Shows the currently held pitch classes in fixed chromatic positions."""

from PIL import Image

from app.analysis.key import KeyAnalysis
from app.midi.models import MidiData
from app.midi.pitch import pitch_class_name
from app.video.labels import Language, display_accidentals, text
from app.video.neon import add_neon, draw_text
from app.video.neon_overlay import LABEL_TRACKING, LABEL_WEIGHT, VALUE_WEIGHT, NeonOverlay

PITCH_CLASS_COUNT = 12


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

    def draw(self, state: tuple[tuple[int, ...], bool]) -> Image.Image:
        pitch_classes, prefer_flats = state
        canvas = self.new_canvas()
        header_baseline = self.draw_header(canvas, text("current_notes", self.language), None)
        note_baseline = header_baseline + 22 * self.u + self.note_size * 0.78
        mask = self.new_mask()
        draw_text(mask, self.left + self.bracket_width / 2, note_baseline, "[", self.note_size, VALUE_WEIGHT)
        for pitch_class in pitch_classes:
            label = display_accidentals(pitch_class_name(pitch_class, prefer_flats))
            center_x = self.left + self.bracket_width + (pitch_class + 0.5) * self.slot_width
            draw_text(mask, center_x, note_baseline, label, self.note_size, VALUE_WEIGHT)
        draw_text(
            mask,
            self.left + self.content_width - self.bracket_width / 2,
            note_baseline,
            "]",
            self.note_size,
            VALUE_WEIGHT,
        )
        add_neon(canvas, mask, self.color, radius=self.note_size * 0.35, strength=1.0)
        return canvas


def current_note_states(midi: MidiData, keys: KeyAnalysis, fps: int) -> list[tuple[tuple[int, ...], bool]]:
    events = sorted(
        event
        for note in midi.notes
        for event in ((note.start, note.pitch % PITCH_CLASS_COUNT, 1), (note.key_end, note.pitch % PITCH_CLASS_COUNT, -1))
    )
    active_counts = [0] * PITCH_CLASS_COUNT
    states = []
    event_index = 0
    for frame in range(max(1, int(midi.duration * fps) + 1)):
        time = frame / fps
        while event_index < len(events) and events[event_index][0] <= time:
            _, pitch_class, change = events[event_index]
            active_counts[pitch_class] += change
            event_index += 1
        states.append((tuple(pc for pc, count in enumerate(active_counts) if count), keys.prefer_flats_at(time)))
    return states
