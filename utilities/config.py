import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_json(filename: str) -> Any:
    with open(DATA_DIR / filename, encoding="UTF-8") as f:
        return json.load(f)

CONSTANTS: dict[str, Any] = load_json("constants.json")
ROOTS: list[str] = load_json("roots.json")
UNIT_WEIGHTS: dict[str, float] = load_json("unit_weights.json")
PRESETS: dict[str, Any] = load_json("presets.json")