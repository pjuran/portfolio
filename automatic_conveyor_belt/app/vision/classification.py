"""Klasifikace matic podle průměru v milimetrech.

Kalibrace px → mm umožňuje nezávislost na výšce kamery a objektivu.
Medián z více snímků stabilizuje klasifikaci.
"""

from collections import deque
from statistics import median

DETECT_NIC = "nic"
DETECT_M8 = "M8"
DETECT_M10 = "M10"
DETECT_M12 = "M12"

NUT_DIAMETERS_MM = {
    DETECT_M8: 13.0,
    DETECT_M10: 17.0,
    DETECT_M12: 19.0,
}

THRESH_M8_M10_MM = 15.0
THRESH_M10_M12_MM = 18.0

DEFAULT_PX_PER_MM = 9.72


def classify_by_mm(diameter_mm: float) -> str:
    """Klasifikuje matku podle průměru v mm."""
    if diameter_mm < THRESH_M8_M10_MM:
        return DETECT_M8
    elif diameter_mm < THRESH_M10_M12_MM:
        return DETECT_M10
    else:
        return DETECT_M12


class MedianBuffer:
    """Klouzavý buffer průměrů – vrací medián pro stabilní klasifikaci."""

    def __init__(self, size: int = 5):
        self._buffer: deque[float] = deque(maxlen=size)

    def add(self, value: float) -> None:
        self._buffer.append(value)

    def get_median(self) -> float | None:
        if not self._buffer:
            return None
        return median(self._buffer)

    def clear(self) -> None:
        self._buffer.clear()

    def is_full(self) -> bool:
        return len(self._buffer) == self._buffer.maxlen

    def __len__(self) -> int:
        return len(self._buffer)
