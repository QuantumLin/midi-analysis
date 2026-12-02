import json
import subprocess
import time
import zipfile

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.analysis.chords import ChordMatch, ChordSegment
from app.analysis.key import Key, KeyAnalysis, KeySegment
from app.analysis.spectrum import MIN_DB, log_frequencies
from app.main import app
from app.midi.models import MidiData, Note
from app.midi.parser import parse_midi
from app.midi.pitch import pitch_class_name
from app.video.chord_renderer import ChordRenderer
from app.video.current_notes_renderer import CurrentNotesRenderer, current_note_states
from app.video.options import VideoOptions
from app.video.render import _scale_frame, chord_at, render_video
from app.video.spectrum_renderer import BAR_COUNT, BAR_WIDTH_RATIO, SpectrumRenderer
from tests.midi_factory import build_midi, chord_events

WIDTH, HEIGHT = 320, 180
WHITE = (255, 255, 255)


def as_image(frame: bytes) -> np.ndarray:
    return np.frombuffer(frame, dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def segment(name_root: int, start: float, end: float) -> ChordSegment:
    return ChordSegment(start, end, ChordMatch(name_root, "", name_root), ())


# --- options -------------------------------------------------------------------------


def test_options_validation():
    defaults = VideoOptions.create("spectrum", "png", WIDTH, HEIGHT, 24, "#ffffff")
    assert not defaults.show_grid
    assert not defaults.show_title

    options = VideoOptions.create("spectrum", "prores", 1920, 1080, 30, "#4da3ff", True)
    assert options.color == (0x4D, 0xA3, 0xFF)
    assert not options.show_frame
    for bad in [(1921, 1080, 30, "#ffffff"), (1920, 1080, 29, "#ffffff"), (1920, 1080, 30, "red"), (100, 100, 30, "#ffffff")]:
        with pytest.raises(ValueError):
            VideoOptions.create("spectrum", "prores", *bad, True)

    assert VideoOptions.create("chords", "png", WIDTH, HEIGHT, 24, "#ffffff", True, scale=0.5).scale == 0.5
    with pytest.raises(ValueError, match="Overlay size"):
        VideoOptions.create("chords", "png", WIDTH, HEIGHT, 24, "#ffffff", True, scale=1.01)


def test_overlay_title_visibility_can_be_toggled(monkeypatch):
    from app.video import neon_overlay

    labels = []
    original_draw_text = neon_overlay.draw_text

    def record_draw_text(mask, center_x, baseline, label, size, weight, tracking=0):
        labels.append(label)
        return original_draw_text(mask, center_x, baseline, label, size, weight, tracking)

    monkeypatch.setattr(neon_overlay, "draw_text", record_draw_text)
    renderer = ChordRenderer(WIDTH, HEIGHT, WHITE, "en", ["C"])
    renderer.set_show_title(False)
    renderer.draw(("C", 1.0))

    assert labels == ["C"]


def test_overlay_scale_keeps_output_dimensions_and_centers_smaller_content():
    image = Image.new("RGBA", (WIDTH, HEIGHT))
    ImageDraw.Draw(image).rectangle((110, 50, 209, 129), fill=WHITE + (255,))

    scaled = Image.frombytes("RGBA", (WIDTH, HEIGHT), _scale_frame(image.tobytes(), WIDTH, HEIGHT, 0.5))

    assert scaled.size == (WIDTH, HEIGHT)
    left, top, right, bottom = scaled.getchannel("A").getbbox()
    assert right - left <= 60 and bottom - top <= 50
    assert (left + right) // 2 == WIDTH // 2
    assert (top + bottom) // 2 == HEIGHT // 2


# --- chord display timing ------------------------------------------------------------


def test_chord_at_holds_through_short_gaps_only():
    chords = [segment(0, 1.0, 2.0), segment(7, 2.5, 3.0)]  # C, then G after a 0.5 s gap

    def name(time):
        chord = chord_at(chords, time)
        return chord.chord.name if chord else None

    assert name(0.5) is None
    assert name(1.5) == "C"
    assert name(2.2) == "C"  # held through the gap
    assert name(2.7) == "G"
    assert name(4.9) == "G"  # held 2 s after the last chord ...
    assert name(5.1) is None  # ... then hidden


def test_current_note_states_merge_octaves_and_follow_note_offs():
    midi = MidiData(
        notes=[
            Note(60, 90, 0.0, 0.75, 0, 0.75),
            Note(72, 90, 0.25, 1.0, 1, 1.0),
            Note(61, 90, 0.25, 1.25, 0, 1.25),
            Note(62, 90, 1.0, 1.5, 0, 1.5),
        ],
        duration=1.5,
    )
    keys = KeyAnalysis(
        overall=Key(2, "minor"),
        segments=[KeySegment(0.0, 1.0, Key(2, "minor")), KeySegment(1.0, 1.5, Key(9, "major"))],
    )

    states = current_note_states(midi, keys, fps=4)

    assert tuple(pc for pc, _ in states[2][0]) == (0, 1)  # C in two octaves appears once.
    assert tuple(pc for pc, _ in states[3][0]) == (0, 1)  # C and Db remain held after the first C releases.
    assert tuple(pc for pc, _ in states[4][0]) == (1,)  # The C# spelling follows the key change.
    assert pitch_class_name(states[4][0][0][0], states[4][1]) == "C#"
    assert tuple(pc for pc, _ in states[5][0]) == (2,)
    assert states[-1] == ((), False)


def test_current_note_states_fade_in_and_out():
    midi = MidiData(notes=[Note(60, 90, 0.1, 0.5, 0, 0.5)], duration=0.8)
    keys = KeyAnalysis(overall=None, segments=[])

    states = current_note_states(midi, keys, fps=100)

    assert states[10][0] == ()
    assert states[11][0][0][1] == pytest.approx(0.25)
    assert states[12][0][0][1] == pytest.approx(0.5)
    assert states[14][0][0][1] == 1
    assert states[46][0][0][1] == pytest.approx(1)
    assert states[47][0][0][1] == pytest.approx(0.75)
    assert states[48][0][0][1] == pytest.approx(0.5)
    assert states[49][0][0][1] == pytest.approx(0.25)
    assert states[50][0] == ()


def test_current_notes_renderer_keeps_brackets_when_no_notes_are_active(monkeypatch):
    from app.video import current_notes_renderer

    labels = []
    original_draw_text = current_notes_renderer.draw_text

    def record_draw_text(mask, center_x, baseline, label, size, weight, tracking=0):
        labels.append(label)
        return original_draw_text(mask, center_x, baseline, label, size, weight, tracking)

    monkeypatch.setattr(current_notes_renderer, "draw_text", record_draw_text)
    renderer = CurrentNotesRenderer(WIDTH, HEIGHT, WHITE, "en")

    renderer.draw(((), False))

    assert labels[-2:] == ["[", "]"]


# --- frame renderers -----------------------------------------------------------------


def test_spectrum_frame_draws_peak_where_the_note_is():
    frequencies = log_frequencies(512)
    levels = np.full(512, MIN_DB)
    levels[np.argmin(np.abs(frequencies - 1000))] = -3.0  # one loud bin at 1 kHz
    renderer = SpectrumRenderer(WIDTH, HEIGHT, WHITE, show_grid=False)
    image = as_image(renderer.render(levels, frequencies))

    peak_column = int(np.argmax((image[..., 3] > 128).sum(axis=0)))
    expected = np.log(1000 / 20) / np.log(20000 / 20) * WIDTH
    assert abs(peak_column - expected) <= 3
    assert image[: HEIGHT // 2, : WIDTH // 4, 3].max() == 0  # top-left stays transparent


def test_centered_spectrum_bars_are_separated_and_share_a_midpoint():
    width, height = 640, 360
    frequencies = log_frequencies(512)
    levels = np.full(512, -3.0)
    renderer = SpectrumRenderer(width, height, WHITE, show_grid=False, display_style="centered_bars")
    image = np.frombuffer(renderer.render(levels, frequencies), dtype=np.uint8).reshape(height, width, 4)
    alpha = image[..., 3]
    center_y = round((renderer.top + renderer.bottom) / 2 - 0.5)

    occupied_columns = np.flatnonzero(alpha[center_y] > 0)
    assert BAR_COUNT * 4 <= len(occupied_columns) < width
    assert alpha[center_y - 20].sum() == alpha[center_y + 20].sum()
    assert alpha[:, 0].sum() == 0

    spacing = (renderer.right - renderer.left) / BAR_COUNT
    half_length = (renderer.bottom - renderer.top) * (69 / 72) / 2
    half_width = spacing * BAR_WIDTH_RATIO / 2
    tip_y = int(round((renderer.top + renderer.bottom) / 2 - half_length - half_width * 0.6 - 0.5))
    assert alpha[tip_y].sum() < alpha[center_y].sum()


def test_video_options_validate_spectrum_style():
    options = VideoOptions.create(
        "spectrum", "prores", WIDTH, HEIGHT, 30, "#ffffff", True, spectrum_style="centered_bars"
    )
    assert options.spectrum_style == "centered_bars"
    with pytest.raises(ValueError, match="Spectrum style"):
        VideoOptions.create("spectrum", "prores", WIDTH, HEIGHT, 30, "#ffffff", True, spectrum_style="dots")


def test_spectrum_grid_adds_labels_and_lines():
    frequencies = log_frequencies(512)
    silent = np.full(512, MIN_DB)
    plain = as_image(SpectrumRenderer(WIDTH, HEIGHT, WHITE, show_grid=False).render(silent, frequencies))
    grid = as_image(SpectrumRenderer(WIDTH, HEIGHT, WHITE, show_grid=True).render(silent, frequencies))
    assert (grid[..., 3] > 0).sum() > (plain[..., 3] > 0).sum() * 3


def test_chord_frame_has_centered_box_with_text():
    renderer = ChordRenderer(WIDTH, HEIGHT, (255, 200, 0), "de", ["C", "Am7"])
    empty = as_image(renderer.render(None))
    frame = as_image(renderer.render("Am7"))

    assert empty.max() == 0
    alpha = frame[..., 3]
    assert alpha[HEIGHT // 2, WIDTH // 2] > 0 and alpha[0, 0] == 0 and alpha[-1, -1] == 0
    # Neon core: the accent colour mixed with white -> bright, warm pixels.
    text_pixels = (frame[..., 0] > 230) & (frame[..., 1] > 200) & (frame[..., 2] < 200) & (alpha > 200)
    assert text_pixels.sum() > 20
    # Same box size for every chord, so the field doesn't jump.
    assert (as_image(renderer.render("C"))[..., 3] > 0).sum() == (alpha > 0).sum()


# --- full render -----------------------------------------------------------------------


def probe(path) -> dict:
    output = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
         "-show_entries", "stream=codec_name,pix_fmt,width,height,nb_read_frames", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    return json.loads(output)["streams"][0]


@pytest.mark.parametrize("kind", ["spectrum", "chords", "key", "note_rate", "heatmap", "harmony", "circle"])
def test_render_prores_with_alpha(tmp_path, kind):
    midi = parse_midi(build_midi(chord_events([60, 64, 67], 0, 2)))  # 1 s
    options = VideoOptions.create(kind, "prores", WIDTH, HEIGHT, 24, "#ffffff", True)
    progress = []
    path = render_video(midi, options, tmp_path / "out", progress.append)

    info = probe(path)
    assert path.suffix == ".mov"
    assert info["codec_name"] == "prores" and info["pix_fmt"] == "yuva444p12le"
    assert (info["width"], info["height"]) == (WIDTH, HEIGHT)
    assert int(info["nb_read_frames"]) == 25  # 0..1 s at 24 fps
    assert progress[-1] == 1.0


def test_render_wrapped_has_its_own_length(tmp_path):
    """The end screen is a clip of its own, not as long as the piece."""
    from app.video.wrapped import collect_facts, wrapped_cards
    from app.video.wrapped_renderer import WrappedRenderer

    midi = parse_midi(build_midi(chord_events([60, 64, 67], 0, 2)))
    options = VideoOptions.create("wrapped", "prores", WIDTH, HEIGHT, 24, "#ffffff", True)
    progress = []
    path = render_video(midi, options, tmp_path / "out", progress.append)

    renderer = WrappedRenderer(WIDTH, HEIGHT, (255, 255, 255), "de", wrapped_cards(collect_facts(midi), "de"))
    info = probe(path)
    assert info["pix_fmt"] == "yuva444p12le"
    assert int(info["nb_read_frames"]) == renderer.frame_count(24) > 25
    assert progress[-1] == 1.0


@pytest.mark.parametrize("kind", ["chords", "key", "note_rate", "harmony", "circle", "current_notes"])
def test_frame_can_be_switched_off(kind):
    """Without the frame the glass panel and border disappear, the glowing content stays."""
    from app.video.render import _FRAME_SOURCES

    midi = parse_midi(build_midi(chord_events([60, 64, 67], 0, 2) + chord_events([55, 59, 62], 2, 2)))

    def visible_pixels(show_frame: bool) -> int:
        options = VideoOptions.create(kind, "png", WIDTH, HEIGHT, 24, "#00e5ff", True, "de", show_frame)
        frame = list(_FRAME_SOURCES[kind](midi, options))[12]  # 0.5 s
        return int((as_image(frame)[..., 3] > 0).sum())

    framed, frameless = visible_pixels(True), visible_pixels(False)
    assert 0 < frameless < framed * 0.8


def test_render_png_sequence_zip(tmp_path):
    midi = parse_midi(build_midi(chord_events([60, 64, 67], 0, 1)))  # 0.5 s
    options = VideoOptions.create("chords", "png", WIDTH, HEIGHT, 24, "#ffffff", True)
    path = render_video(midi, options, tmp_path / "out", lambda _: None, frame_prefix="song_chords")

    assert path.suffix == ".zip"
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == 13 and names[0] == "song_chords_000000.png"
        assert archive.read(names[0])[:8] == b"\x89PNG\r\n\x1a\n"
    assert not (tmp_path / "out_frames").exists()  # temporary frames cleaned up


# --- API -------------------------------------------------------------------------------


def test_video_api_job_lifecycle():
    client = TestClient(app)
    midi = build_midi(chord_events([60, 64, 67], 0, 1))
    response = client.post(
        "/api/videos",
        files={"file": ("My Song (1).mid", midi, "audio/midi")},
        data={"kind": "chords", "format": "prores", "width": WIDTH, "height": HEIGHT, "fps": 24},
    )
    assert response.status_code == 202
    job = response.json()

    deadline = time.monotonic() + 30
    while job["status"] in ("queued", "running") and time.monotonic() < deadline:
        time.sleep(0.1)
        job = client.get(f"/api/videos/{job['id']}").json()

    assert job["status"] == "done", job
    assert job["file_name"] == "My_Song_1_chords.mov"
    download = client.get(f"/api/videos/{job['id']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "video/quicktime"
    assert len(download.content) == job["size_bytes"]


def test_video_api_rejects_bad_options_and_unknown_jobs():
    client = TestClient(app)
    midi = build_midi(chord_events([60], 0, 1))
    response = client.post(
        "/api/videos", files={"file": ("a.mid", midi, "audio/midi")}, data={"kind": "spectrum", "fps": 29}
    )
    assert response.status_code == 400
    response = client.post(
        "/api/videos", files={"file": ("a.mid", midi, "audio/midi")}, data={"kind": "spectrum", "scale": 1.01}
    )
    assert response.status_code == 400
    assert client.get("/api/videos/does-not-exist").status_code == 404
