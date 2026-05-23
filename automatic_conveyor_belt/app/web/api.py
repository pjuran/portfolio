"""Flask webové rozhraní a API endpointy.

Odděleno od business logiky – pouze HTTP vrstva.
"""

import os
import threading

from flask import Flask, Response, jsonify, render_template, request

from app.camera.camera_worker import (
    MODE_COUNTING,
    MODE_SORTING,
    generate_camera_frames,
    get_counts,
    get_detection,
    get_fps,
    get_mode,
    reset_counting,
    set_mode,
)
from app.hardware import motor_control, serial_comm
from app.logic.sorting_queue import get_action, get_queue_snapshot, get_stats, reset_stats, servo_worker

_template_dir = os.path.join(os.path.dirname(__file__), "templates")
app = Flask(__name__, template_folder=_template_dir)


def _init_hardware() -> None:
    """Inicializuje sériové spojení s Arduino DUE."""
    port = os.environ.get("ARDUINO_PORT", "/dev/ttyACM0")
    baudrate = int(os.environ.get("ARDUINO_BAUD", "115200"))

    ok = serial_comm.init(port=port, baudrate=baudrate)
    if ok:
        serial_comm.on_response(_on_arduino_response)
    else:
        print("⚠️ Aplikace běží bez Arduino – hardware nebude fungovat")


def _on_arduino_response(line: str) -> None:
    """Zpracuje odpovědi z Arduina (logování)."""
    print(f"Arduino: {line}")


def _start_servo_worker() -> None:
    """Spustí servo worker vlákno."""
    t = threading.Thread(target=servo_worker, args=(get_mode,), daemon=True)
    t.start()


@app.route("/")
def index():
    return render_template("index.html", current_mode=get_mode())


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_camera_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/switch_mode", methods=["POST"])
def switch_mode_route():
    data = request.get_json(silent=True) or {}
    new_mode = data.get("mode", MODE_SORTING)
    if new_mode not in (MODE_SORTING, MODE_COUNTING):
        return jsonify(error="Neznámý režim"), 400
    set_mode(new_mode)
    return jsonify(mode=new_mode)


@app.route("/detection_status")
def detection_status():
    mode = get_mode()
    fps = get_fps()

    if mode == MODE_SORTING:
        return jsonify(
            mode=mode,
            detection=get_detection(),
            action=get_action(),
            queue=get_queue_snapshot(),
            stats=get_stats(),
            fps=fps,
            arduino=serial_comm.is_connected(),
        )
    else:
        cr = get_counts()
        items_simple = [{"label": i["label"], "d": i["d"]} for i in cr.get("items", [])]
        return jsonify(
            mode=mode,
            M8=cr["M8"],
            M10=cr["M10"],
            M12=cr["M12"],
            celkem=cr["celkem"],
            items=items_simple,
            fps=fps,
            arduino=serial_comm.is_connected(),
        )


@app.route("/reset_stats", methods=["POST"])
def reset_stats_route():
    reset_stats()
    return jsonify(ok=True)


@app.route("/reset_counting", methods=["POST"])
def reset_counting_route():
    reset_counting()
    return jsonify(ok=True)


@app.route("/spustit", methods=["POST"])
def spustit():
    if motor_control.start():
        zprava = "✅ Spuštěno."
    elif motor_control.is_running():
        zprava = "⚠️ Už to běží."
    elif not serial_comm.is_connected():
        zprava = "⚠️ Arduino není připojeno."
    else:
        zprava = "⚠️ Motor se nepodařilo spustit."
    return render_template("index.html", zprava_z_pythonu=zprava, current_mode=get_mode())


@app.route("/zastavit", methods=["POST"])
def zastavit():
    if motor_control.stop():
        zprava = "🛑 Zastaveno."
    else:
        zprava = "ℹ️ Neběží."
    return render_template("index.html", zprava_z_pythonu=zprava, current_mode=get_mode())


@app.route("/motor_speed", methods=["POST"])
def motor_speed():
    """Nastaví rychlost krokového motoru (Hz)."""
    data = request.get_json(silent=True) or {}
    hz = data.get("hz")
    if hz is None or not isinstance(hz, (int, float)) or hz <= 0:
        return jsonify(error="Neplatná rychlost"), 400
    motor_control.set_speed(int(hz))
    return jsonify(ok=True, hz=int(hz))


def create_app() -> Flask:
    """Tovární funkce: inicializuje Arduino a spustí background vlákna."""
    _init_hardware()
    _start_servo_worker()
    return app
