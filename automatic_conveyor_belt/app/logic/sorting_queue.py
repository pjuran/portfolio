"""Logika třídění: fronta objektů, centroid tracking, servo worker, statistiky.

Fronta řídí časování – když matka dorazí k servům, RPi pošle příkaz Arduinu.
Arduino provede pohyb serv a automaticky je resetuje.
Centroid tracker přiřazuje ID objektům pro stabilní sledování.
"""

import threading
from time import sleep, time

from app.hardware.servo_control import sort_nut, reset_servos
from app.vision.classification import DETECT_M8, DETECT_M10, DETECT_M12, DETECT_NIC, MedianBuffer

SERVO_ACTIVATE = 5.5
SERVO_RESET = 6.0
QUEUE_KEEP = 10.0

CONFIRM_FRAMES = 4

queue: list[dict] = []
queue_lock = threading.Lock()

sort_action = "rovne"
sort_action_lock = threading.Lock()

sort_stats = {"M8": 0, "M10": 0, "M12": 0}
sort_stats_lock = threading.Lock()


class CentroidTracker:
    """Jednoduchý tracker objektů podle polohy centroidu.

    Přiřazuje stabilní ID objektům pohybujícím se na pásu.
    Pro každý sledovaný objekt udržuje MedianBuffer průměrů.
    """

    def __init__(self, max_disappeared: int = 10, max_distance: float = 60.0):
        self._next_id = 0
        self._objects: dict[int, dict] = {}
        self._disappeared: dict[int, int] = {}
        self._confirmed: set[int] = set()
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance

    def update(self, detections: list[dict]) -> list[dict]:
        """Aktualizuje tracker novými detekcemi.

        detections: [{"cx": int, "cy": int, "diameter_mm": float, "label": str}, ...]
        Vrací seznam nově potvrzených objektů k zařazení do fronty.
        """
        newly_confirmed = []

        if not detections:
            for oid in list(self._disappeared):
                self._disappeared[oid] += 1
                if self._disappeared[oid] > self.max_disappeared:
                    self._deregister(oid)
            return newly_confirmed

        if not self._objects:
            for det in detections:
                self._register(det)
            return newly_confirmed

        object_ids = list(self._objects.keys())
        used_detections = set()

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
                obj["cx"] = det["cx"]
                obj["cy"] = det["cy"]
                obj["median_buf"].add(det["diameter_mm"])
                obj["last_label"] = det["label"]
                obj["frames"] += 1
                self._disappeared[oid] = 0

                if (oid not in self._confirmed
                        and obj["frames"] >= CONFIRM_FRAMES
                        and obj["median_buf"].is_full()):
                    med_diam = obj["median_buf"].get_median()
                    from app.vision.classification import classify_by_mm
                    final_label = classify_by_mm(med_diam)
                    if final_label != DETECT_NIC:
                        self._confirmed.add(oid)
                        newly_confirmed.append({
                            "type": final_label,
                            "diameter_mm": med_diam,
                            "detect_time": time(),
                        })
            else:
                self._disappeared[oid] += 1
                if self._disappeared[oid] > self.max_disappeared:
                    self._deregister(oid)

        for i, det in enumerate(detections):
            if i not in used_detections:
                self._register(det)

        return newly_confirmed

    def _register(self, det: dict) -> None:
        oid = self._next_id
        self._next_id += 1
        buf = MedianBuffer(size=5)
        buf.add(det["diameter_mm"])
        self._objects[oid] = {
            "cx": det["cx"],
            "cy": det["cy"],
            "median_buf": buf,
            "last_label": det["label"],
            "frames": 1,
        }
        self._disappeared[oid] = 0

    def _deregister(self, oid: int) -> None:
        self._objects.pop(oid, None)
        self._disappeared.pop(oid, None)
        self._confirmed.discard(oid)

    def clear(self) -> None:
        self._objects.clear()
        self._disappeared.clear()
        self._confirmed.clear()


tracker = CentroidTracker()


def add_to_queue(item_type: str, detect_time: float | None = None) -> None:
    """Přidá potvrzený objekt do třídící fronty."""
    with queue_lock:
        queue.append({
            "type": item_type,
            "detect_time": detect_time or time(),
            "status": "traveling",
        })
    print(f"{item_type} → přidáno do fronty")


def get_queue_snapshot(now: float | None = None) -> list[dict]:
    """Vrací snapshot fronty pro API/UI."""
    now = now or time()
    with queue_lock:
        return [
            {
                "type": q["type"],
                "progress": min((now - q["detect_time"]) / SERVO_RESET, 1.0),
                "status": q["status"],
            }
            for q in queue
            if q["status"] != "done" or now - q["detect_time"] < 8
        ]


def get_stats() -> dict:
    with sort_stats_lock:
        s = dict(sort_stats)
    s["celkem"] = sum(s.values())
    return s


def reset_stats() -> None:
    with sort_stats_lock:
        for k in sort_stats:
            sort_stats[k] = 0


def get_action() -> str:
    with sort_action_lock:
        return sort_action


def servo_worker(mode_getter) -> None:
    """Servo worker vlákno – zpracovává frontu a posílá příkazy Arduinu.

    Když matka dorazí k servům (SERVO_ACTIVATE), pošle SORT příkaz.
    Arduino provede pohyb a automaticky resetuje serva.
    Po SERVO_RESET RPi aktualizuje statistiky a uvolní frontu.
    """
    global sort_action

    active_item = None

    while True:
        now = time()
        mode = mode_getter()

        if mode != "trideni":
            reset_servos()
            with sort_action_lock:
                sort_action = "rovne"
            sleep(0.01)
            continue

        if active_item is None:
            with queue_lock:
                for q in queue:
                    if q["status"] == "traveling":
                        active_item = q
                        break

        if active_item is None:
            sleep(0.01)
            continue

        t_detect = active_item["detect_time"]
        t_activate = t_detect + SERVO_ACTIVATE
        t_reset = t_detect + SERVO_RESET
        elapsed = now - t_detect

        if now < t_activate:
            sleep(0.01)
            continue

        if active_item["status"] == "traveling":
            active_item["status"] = "sorting"
            label = active_item["type"]

            ok = sort_nut(label)
            if not ok:
                print(f"⚠️ SORT {label} SELHALO – Arduino nepřipojeno!")
                active_item["status"] = "error"
                active_item = None
                continue

            if label == DETECT_M8:
                with sort_action_lock:
                    sort_action = "doprava"
                print(f"▶ Arduino: SORT M8 → doprava [{elapsed:.2f}s]")
            elif label == DETECT_M10:
                with sort_action_lock:
                    sort_action = "doleva"
                print(f"▶ Arduino: SORT M10 → doleva [{elapsed:.2f}s]")
            else:
                with sort_action_lock:
                    sort_action = "rovne"
                print(f"▶ Arduino: SORT M12 → rovně [{elapsed:.2f}s]")

        if now >= t_reset:
            with sort_action_lock:
                sort_action = "rovne"

            with sort_stats_lock:
                key = active_item["type"]
                if key in sort_stats:
                    sort_stats[key] += 1

            active_item["status"] = "done"
            print(f"▶ Hotovo [{elapsed:.2f}s] | {get_stats()}")
            active_item = None

            with queue_lock:
                queue[:] = [q for q in queue if now - q["detect_time"] < QUEUE_KEEP]

        sleep(0.01)
