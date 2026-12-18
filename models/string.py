from math import isfinite
from typing import Any
from models.observable import Observable
from utilities.config import CONSTANTS
from utilities.notes import (
    check_note_format,
    note_to_frequency,
    transpose as transpose_note,
)
from utilities.gauges import (
    check_gauge,
    closest_gauge_by_unit_weight,
    gauge_to_unit_weight,
    get_gauge_shift,
)

class String(Observable):

    def __init__(self, scale: float, note: str, gauge: str):
        super().__init__()
        self._scale: float = 0.0
        self._note: str = ""
        self._gauge: str = ""

        self._set_scale(scale)
        self._set_note(note)
        self._set_gauge(gauge)


    # ------ Raw setters ------
    def _set_scale(self, value: float) -> None:
        if not (CONSTANTS["MIN_SCALE"] <= value <= CONSTANTS["MAX_SCALE"]):
            raise ValueError(f"Scale {value} is out of bounds [{CONSTANTS['MIN_SCALE']}, {CONSTANTS['MAX_SCALE']}]")
        self._scale = value

    def _set_gauge(self, value: str) -> None:
        if not check_gauge(value):
            raise ValueError(f"Missing gauge: {value}")
        self._gauge = value

    def _set_note(self, value: str) -> None:
        if not check_note_format(value):
            raise ValueError(f"Invalid note format: {value}")
        self._note = value

    # ------ Special modificating methods ------ 
    def transpose(self, step: int) -> bool:
        try:
            new_note = transpose_note(self.note, step)
        except ValueError:
            return False
        self.note = new_note
        return True

    def shift_gauge(self, step: int) -> bool:
        new_gauge = get_gauge_shift(self.gauge, step)
        if new_gauge is None:
            return False
        self.gauge = new_gauge
        return True

    def recommend_gauge(self, target_tension: float) -> str:
        """Return the closest catalog gauge for a target in lbf, using the current construction."""
        if not isfinite(target_tension) or target_tension <= 0:
            raise ValueError("Target tension must be finite and positive")
        target_unit_weight = target_tension / self._tension_per_unit_weight()
        return closest_gauge_by_unit_weight(self.gauge, target_unit_weight)

    def shift_scale(self, step: float) -> bool:
        new_scale = round(self.scale + step, 2)
        try:
            self.scale = new_scale
            return True
        except ValueError:
            return False


    # ------ Properties -------
    @property
    def scale(self) -> float:
        return self._scale

    @scale.setter
    def scale(self, value: float) -> None:
        if value == self._scale:
            return
        self._set_scale(value)

        self._notify_property_changed("scale", self._scale)
        self._notify_property_changed("tension", self.tension)


    @property
    def gauge(self) -> str:
        return self._gauge
    
    @gauge.setter
    def gauge(self, value: str) -> None:
        if value == self._gauge:
            return
        self._set_gauge(value)

        self._notify_property_changed("gauge", value)
        self._notify_property_changed("tension", self.tension)


    @property
    def note(self) -> str:
        return self._note

    @note.setter
    def note(self, value: str) -> None:
        if value == self._note:
            return
        self._set_note(value)

        self._notify_property_changed("note", self._note)
        self._notify_property_changed("frequency", self.frequency)
        self._notify_property_changed("tension", self.tension)


    @property
    def frequency(self) -> float:
        return note_to_frequency(self.note)

    def _tension_per_unit_weight(self) -> float:
        frequency = note_to_frequency(self.note, rounded=False)
        # Catalog weights are in lb/in, scales in inches, and tension in lbf.
        return (2 * self.scale * frequency) ** 2 / CONSTANTS["GRAVITATIONAL"]

    def _unrounded_tension(self) -> float:
        return self._tension_per_unit_weight() * gauge_to_unit_weight(self.gauge)

    @property
    def tension(self) -> float:
        return round(self._unrounded_tension(), 2)


    def to_dict(self) -> dict[str, Any]:
        """
        Returns dictionary with string configuration.
        """
        return {
            "scale": self.scale,
            "note": self.note,
            "gauge": self.gauge,
            "frequency": self.frequency,
            "tension": self.tension,
        }

    def __repr__(self) -> str:
        return f"String(scale={self.scale}, note='{self.note}', gauge='{self.gauge}', tension={self.tension})"



if __name__ == "__main__":
    from models.observable import Observer

    class Test(Observer):
        def __init__(self):
            self.data = list()

        def update(self, event_type, data):
            self.data.append((event_type, data))

    t = Test()

    s = String(25.5, "E2", "42")
    s.attach(t)
    s.shift_gauge(2)
    s.shift_scale(0.1)
    s.transpose(-3)
    for k, v in t.data:
        print(k, ": ")
        for x, y in v.items():
            print(f"\t{x}: {y}")
