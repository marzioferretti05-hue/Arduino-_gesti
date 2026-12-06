# Arduino-_gesti
progetto arduino:
# Gesture Workspace Controller (Arduino + Computer Vision)

Controller fisico da scrivania che unisce **Arduino Uno** e **Computer Vision (Python + MediaPipe)** per avviare ambienti di lavoro e applicazioni sul PC tramite gesti della mano.

Invece di mantenere la webcam costantemente attiva, il sistema utilizza un sensore capacitivo collegato ad Arduino come trigger fisico di attivazione (riducendo il consumo di CPU e garantendo la privacy) e fornisce feedback visivo in tempo reale tramite LED di stato e un display OLED.

---

## Architettura del Sistema

1. **Trigger Hardware (Arduino $\rightarrow$ PC):** Toccando il sensore capacitivo TTP223B, Arduino invia il segnale `TRIGGER` al PC tramite porta seriale USB (`115200 baud`).
2. **Riconoscimento Gesti (PC):** Lo script Python attiva la webcam per 6 secondi e traccia i 21 punti chiave della mano tramite **MediaPipe HandLandmarker**. Per evitare falsi positivi, il gesto deve essere mantenuto per almeno `1.2s`.
3. **Automazione & Feedback (PC $\rightarrow$ Arduino):** Una volta confermato il gesto, Python avvia i programmi/siti associati e invia ad Arduino il codice del profilo attivato (`1`, `2`, `3`), aggiornando lo schermo OLED e i LED di stato.

---

## Hardware e Collegamenti (Pinout)

* **Scheda:** Arduino Uno R3 (ATmega328P / CH340)[cite: 1]
* **Sensore Touch (TTP223B):**
  * `VCC` $\rightarrow$ `5V`
  * `GND` $\rightarrow$ `GND`
  * `I/O` $\rightarrow$ Pin Digitale `2`
* **LED di Stato:**
  * **LED Rosso** (Webcam attiva / in ascolto) $\rightarrow$ Pin Digitale `8` (con resistenza da $1\text{k}\Omega$)
  * **LED Verde** (Gesto confermato) $\rightarrow$ Pin Digitale `9` (con resistenza da $1\text{k}\Omega$)
* **Display OLED 0.96" I2C (SSD1306):**
  * `VCC` $\rightarrow$ `5V`
  * `GND` $\rightarrow$ `GND`
  * `SDA` $\rightarrow$ Pin Analogico `A4`
  * `SCL` $\rightarrow$ Pin Analogico `A5`

---

## Gesti e Profili Configurati

| Gesto | Configurazione Dita | Profilo | Azioni Eseguite |
| :--- | :--- | :--- | :--- |
| **Mano Aperta ("Ciao")** | 5 dita alzate | **Dev Mode** | Apre Google nel browser e avvia Visual Studio Code |
| **Segno "V"** | Indice e medio alzati | **Music Mode** | Apre YouTube Music |
| **Pugno Chiuso** | 0 dita alzate | **Terminal** | Avvia Windows Terminal (`wt`) |

---

## Installazione e Avvio

### 1. Firmware Arduino
1. Aprire `controller.ino` con **Arduino IDE**.
2. Installare dal Library Manager le librerie `Adafruit SSD1306` e `Adafruit GFX Library`.
3. Selezionare la scheda **Arduino Uno** e la porta `COM` corrispondente, quindi eseguire l'**Upload** (chiudere l'IDE al termine per liberare la porta seriale).

### 2. Client Python (PC)
1. Installare le dipendenze richieste (Python 3.12):
   ```bash
   pip install opencv-python mediapipe pyserial


   Avviare lo script:

Bash
python gesture_launcher.py
