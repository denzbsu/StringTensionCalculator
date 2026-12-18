from functools import wraps
from typing import Any, Iterator
from models.observable import Observable, Observer
from models.string import String
from utilities.config import PRESETS

class StringSet(Observer, Observable):

    def __init__(self):
        super().__init__()
        self._strings: list(String) = list()


    def update(self, event_type: str, data: dict[str, Any]) -> None:
        """
        Receives events from individual String instances and forwards them.
        """
        if event_type == "property_changed":
            obj = data.get("object")
            if obj not in self._strings:
                return
            idx = self._strings.index(obj)
            new_data = {
                "object": self,
                "index": idx,
                "property": data["property"],
                "value": data["value"]
            }
            self._notify("string_changed", new_data)

    @classmethod
    def from_preset(cls, preset_name: str = None) -> "StringSet":
        """
        Factory method for creating String Set from preset.
        """
        target = preset_name or PRESETS["default"]
        strings_config = PRESETS["presets"][target]

        out = cls()

        for string in strings_config:
            out.add_string(string["scale"], string["note"], string["gauge"])
        
        return out

    @staticmethod
    def _check_index(func):
        @wraps(func)
        def wrapper(self, index: int, *args, **kwargs):
            if not (0 <= index < len(self._strings)):
                raise IndexError("Index out of bounds")
            return func(self, index, *args, **kwargs)
        return wrapper

    def add_string(self, scale: float, note: str, gauge: str) -> String:
        """
        Adds the string to the end of current string set and notifies the observer.
        """
        new_string = String(scale, note, gauge)
        new_string.attach(self)
        self._strings.append(new_string)
        self._notify("string_added", {
            "index": len(self._strings) - 1,
            "string": new_string
        })
        return new_string

    @_check_index
    def remove_string(self, index: int) -> String:
        """
        Removes the string from the index.
        """
        if not self._strings:
            raise IndexError("Cannot remove string from an empty StringSet")

        string_to_remove = self._strings[index]
        string_to_remove.detach(self)
        del self._strings[index]

        self._notify("string_removed", {"index": index})
        return string_to_remove

    def remove_last_string(self) -> String:
        idx = len(self._strings) - 1
        return self.remove_string(idx)

    @_check_index
    def transpose_string(self, index: int, step: int) -> bool:
        return self._strings[index].transpose(step)

    def transpose_all_strings(self, step: int) -> None:
        for string in self._strings:
            string.transpose(step)

    @_check_index
    def shift_gauge(self, index: int, step: int) -> bool:
        return self._strings[index].shift_gauge(step)

    def shift_all_gauges(self, step: int) -> None:
        for string in self._strings:
            string.shift_gauge(step)

    @_check_index
    def shift_scale(self, index: int, step: float) -> bool:
        return self._strings[index].shift_scale(step)

    def shift_all_scales(self, step: float) -> None:
        for string in self._strings:
            string.shift_scale(step)

    @_check_index
    def get_string_data(self, index: int) -> dict[str, Any]:
        return self._strings[index].to_dict()

    def get_all_strings_data(self) -> list[dict[str, Any]]:
        return [s.to_dict() for s in self._strings]

    @property
    def total_tension(self) -> float:
        return round(sum((s._unrounded_tension() for s in self._strings), 0.0), 2)


    # ------ Standard Container Protocols ------
    def __len__(self) -> int:
        return len(self._strings)

    @_check_index
    def __getitem__(self, index: int) -> String:
        return self._strings[index]

    def __iter__(self) -> Iterator[String]:
        return iter(self._strings)

    def __repr__(self) -> str:
        return f"StringSet(count={len(self._strings)}, total_tension={self.total_tension}lbs)"


if __name__ == "__main__":
    ss = StringSet.from_preset()

    ss.remove_last_string()

    for d in ss.get_all_strings_data():
        print(d)

    print(ss.total_tension)
    print(ss)
