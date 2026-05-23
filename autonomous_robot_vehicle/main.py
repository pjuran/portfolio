import socket
import cv2
import numpy as np
import threading

# Nastavení sítě
ROBOT_IP = "192.168.4.1"  
UDP_PORT = 1234
CAM_IP = "192.168.4.10"    
TCP_PORT = 8888

# Globální proměnné pro data
latest_frame = None
telemetry = {"U": "N/A", "L": "N/A", "Ax": "N/A", "Ay": "N/A", "Az": "N/A", "T": "N/A", "Gx": "N/A", "Gy": "N/A", "Gz": "N/A", "IR": "00000"}
last_L = 0
last_R = 0
running = True
robot_mode = "MANUAL"  
auto_running = False    
active_cmd = ""        


# PARAMETRY PRO AUTONOMNÍ ŘÍZENÍ A PID

Kp = 35.0  # Proporcionální zisk (síla zatočení)
Kd = 15.0  # Derivační zisk (tlumení kmitání)
base_speed = 150 # Základní rychlost vpřed (0 - 255)
last_line_error = 0.0

udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp_sock.settimeout(0.02)
udp_sock.sendto(b"L:0,R:0", (ROBOT_IP, UDP_PORT))

# ARUCO DETEKCE
try:
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    aruco_params = cv2.aruco.DetectorParameters()
    aruco_detector = cv2.aruco.ArucoDetector(aruco_dict, aruco_params)
    is_new_cv2 = True
except AttributeError:
    aruco_dict = cv2.aruco.Dictionary_get(cv2.aruco.DICT_4X4_50)
    aruco_params = cv2.aruco.DetectorParameters_create()
    is_new_cv2 = False


# VLÁKNO: Příjem TCP Videa z ESP32-CAM

def recvall(sock, count):
    buf = b''
    while count:
        try:
            newbuf = sock.recv(count)
            if not newbuf: return None
            buf += newbuf
            count -= len(newbuf)
        except Exception:
            return None
    return buf

def camera_thread_func():
    global latest_frame, running
    print(f"[KAMERA] Připojuji se k {CAM_IP}:{TCP_PORT}...")
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5.0)
        s.connect((CAM_IP, TCP_PORT))
        s.settimeout(None)
        print("[KAMERA] Úspěšně připojeno k videostreamu!")
        while running:
            length_bytes = recvall(s, 4)
            if not length_bytes: break
            img_len = int.from_bytes(length_bytes, byteorder='little')
            jpg_data = recvall(s, img_len)
            if not jpg_data: break
            np_arr = np.frombuffer(jpg_data, np.uint8)
            img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            if img is not None:
                latest_frame = img
    except Exception as e:
        pass
    finally:
        try: s.close()
        except: pass

cam_thread = threading.Thread(target=camera_thread_func, daemon=True)
cam_thread.start()

# FUNKCE: Odesílání povelů pro motory

def send_motors(left: int, right: int):
    global last_L, last_R
    left = max(-255, min(255, int(left)))
    right = max(-255, min(255, int(right)))
   
    # Odešleme vždy, pokud se mění hodnota, nebo běžíme v automatu, abychom neztratili plynulost
    if left != last_L or right != last_R or auto_running:
        msg = f"L:{left},R:{right}".encode()
        try:
            udp_sock.sendto(msg, (ROBOT_IP, UDP_PORT))
            last_L = left
            last_R = right
        except Exception:
            pass

# AUTONOMNÍ MOZEK ROBOTA (PID Regulátor)

def autonomous_step():
    global last_line_error
   
    ir_data = telemetry.get("IR", "00000")
   
    active_sensors = 0
    s_vals = [0, 0, 0, 0, 0]
   
    # Ošetření délky pro jistotu
    if len(ir_data) == 5:
        for i in range(5):
            s_vals[i] = int(ir_data[i])
            active_sensors += s_vals[i]

    # FÁZE 1 (Nevidíme čáru -> Stáčíme se k hranolu)
    if active_sensors == 0:
        if last_line_error == 0.0:
            # Jízda vpřed s lehkým stáčením k pravé hraně
            send_motors(180, 150)
        else:
            # Vypadli jsme z čáry. Extrémní záchrana! Točíme tam, kde byla naposled
            if last_line_error > 0:
                send_motors(150, -150) # Toč prudce doprava
            else:
                send_motors(-150, 150) # Toč prudce doleva
        return

    # FÁZE 2 (Vidíme čáru -> PID Sledování)
    # Vážený průměr senzorů. Výsledek je číslo -2.0 až +2.0 (0.0 = střed čáry)
    error = (s_vals[0]*-2.0 + s_vals[1]*-1.0 + s_vals[2]*0.0 + s_vals[3]*1.0 + s_vals[4]*2.0) / active_sensors
   
    # Výpočet PD regulátoru
    P = Kp * error
    D = Kd * (error - last_line_error)
    correction = P + D
   
    # Motorům přičteme/odečteme korekci
    left_motor = int(base_speed + correction)
    right_motor = int(base_speed - correction)
   
    last_line_error = error
   
    send_motors(left_motor, right_motor)

# POMOCNÉ FUNKCE GUI

def draw_key(img, text, x, y, is_active, is_disabled):
    if is_disabled: bg_color, text_color = (40, 40, 40), (100, 100, 100)
    elif is_active: bg_color, text_color = (0, 200, 0), (0, 0, 0)
    else: bg_color, text_color = (100, 100, 100), (255, 255, 255)
    cv2.rectangle(img, (x, y), (x+40, y+40), bg_color, -1)
    cv2.rectangle(img, (x, y), (x+40, y+40), (200, 200, 200), 1)
    cv2.putText(img, text, (x+12, y+28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, text_color, 2)

# HLAVNÍ VLÁKNO: GUI a Telemetrie

print("Robot Mission Control spuštěno!")

while True:
    active_cmd = ""
    key = cv2.waitKey(20) & 0xFF
   
    if key == ord('q') or key == 27: break
    elif key == ord('m'):
        robot_mode = "AUTO" if robot_mode == "MANUAL" else "MANUAL"
        auto_running = False
        send_motors(0, 0)
    elif key == ord(' '):
        auto_running = False
        send_motors(0, 0)

    if robot_mode == "MANUAL":
        if key == ord('w'):
            send_motors(-255, -255); active_cmd = "W"
        elif key == ord('s'):
            send_motors(255, 255); active_cmd = "S"
        elif key == ord('a'):
            send_motors(-255, 255); active_cmd = "A"
        elif key == ord('d'):
            send_motors(255, -255); active_cmd = "D"
        else:
            send_motors(0, 0)
           
    elif robot_mode == "AUTO":
        if key == ord('r'):
            auto_running = True
           
        if auto_running:
            autonomous_step()

    # Příjem UDP Telemetrie 
    try:
        data, addr = udp_sock.recvfrom(1024)
        msg = data.decode('utf-8').strip()
        if msg.startswith("S:"):
            parts = msg[2:].split(',')
            for part in parts:
                if part.startswith("U"): telemetry["U"] = part[1:]
                elif part.startswith("L"): telemetry["L"] = part[1:]
                elif part.startswith("Ax"): telemetry["Ax"] = part[2:]
                elif part.startswith("Ay"): telemetry["Ay"] = part[2:]
                elif part.startswith("Az"): telemetry["Az"] = part[2:]
                elif part.startswith("T"): telemetry["T"] = part[1:]
                elif part.startswith("Gx"): telemetry["Gx"] = part[2:]
                elif part.startswith("Gy"): telemetry["Gy"] = part[2:]
                elif part.startswith("Gz"): telemetry["Gz"] = part[2:]
                elif part.startswith("IR"): telemetry["IR"] = part[3:]
    except Exception:
        pass

    # Vykreslení Dashboardu 
    dashboard = np.zeros((480, 1000, 3), dtype=np.uint8)
    cv2.line(dashboard, (640, 0), (640, 480), (100, 100, 100), 2)
    detected_ids_list = []

    if latest_frame is not None:
        video_resized = cv2.resize(latest_frame, (640, 480))
        if is_new_cv2:
            corners, ids, rejected = aruco_detector.detectMarkers(video_resized)
        else:
            corners, ids, rejected = cv2.aruco.detectMarkers(video_resized, aruco_dict, parameters=aruco_params)

        if ids is not None:
            cv2.aruco.drawDetectedMarkers(video_resized, corners, ids)
            detected_ids_list = ids.flatten().tolist()

        dashboard[0:480, 0:640] = video_resized
    else:
        cv2.putText(dashboard, "Cekam na video...", (180, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

    x_pos = 660

    # HLAVIČKA A UI
    cv2.putText(dashboard, "--- HLAVNI REZIM ---", (x_pos, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    if robot_mode == "MANUAL":
        cv2.putText(dashboard, "[M] MANUAL", (x_pos, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
    else:
        cv2.putText(dashboard, "[M] AUTO (PC PID)", (x_pos, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 100, 0), 2)

    is_auto = (robot_mode == "AUTO")
    draw_key(dashboard, "W", x_pos + 50, 90, active_cmd == "W", is_auto)
    draw_key(dashboard, "A", x_pos, 135, active_cmd == "A", is_auto)
    draw_key(dashboard, "S", x_pos + 50, 135, active_cmd == "S", is_auto)
    draw_key(dashboard, "D", x_pos + 100, 135, active_cmd == "D", is_auto)

    if is_auto:
        status_color = (0, 255, 0) if auto_running else (0, 0, 255)
        status_text = "BEZI..." if auto_running else "CEKA NA START"
        cv2.rectangle(dashboard, (x_pos+160, 90), (x_pos+320, 175), (40,40,40), -1)
        cv2.putText(dashboard, "[R] START", (x_pos+175, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
        cv2.putText(dashboard, status_text, (x_pos+175, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2)

# SENZORY A ARUCO
    cv2.putText(dashboard, "--- SENZORY ---", (x_pos, 195), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
   
    ir_val = telemetry.get("IR", "00000")
    ir_display = " | ".join(list(ir_val))
    cv2.putText(dashboard, f"IR Cara: [{ir_display}]", (x_pos, 225), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
   
    cv2.putText(dashboard, f"Ultrazvuk: {telemetry['U']} cm", (x_pos, 255), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
    cv2.putText(dashboard, f"Laser: {telemetry['L']} mm", (x_pos, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 1)
   
    # MPU-6050
    cv2.putText(dashboard, f"Gy: {telemetry['Gx']}, {telemetry['Gy']}, {telemetry['Gz']}", (x_pos, 305), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 200, 0), 1)
    cv2.putText(dashboard, f"Ac: {telemetry['Ax']}, {telemetry['Ay']}, {telemetry['Az']}", (x_pos, 325), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1)
   
    # POCITACOVE VIDENI
    cv2.putText(dashboard, "--- POCITACOVE VIDENI ---", (x_pos, 365), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    if detected_ids_list:
        id_text = ", ".join([str(i) for i in detected_ids_list])
        cv2.putText(dashboard, f"ArUco: [{id_text}]", (x_pos, 395), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    else:
        cv2.putText(dashboard, "ArUco: Zadne", (x_pos, 395), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 1)

    cv2.putText(dashboard, "--- NAPOVEDA ---", (x_pos, 440), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(dashboard, "[M] Prepnout Rezim | [MEZERNIK] Stop", (x_pos, 465), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1)

    cv2.imshow("Robot Dashboard", dashboard)

running = False
send_motors(0, 0)
udp_sock.close()
cv2.destroyAllWindows()
print("Program ukoncen.")