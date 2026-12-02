"""Texts shown in the videos, in German and English."""

from app.analysis.key import Key
from app.video.options import Language

_TEXTS: dict[str, dict[Language, str]] = {
    "chord": {"de": "Akkord", "en": "Chord"},
    "key": {"de": "Tonart", "en": "Key"},
    "modulation": {"de": "Modulation", "en": "Key change"},
    "notes_per_second": {"de": "Noten pro Sekunde", "en": "Notes per second"},
    "total": {"de": "Gesamt", "en": "Total"},
    "record": {"de": "Rekord", "en": "Record"},
    "new_record": {"de": "Neuer Rekord", "en": "New record"},
    "degree": {"de": "Stufe", "en": "Degree"},
    "in_key": {"de": "in", "en": "in"},
    "circle_of_fifths": {"de": "Quintenzirkel", "en": "Circle of fifths"},
    "current_notes": {"de": "Aktuelle Noten", "en": "Current notes"},
    "song_wrapped": {"de": "Song Wrapped", "en": "Song Wrapped"},
}

# Names of the known chord progressions (app/analysis/harmony.py).
PROGRESSION_NAMES: dict[str, dict[Language, str]] = {
    "pop": {"de": "Die Pop-Formel", "en": "The pop formula"},
    "fifties": {"de": "Doo-Wop-Folge", "en": "Doo-wop progression"},
    "canon": {"de": "Pachelbel-Kanon", "en": "Pachelbel's Canon"},
    "royal_road": {"de": "Royal Road (J-Pop)", "en": "Royal Road (J-pop)"},
    "andalusian": {"de": "Andalusische Kadenz", "en": "Andalusian cadence"},
    "two_five_one": {"de": "Jazz-Kadenz II–V–I", "en": "Jazz ii–V–I"},
    "circle_of_fifths": {"de": "Quintfall", "en": "Circle of fifths"},
}


def text(name: str, language: Language) -> str:
    return _TEXTS[name][language]


def display_accidentals(name: str) -> str:
    """'Bb' -> 'B♭', 'F#m7' -> 'F♯m7' (only right after a note letter, so 'm7b5' stays)."""
    out = []
    for i, char in enumerate(name):
        if char in "#b" and i > 0 and name[i - 1] in "ABCDEFG":
            out.append("♯" if char == "#" else "♭")
        else:
            out.append(char)
    return "".join(out)


def key_name(key: Key, language: Language) -> str:
    """German: 'd-Moll', 'B♭-Dur'; English: 'D minor', 'B♭ major'."""
    tonic = display_accidentals(key.tonic_name)
    if language == "de":
        return f"{tonic.lower() if key.mode == 'minor' else tonic}-{'Moll' if key.mode == 'minor' else 'Dur'}"
    return f"{tonic} {key.mode}"


def progression_text(progression_id: str, count: int, language: Language) -> str:
    """'Die Pop-Formel', 'Die Pop-Formel ×3'."""
    name = PROGRESSION_NAMES[progression_id][language]
    return f"{name} ×{count}" if count > 1 else name


def key_context(key: Key, language: Language) -> str:
    """'in d-Moll' / 'in D minor': what the numerals refer to."""
    return f"{text('in_key', language)} {key_name(key, language)}"


