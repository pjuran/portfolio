"""Ovládání serv přes Arduino DUE (USB Serial).

Příkazy se posílají do Arduina, které řídí serva v reálném čase.
Arduino automaticky resetuje serva po dokončení třídění.

Servo 1 (Arduino D9)  – klapka doprava (M8)
Servo 2 (Arduino D10) – klapka doleva  (M10)
Obě otevřená → rovně (M12)
"""

from app.hardware import serial_comm

S1_CLOSED, S1_OPEN = 50, 135
S2_CLOSED, S2_OPEN = 110, 30


def init_servos() -> bool:
    """Ověří dostupnost Arduina pro ovládání serv."""
    return serial_comm.is_connected()


def sort_nut(label: str) -> bool:
    """Odešle příkaz pro třídění matky daného typu.

    Arduino aktivuje serva a po uplynutí doby je automaticky resetuje.
    """
    return serial_comm.send(f"SORT {label}")


def reset_servos() -> bool:
    """Resetuje serva do výchozí polohy (rovně)."""
    return serial_comm.send("RESET")


def set_servos(s1_state: int, s2_state: int) -> None:
    """Zpětně kompatibilní rozhraní pro sorting_queue.

    Překládá (s1, s2) stavy na sériové příkazy.
    """
    if s1_state == 0 and s2_state == 1:
        serial_comm.send("SORT M8")
    elif s1_state == 1 and s2_state == 0:
        serial_comm.send("SORT M10")
    else:
        serial_comm.send("RESET")


def is_available() -> bool:
    return serial_comm.is_connected()
