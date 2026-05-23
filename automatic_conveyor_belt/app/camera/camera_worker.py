"""Kamerové vlákno: grabuje snímky z Basler USB kamery, spouští detekci/počítání.

Sdílený MJPEG buffer pro více klientů. Režimy: třídění (detect_single) / počítání (detect_all).
"""

import threading
from time import sleep, time

import cv2
import numpy as np

from app.logic.counting_tracker import CountingTracker
from app.logic.sorting_queue import CentroidTracker, add_to_queue, tracker
from app.vision.classification import DEFAULT_PX_PER_MM, DETECT_NIC
from app.vision.detection import detect_all, detect_single

MODE_SORTING = "trideni"
MODE_COUNTING = "pocitani"

_camera_frame: bytes | None = None
_camera_frame_lock = threading.Lock()
_camera_error_frame: bytes | None = None
_camera_thread: threading.Thread | None = None
_camera_thread_started = False

_app_mode = MODE_SORTING
_app_mode_lock = threading.Lock()

_detect_result = DETECT_NIC
_detect_lock = threading.Lock()

_count_result: dict = {"M8": 0, "M10": 0, "M12": 0, "celkem": 0, "items": []}
_count_lock = threading.Lock()

counting_tracker = CountingTracker()

_camera_fps = 0.0
_camera_fps_lock = threading.Lock()

px_per_mm = DEFAULT_PX_PER_MM

LABEL_COLORS = {
    "M8":  (0, 200, 255),
    "M10": (255, 100, 100),
    "M12": (0, 180, 120),
}


def get_mode() -> str:
    with _app_mode_lock:
        return _app_mode


def set_mode(mode: str) -> None:
    global _app_mode, _detect_result, _count_result
    with _app_mode_lock:
        _app_mode = mode
    with _detect_lock:
        _detect_result = DETECT_NIC
    with _count_lock:
        _count_result = {"M8": 0, "M10": 0, "M12": 0, "celkem": 0, "items": []}
    tracker.clear()
    counting_tracker.clear()
    print(f"Režim přepnut na: {mode}")


def get_detection() -> str:
    with _detect_lock:
        return _detect_result


def get_counts() -> dict:
    with _count_lock:
        return dict(_count_result)


def get_fps() -> float:
    with _camera_fps_lock:
        return round(_camera_fps, 1)


def _fallback_frame() -> bytes:
    img = np.zeros((480, 640, 3), dtype="uint8")
    img[:] = (40, 40, 40)
    cv2.putText(
        img, "Kamera nedostupna", (180, 240),
        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (200, 200, 200), 2,
    )
    _, jpeg = cv2.imencode(".jpg", img)
    return jpeg.tobytes()


def _draw_counting_overlay(frame: np.ndarray, counts: dict) -> None:
    """Vykreslí detekované kružnice a souhrn do snímku (počítací režim)."""
    for it in counts.get("items", []):
        cx, cy, r = it["cx"], it["cy"], it["r"]
        label = it["label"]
        color = LABEL_COLORS.get(label, (200, 200, 200))

        cv2.circle(frame, (cx, cy), r, color, 2)
        cv2.circle(frame, (cx, cy), 3, color, -1)
        cv2.putText(
            frame, label, (cx - 15, cy - r - 8),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2,
        )
        d_text = f"d={it.get('d_mm', 0):.1f}mm"
        cv2.putText(
            frame, d_text, (cx - 22, cy + r + 16),
            cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1,
        )

    parts = []
    for lbl in ("M8", "M10", "M12"):
        n = counts.get(lbl, 0)
        if n > 0:
            parts.append(f"{lbl}: {n}")
    summary = "  |  ".join(parts) + f"  |  Celkem: {counts.get('celkem', 0)}"

    (tw, th), _ = cv2.getTextSize(summary, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
    cv2.rectangle(frame, (5, 5), (tw + 15, th + 15), (0, 0, 0), cv2.FILLED)
    cv2.putText(
        frame, summary, (10, th + 10),
        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2,
    )


def _camera_worker() -> None:
    """Hlavní smyčka kamery: grab → detekce → aktualizace sdíleného bufferu."""
    global _camera_frame, _camera_error_frame, _detect_result, _count_result, _camera_fps

    camera = None
    fps_counter = 0
    fps_timer = time()

    try:
        from pypylon import pylon

        factory = pylon.TlFactory.GetInstance()
        devices = factory.EnumerateDevices()
        usb_dev = next((d for d in devices if d.GetDeviceClass() == "BaslerUsb"), None)
        if not usb_dev:
            raise RuntimeError("USB kamera nenalezena")

        camera = pylon.InstantCamera(factory.CreateDevice(usb_dev))
        camera.Open()
        try:
            camera.AcquisitionFrameRateEnable.SetValue(False)
        except Exception:
            pass
        camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)

        converter = pylon.ImageFormatConverter()
        converter.OutputPixelFormat = pylon.PixelType_BGR8packed
        converter.OutputBitAlignment = pylon.OutputBitAlignment_MsbAligned

        while camera.IsGrabbing():
            grab_result = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
            if grab_result.GrabSucceeded():
                image = converter.Convert(grab_result).GetArray()
                preview = cv2.resize(image, (0, 0), fx=0.25, fy=0.25)
                gray = cv2.cvtColor(preview, cv2.COLOR_BGR2GRAY)

                mode = get_mode()

                if mode == MODE_SORTING:
                    _process_sorting(gray)
                elif mode == MODE_COUNTING:
                    _process_counting(gray, preview)

                fps_counter += 1
                now_fps = time()
                if now_fps - fps_timer >= 1.0:
                    with _camera_fps_lock:
                        _camera_fps = fps_counter / (now_fps - fps_timer)
                    fps_counter = 0
                    fps_timer = now_fps

                _, jpeg = cv2.imencode(".jpg", preview)
                with _camera_frame_lock:
                    _camera_frame = jpeg.tobytes()

            grab_result.Release()

    except Exception as e:
        print(f"Chyba kamery: {e}")
        fb = _fallback_frame()
        with _camera_frame_lock:
            _camera_frame = fb
            _camera_error_frame = fb
        while True:
            sleep(1)
    finally:
        if camera:
            camera.StopGrabbing()
            camera.Close()


def _process_sorting(gray: np.ndarray) -> None:
    """Třídící režim: detekce jedné matky + centroid tracking + medián."""
    global _detect_result

    obj = detect_single(gray, px_per_mm=px_per_mm)

    if obj is None:
        detections = []
        result = DETECT_NIC
    else:
        detections = [{
            "cx": obj.cx,
            "cy": obj.cy,
            "diameter_mm": obj.diameter_mm,
            "label": obj.label,
        }]
        result = obj.label

    with _detect_lock:
        _detect_result = result

    newly_confirmed = tracker.update(detections)
    for item in newly_confirmed:
        add_to_queue(item["type"], item["detect_time"])


def _process_counting(gray: np.ndarray, preview: np.ndarray) -> None:
    """Počítací režim: detekce + centroid tracking + counting line."""
    global _count_result

    h, w = gray.shape
    if counting_tracker.count_line_y is None:
        counting_tracker.set_count_line(h / 2)

    objects = detect_all(gray, px_per_mm=px_per_mm)

    detections = []
    items = []
    for o in objects:
        detections.append({
            "cx": o.cx, "cy": o.cy,
            "diameter_mm": o.diameter_mm,
            "label": o.label,
        })
        items.append({
            "cx": o.cx, "cy": o.cy,
            "r": int(o.radius),
            "d": int(o.diameter_px),
            "d_mm": o.diameter_mm,
            "label": o.label,
        })

    counting_tracker.update(detections)
    counts = counting_tracker.get_counts()

    result = {
        "M8": counts["M8"],
        "M10": counts["M10"],
        "M12": counts["M12"],
        "celkem": counts["celkem"],
        "items": items,
    }

    with _count_lock:
        _count_result = result

    _draw_counting_overlay(preview, result)
    _draw_counting_line(preview, counting_tracker)


def _draw_counting_line(frame: np.ndarray, ct: CountingTracker) -> None:
    """Vykreslí counting line (vodorovnou) a ID sledovaných objektů."""
    h, w = frame.shape[:2]
    line_y = ct.count_line_y
    if line_y is not None:
        y = int(line_y)
        cv2.line(frame, (0, y), (w, y), (0, 0, 255), 2)
        cv2.putText(
            frame, "COUNT", (5, y - 6),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1,
        )

    for obj in ct.get_tracked_objects():
        cx, cy = obj["cx"], obj["cy"]
        oid = obj["id"]
        color = (0, 255, 0) if obj["counted"] else (255, 255, 255)
        cv2.putText(
            frame, f"#{oid}", (cx + 8, cy - 4),
            cv2.FONT_HERSHEY_SIMPLEX, 0.35, color, 1,
        )


def reset_counting() -> None:
    """Resetuje počítadla counting trackeru."""
    counting_tracker.reset()
    with _count_lock:
        global _count_result
        _count_result = {"M8": 0, "M10": 0, "M12": 0, "celkem": 0, "items": []}


def ensure_camera_thread() -> None:
    """Spustí vlákno kamery při prvním požadavku."""
    global _camera_thread, _camera_thread_started
    if not _camera_thread_started:
        _camera_thread_started = True
        _camera_thread = threading.Thread(target=_camera_worker, daemon=True)
        _camera_thread.start()
        sleep(1)


def generate_camera_frames():
    """Generátor MJPEG snímků – všichni klienti čtou sdílený buffer."""
    ensure_camera_thread()
    while True:
        with _camera_frame_lock:
            frame = _camera_frame or _camera_error_frame or _fallback_frame()
        yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        sleep(0.01)
