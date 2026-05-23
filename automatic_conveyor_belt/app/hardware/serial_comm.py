"""Sériová komunikace s Arduino DUE přes USB.

Arduino přijímá textové příkazy zakončené '\\n' a odpovídá stejným způsobem.
Protokol:
    RPi → Arduino:   SORT M8 | SORT M10 | SORT M12 | RESET | START | STOP | SPEED <hz> | STATUS
    Arduino → RPi:   OK <cmd> | DONE <type> | STATUS ... | ERROR ...
"""

import threading
from time import sleep, time


class ArduinoSerial:
    """Sériové spojení s Arduino DUE s auto-reconnectem a heartbeat monitoringem."""

    RECONNECT_DELAY = 2.0
    RECONNECT_MAX_ATTEMPTS = 5
    HEARTBEAT_INTERVAL = 5.0
    HEARTBEAT_TIMEOUT = 3.0
    HEARTBEAT_MAX_FAILS = 3

    def __init__(self, port: str = "/dev/ttyACM0", baudrate: int = 115200, timeout: float = 1.0):
        self._port = port
        self._baudrate = baudrate
        self._timeout = timeout
        self._ser = None
        self._lock = threading.Lock()
        self._connected = False
        self._reader_thread: threading.Thread | None = None
        self._heartbeat_thread: threading.Thread | None = None
        self._callbacks: list = []
        self._reconnect_lock = threading.Lock()
        self._heartbeat_event = threading.Event()
        self._stop_event = threading.Event()

    def connect(self) -> bool:
        """Naváže spojení s Arduinem. Čeká na READY handshake."""
        try:
            import serial as pyserial
            self._ser = pyserial.Serial(self._port, self._baudrate, timeout=self._timeout)

            if not self._wait_for_ready(timeout=5.0):
                print(f"⚠️ Arduino READY timeout na {self._port} (pokračuji)")

            self._connected = True
            self._stop_event.clear()

            self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
            self._reader_thread.start()
            self._heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
            self._heartbeat_thread.start()

            print(f"Arduino připojeno na {self._port} @ {self._baudrate}")
            return True
        except Exception as e:
            print(f"⚠️ Arduino nedostupné ({self._port}): {e}")
            return False

    def _wait_for_ready(self, timeout: float = 5.0) -> bool:
        """Čeká na READY zprávu od Arduina po připojení."""
        deadline = time() + timeout
        buf = b""
        while time() < deadline:
            try:
                if self._ser and self._ser.in_waiting:
                    buf += self._ser.read(self._ser.in_waiting)
                    if b"READY" in buf:
                        return True
            except Exception:
                return False
            sleep(0.05)
        return False

    def reconnect(self) -> bool:
        """Pokusí se znovu navázat spojení s Arduinem."""
        if not self._reconnect_lock.acquire(blocking=False):
            with self._reconnect_lock:
                return self._connected

        try:
            print("🔄 Reconnect k Arduinu...")
            self._connected = False

            with self._lock:
                if self._ser:
                    try:
                        self._ser.close()
                    except Exception:
                        pass
                    self._ser = None

            for attempt in range(1, self.RECONNECT_MAX_ATTEMPTS + 1):
                if self._stop_event.is_set():
                    return False
                sleep(self.RECONNECT_DELAY)
                print(f"  Pokus {attempt}/{self.RECONNECT_MAX_ATTEMPTS}...")
                try:
                    import serial as pyserial
                    ser = pyserial.Serial(self._port, self._baudrate, timeout=self._timeout)
                    with self._lock:
                        self._ser = ser
                    if not self._wait_for_ready(timeout=5.0):
                        print(f"  ⚠️ READY timeout (pokus {attempt})")
                    self._connected = True
                    print(f"  ✅ Reconnect OK (pokus {attempt})")
                    return True
                except Exception as e:
                    print(f"  ❌ Pokus {attempt} selhal: {e}")
                    with self._lock:
                        if self._ser:
                            try:
                                self._ser.close()
                            except Exception:
                                pass
                            self._ser = None

            print("❌ Reconnect selhal – Arduino nedostupné")
            return False
        finally:
            self._reconnect_lock.release()

    def send(self, command: str) -> bool:
        """Odešle příkaz do Arduina (přidá \\n). Při selhání zkusí reconnect."""
        for _ in range(2):
            if not self._connected or self._ser is None:
                if not self.reconnect():
                    return False
                continue
            with self._lock:
                try:
                    self._ser.write(f"{command}\n".encode())
                    return True
                except Exception as e:
                    print(f"Chyba sériové komunikace: {e}")
                    self._connected = False
            self.reconnect()
        return False

    def on_response(self, callback) -> None:
        """Zaregistruje callback volaný při přijetí řádku z Arduina."""
        self._callbacks.append(callback)

    def is_connected(self) -> bool:
        return self._connected

    def close(self) -> None:
        self._stop_event.set()
        self._connected = False
        with self._lock:
            if self._ser:
                try:
                    self._ser.close()
                except Exception:
                    pass

    def _reader_loop(self) -> None:
        """Čte odpovědi z Arduina v pozadí a volá registrované callbacky."""
        while not self._stop_event.is_set():
            if not self._connected:
                sleep(0.1)
                continue
            try:
                if self._ser and self._ser.in_waiting:
                    line = self._ser.readline().decode(errors="replace").strip()
                    if line:
                        if line.startswith("STATUS "):
                            self._heartbeat_event.set()
                        for cb in self._callbacks:
                            try:
                                cb(line)
                            except Exception as cb_err:
                                print(f"⚠️ Callback chyba: {cb_err}")
            except Exception as e:
                if self._connected:
                    print(f"⚠️ Reader chyba: {e}")
                    self._connected = False
                    self.reconnect()
            sleep(0.01)

    def _heartbeat_loop(self) -> None:
        """Periodicky posílá STATUS pro ověření, že Arduino odpovídá."""
        consecutive_fails = 0
        while not self._stop_event.is_set():
            self._stop_event.wait(timeout=self.HEARTBEAT_INTERVAL)
            if self._stop_event.is_set():
                break
            if not self._connected:
                consecutive_fails = 0
                continue

            self._heartbeat_event.clear()
            write_ok = False
            with self._lock:
                try:
                    if self._ser:
                        self._ser.write(b"STATUS\n")
                        write_ok = True
                except Exception:
                    self._connected = False

            if not write_ok:
                self.reconnect()
                consecutive_fails = 0
                continue

            if self._heartbeat_event.wait(timeout=self.HEARTBEAT_TIMEOUT):
                consecutive_fails = 0
            else:
                consecutive_fails += 1
                print(f"⚠️ Heartbeat timeout ({consecutive_fails}/{self.HEARTBEAT_MAX_FAILS})")
                if consecutive_fails >= self.HEARTBEAT_MAX_FAILS:
                    print("❌ Arduino neodpovídá – reconnect")
                    self._connected = False
                    self.reconnect()
                    consecutive_fails = 0


_arduino: ArduinoSerial | None = None


def init(port: str = "/dev/ttyACM0", baudrate: int = 115200) -> bool:
    """Inicializuje globální sériové spojení s Arduinem."""
    global _arduino
    _arduino = ArduinoSerial(port, baudrate)
    return _arduino.connect()


def send(command: str) -> bool:
    """Odešle příkaz přes globální spojení."""
    if _arduino is None:
        return False
    return _arduino.send(command)


def on_response(callback) -> None:
    """Zaregistruje callback na globální spojení."""
    if _arduino is not None:
        _arduino.on_response(callback)


def is_connected() -> bool:
    if _arduino is None:
        return False
    return _arduino.is_connected()


def get_instance() -> ArduinoSerial | None:
    return _arduino
