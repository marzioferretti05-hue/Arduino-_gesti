import os
import time
import subprocess
import urllib.request
import webbrowser
import serial
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- CONFIGURAZIONE ---
SERIAL_PORT = 'COM3'
BAUD_RATE = 115200
SCAN_TIMEOUT = 6.0    # Secondi in cui la webcam resta accesa dopo il tocco
HOLD_TIME = 1.2       # Secondi in cui devi mantenere il gesto per confermare

MODEL_PATH = "hand_landmarker.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)
]

def init_detector():
    if not os.path.exists(MODEL_PATH):
        print("Scaricamento modello di riconoscimento mani in corso (solo al primo avvio)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Modello scaricato!")

    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.7,
        min_hand_presence_confidence=0.7,
        min_tracking_confidence=0.7
    )
    return vision.HandLandmarker.create_from_options(options)

def draw_hand_skeleton(frame, lm):
    h, w, _ = frame.shape
    points = [(int(p.x * w), int(p.y * h)) for p in lm]
    for start_idx, end_idx in HAND_CONNECTIONS:
        cv2.line(frame, points[start_idx], points[end_idx], (255, 255, 255), 2)
    for pt in points:
        cv2.circle(frame, pt, 4, (0, 200, 0), -1)

def count_fingers(lm):
    """Restituisce 5 booleani [Pollice, Indice, Medio, Anulare, Mignolo] (True = alzato)."""
    tips = [4, 8, 12, 16, 20]
    pips = [3, 6, 10, 14, 18]

    fingers = []
    # Pollice (controllo orizzontale - per mano destra davanti alla webcam)
    fingers.append(lm[tips[0]].x < lm[pips[0]].x)
    # Altre 4 dita
    for i in range(1, 5):
        fingers.append(lm[tips[i]].y < lm[pips[i]].y)

    return fingers

def classify_gesture(fingers):
    if fingers == [True, True, True, True, True]:
        return "CIAO_MANO_APERTA"
    elif fingers == [False, True, True, False, False]:
        return "DUE_DITA_V"
    elif fingers == [False, False, False, False, False]:
        return "PUGNO"
    return None

def execute_workspace(gesture):
    print(f"[AZIONE] Avvio workspace per: {gesture}")

    if gesture == "CIAO_MANO_APERTA":
        webbrowser.open("https://www.google.com")
        webbrowser.open("https://github.com")
        try:
            subprocess.Popen(["code"], shell=True)
        except Exception as e:
            print(f"Errore avvio VS Code: {e}")

    elif gesture == "DUE_DITA_V":
        webbrowser.open("https://www.google.com/search?q=serie+a&oq=&gs_lcrp=EgZjaHJvbWUqCQgCECMYJxjqAjIJCAAQIxgnGOoCMgkIARAuGCcY6gIyCQgCECMYJxjqAjIPCAMQLhgnGMcBGOoCGNEDMgkIBBAjGCcY6gIyCQgFECMYJxjqAjIJCAYQLhgnGOoCMgkIBxAjGCcY6gLSAQ8xMDg2MTc2OTk0ajBqMTWoAgiwAgE&sourceid=chrome&source=chrome.rb&ie=UTF-8")

    elif gesture == "PUGNO":
        subprocess.Popen(["wt"], shell=True)

def run_camera_session(ser, detector):
    ser.write(b'L')
    cap = cv2.VideoCapture(0)

    start_time = time.time()
    current_gesture = None
    gesture_start_time = 0
    action_triggered = False

    while (time.time() - start_time) < SCAN_TIMEOUT:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        rgb_frame = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        results = detector.detect(mp_image)

        detected = None
        if results.hand_landmarks:
            lm = results.hand_landmarks[0]
            draw_hand_skeleton(frame, lm)
            fingers = count_fingers(lm)
            detected = classify_gesture(fingers)

        if detected is not None:
            if detected == current_gesture:
                elapsed = time.time() - gesture_start_time
                cv2.putText(frame, f"{detected} ({elapsed:.1f}s/{HOLD_TIME}s)", (10, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                if elapsed >= HOLD_TIME:
                    execute_workspace(detected)
                    ser.write(b'S')
                    action_triggered = True
                    break
            else:
                current_gesture = detected
                gesture_start_time = time.time()
        else:
            current_gesture = None
            cv2.putText(frame, "In attesa di un gesto...", (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        cv2.imshow("Gesture Workspace Controller", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()

    if not action_triggered:
        print("[INFO] Timeout: nessun gesto confermato.")
        ser.write(b'T')

def main():
    detector = init_detector()
    print(f"Connessione ad Arduino su {SERIAL_PORT}...")
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    time.sleep(2)
    print("Sistema pronto! Tocca il sensore per attivare la telecamera.")

    try:
        while True:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line == "TRIGGER":
                    print("\n[TRIGGER] Sensore toccato! Avvio scansione webcam...")
                    run_camera_session(ser, detector)
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\nChiusura programma.")
    finally:
        detector.close()
        ser.close()

if __name__ == "__main__":
    main()