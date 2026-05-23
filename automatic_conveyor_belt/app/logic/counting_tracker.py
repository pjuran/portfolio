"""Počítání matic při běžícím pásu – CentroidTracker s counting line.

Každá matice je započítána pouze jednou při překročení virtuální čáry.
Tracker přiřazuje stabilní ID objektům a sleduje jejich pozici mezi snímky.
"""

from app.vision.classification import DETECT_NIC, MedianBuffer, classify_by_mm

CONFIRM_FRAMES = 1
MAX_DISAPPEARED = 20
MAX_DISTANCE = 50.0
MEDIAN_BUFFER_SIZE = 3
# Polovina tloušťky counting pásma (v pixelech) – místo jedné čáry je to pruh.
COUNT_BAND_HALF_PX = 10


class CountingTracker:
    """Tracker pro počítání matic na pohybujícím se pásu.

    Sleduje objekty mezi snímky pomocí centroidů a počítá je
    při překročení counting line (vodorovná čára uprostřed obrazu).
    Pás se pohybuje svisle – objekty překračují čáru v ose Y.
    """

    def __init__(self, count_line_y: float | None = None,
                 max_disappeared: int = MAX_DISAPPEARED,
                 max_distance: float = MAX_DISTANCE):
        self._next_id = 0
        self._objects: dict[int, dict] = {}
        self._disappeared: dict[int, int] = {}
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance
        self.count_line_y: float | None = count_line_y
        self.counts = {"M8": 0, "M10": 0, "M12": 0}

    def set_count_line(self, y: float) -> None:
        self.count_line_y = y

    def update(self, detections: list[dict]) -> None:
        """Aktualizuje tracker novými detekcemi a počítá překročení čáry.

        detections: [{"cx": int, "cy": int, "diameter_mm": float, "label": str}, ...]
        """
        if not detections:
            for oid in list(self._disappeared):
                self._disappeared[oid] += 1
                if self._disappeared[oid] > self.max_disappeared:
                    self._deregister(oid)
            return

        if not self._objects:
            for det in detections:
                self._register(det)
            return

        object_ids = list(self._objects.keys())
        used_detections: set[int] = set()

        for oid in object_ids:
            obj = self._objects[oid]
            best_dist = self.max_distance
            best_idx = -1

            for i, det in enumerate(detections):
                if i in used_detections:
                    continue
                dx = det["cx"] - obj["cx"]
                dy = det["cy"] - obj["cy"]
                dist = (dx * dx + dy * dy) ** 0.5
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i

            if best_idx >= 0:
                det = detections[best_idx]
                used_detections.add(best_idx)

                prev_cy = obj["cy"]
                obj["cx"] = det["cx"]
                obj["cy"] = det["cy"]
                obj["prev_cy"] = prev_cy
                obj["median_buf"].add(det["diameter_mm"])
                obj["frames"] += 1
                self._disappeared[oid] = 0

                self._check_counting_line(oid)
            else:
                self._disappeared[oid] += 1
                if self._disappeared[oid] > self.max_disappeared:
                    self._deregister(oid)

        for i, det in enumerate(detections):
            if i not in used_detections:
                self._register(det)

    def _check_counting_line(self, oid: int) -> None:
        """Zkontroluje zda objekt překročil counting line a započítá ho."""
        if self.count_line_y is None:
            return

        obj = self._objects[oid]
        if obj["counted"]:
            return
        if obj["frames"] < CONFIRM_FRAMES:
            return

        prev_cy = obj["prev_cy"]
        current_cy = obj["cy"]
        line = self.count_line_y

        band_min = line - COUNT_BAND_HALF_PX
        band_max = line + COUNT_BAND_HALF_PX

        # Započítej, pokud trajektorie protne rozšířené pásmo okolo čáry,
        # i když kvůli dropnutému snímku přesnou čáru "přeskočí".
        in_band_before = band_min <= prev_cy <= band_max
        in_band_after = band_min <= current_cy <= band_max

        crossed = (
            in_band_before
            or in_band_after
            or (prev_cy < band_min <= current_cy)
            or (prev_cy > band_max >= current_cy)
        )

        if crossed:
            med_diam = obj["median_buf"].get_median()
            if med_diam is not None:
                label = classify_by_mm(med_diam)
                if label != DETECT_NIC and label in self.counts:
                    self.counts[label] += 1
                    obj["counted"] = True
                    obj["type"] = label
                    print(f"[COUNT] {label} (ID {oid}) překročil čáru"
                          f" | M8={self.counts['M8']}"
                          f" M10={self.counts['M10']}"
                          f" M12={self.counts['M12']}")

    def _register(self, det: dict) -> None:
        oid = self._next_id
        self._next_id += 1
        buf = MedianBuffer(size=MEDIAN_BUFFER_SIZE)
        buf.add(det["diameter_mm"])
        self._objects[oid] = {
            "cx": det["cx"],
            "cy": det["cy"],
            "prev_cy": det["cy"],
            "median_buf": buf,
            "frames": 1,
            "counted": False,
            "type": det.get("label", DETECT_NIC),
        }
        self._disappeared[oid] = 0

    def _deregister(self, oid: int) -> None:
        self._objects.pop(oid, None)
        self._disappeared.pop(oid, None)

    def get_counts(self) -> dict:
        result = dict(self.counts)
        result["celkem"] = sum(self.counts.values())
        return result

    def get_tracked_objects(self) -> list[dict]:
        """Vrací aktuálně sledované objekty pro vizualizaci."""
        return [
            {
                "id": oid,
                "cx": obj["cx"],
                "cy": obj["cy"],
                "type": obj["type"],
                "counted": obj["counted"],
                "frames": obj["frames"],
            }
            for oid, obj in self._objects.items()
        ]

    def reset(self) -> None:
        self._next_id = 0
        self._objects.clear()
        self._disappeared.clear()
        self.counts = {"M8": 0, "M10": 0, "M12": 0}

    def clear(self) -> None:
        self.reset()
