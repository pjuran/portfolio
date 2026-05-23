"""Ovládání krokového motoru dopravníkového pásu přes Arduino DUE.

Arduino generuje přesné STEP pulzy pomocí hardwarového timeru –
bez jitteru způsobeného Pythonovým sleep().

Stepper STEP  → Arduino D5
Stepper DIR   → Arduino D6
Stepper ENABLE→ Arduino D7
"""

import threading

from app.hardware import serial_comm

bezi_motor = False
_motor_lock = threading.Lock()


def init_motor() -> bool:
    """Ověří dostupnost Arduina pro řízení motoru."""
    return serial_comm.is_connected()


def start() -> bool:
    """Spustí dopravníkový pás (Arduino začne generovat STEP pulzy)."""
    global bezi_motor
    with _motor_lock:
        if bezi_motor:
            return False
        if not serial_comm.is_connected():
            return False
        ok = serial_comm.send("START")
        if ok:
            bezi_motor = True
            print("--- Pás spuštěn (Arduino) ---")
        return ok


def stop() -> bool:
    """Zastaví dopravníkový pás."""
    global bezi_motor
    with _motor_lock:
        if not bezi_motor:
            return False
        ok = serial_comm.send("STOP")
        if ok:
            bezi_motor = False
            print("--- Pás zastaven (Arduino) ---")
        return ok


def set_speed(hz: int) -> bool:
    """Nastaví frekvenci kroků motoru v Hz."""
    return serial_comm.send(f"SPEED {hz}")


def is_running() -> bool:
    return bezi_motor
