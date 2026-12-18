import re
from utilities.config import CONSTANTS, ROOTS

ROOTS_TO_INDEX: dict[str, int] = {root: idx for idx, root in enumerate(ROOTS)}
NOTE_REGEX = re.compile(r"([A-G]#?)(-?\d+)")
A4_CODE: int = ROOTS_TO_INDEX["A"] + 12 * 4
A4_FREQUENCY_HZ = 440.0

def parse_note(note: str) -> tuple[str, int] | None:
    """
    Parses note to the tuple (root, octave). Return None for invalid input.
    """
    match = NOTE_REGEX.fullmatch(note)
    if not match:
        return None
    root, octave_str = match.groups()
    if root not in ROOTS:
        return None
    octave = int(octave_str)
    if not (CONSTANTS["MIN_OCTAVE"] <= octave <= CONSTANTS["MAX_OCTAVE"]):
        return None
    return (root, octave)

def check_note_format(note: str) -> bool:
    """
    Checks if the string correctly defines some note.
    """
    return parse_note(note) is not None

def note_to_code(note: str) -> int:
    """
    Returns code of the note. Input format: <note><octave>. Examples: A#3, E2, C4
    """
    parsed = parse_note(note)
    if parsed is None:
        raise ValueError(f"Invalid note: '{note}'")
    root, octave = parsed
    return ROOTS_TO_INDEX[root] + 12 * octave

def code_to_note(code: int) -> str:
    """
    Returns note which corresponds to the code.
    """
    index = code % 12
    octave = code // 12
    note = f"{ROOTS[index]}{octave}"
    if not check_note_format(note):
        raise ValueError("Invalid note code.")
    return note

def transpose(note: str, step: int) -> str:
    new_code = note_to_code(note) + step
    return code_to_note(new_code)

def note_to_frequency(note: str, *, rounded: bool = True) -> float:
    frequency = A4_FREQUENCY_HZ * 2 ** ((note_to_code(note) - A4_CODE) / 12)
    return round(frequency, 1) if rounded else frequency

if __name__ == "__main__":
    print(note_to_frequency("A4"))
