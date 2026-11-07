from utilities.config import UNIT_WEIGHTS

GAUGES: list(float) = list(UNIT_WEIGHTS.keys())
GAUGE_TO_INDEX: dict[str, int] = {gauge: i for i, gauge in enumerate(GAUGES)}

def get_gauge_shift(gauge: str, step: int) -> str | None:
    """
    Returns the gauge that is `step` positions away from `gauge` in the ordered list.
    `step` can be positive (forward) or negative (backward).
    Returns None if the resulting position is out of range.
    """
    idx = GAUGE_TO_INDEX[gauge]
    new_idx = idx + step
    if 0 <= new_idx < len(GAUGES):
        return GAUGES[new_idx]
    return None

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
    return gauge in GAUGES