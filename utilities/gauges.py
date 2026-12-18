from utilities.config import UNIT_WEIGHTS


def _gauge_diameter(gauge: str) -> float:
    return float(gauge.rstrip("wp"))


def _is_wound(gauge: str) -> bool:
    # In the current catalog unsuffixed gauges through .015 are plain,
    # and unsuffixed gauges from .028 up are wound.
    return gauge.endswith("w") or (not gauge.endswith("p") and _gauge_diameter(gauge) >= 28)


# Sort by diameter, with wound before plain for equal diameters.
GAUGES: list[str] = sorted(
    UNIT_WEIGHTS, key=lambda gauge: (_gauge_diameter(gauge), not _is_wound(gauge))
)
GAUGE_TO_INDEX: dict[str, int] = {gauge: i for i, gauge in enumerate(GAUGES)}


def get_gauge_shift(gauge: str, step: int) -> str | None:
    """
    Returns the gauge that is `step` positions away in diameter order.
    `step` can be positive (forward) or negative (backward).
    Returns None if the resulting position is out of range.
    """
    idx = GAUGE_TO_INDEX[gauge]
    new_idx = idx + step
    if 0 <= new_idx < len(GAUGES):
        return GAUGES[new_idx]
    return None


def closest_gauge_by_unit_weight(gauge: str, unit_weight: float) -> str:
    """Find the closest weight in the same construction, favoring heavier strings on ties."""
    wound = _is_wound(gauge)
    candidates = (candidate for candidate in GAUGES if _is_wound(candidate) == wound)

    def weight_difference(candidate: str) -> tuple[float, float]:
        weight = UNIT_WEIGHTS[candidate]
        return abs(weight - unit_weight), -weight

    return min(candidates, key=weight_difference)

def gauge_to_unit_weight(gauge: str) -> float:
    """
    Returns unit weight of the string that is corresponding to the given gauge.
    """
    try:
        return UNIT_WEIGHTS[gauge]
    except KeyError:
        raise KeyError(f"Unknown gauge: '{gauge}'")

def check_gauge(gauge: str) -> bool:
    """
    Returns True if gauge is in the list of allowed gauges. Else returns False.
    """
    return gauge in UNIT_WEIGHTS
