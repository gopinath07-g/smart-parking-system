"""
Smart Parking System - Python side (runs on laptop)
Flow: get photo (webcam / phone camera / image file / ESP32-CAM)
      -> find number plate (OpenCV) -> read text (OCR)
      -> log ENTRY / EXIT -> update free slots -> tell ESP32 (optional)
"""
import csv
import time
from datetime import datetime

import cv2
import numpy as np
import pytesseract
import requests

# ---------- 1. Settings (change these) ----------
# SOURCE can be:
#   "webcam"                             -> laptop camera
#   "http://PHONE_IP:8080/shot.jpg"      -> phone camera (IP Webcam app)
#   "http://ESP32CAM_IP/capture"         -> ESP32-CAM (if you get one later)
#   "plate.jpg"                          -> a saved photo, good for first test
SOURCE = "plate.jpg"
SERIAL_PORT = None        # example: "COM5" to send commands to your ESP32
TOTAL_SLOTS = 5           # parking capacity
LOG_FILE = "parking_log.csv"
# Windows only: uncomment and set your Tesseract path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

inside = {}   # plates currently parked: {"TN01AB1234": entry_time}
cap = None    # webcam handle
ser = None    # serial handle to ESP32


# ---------- 2. Get one image from the chosen source ----------
def get_frame():
    global cap
    if SOURCE == "webcam":
        if cap is None:
            cap = cv2.VideoCapture(0)
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Webcam not available")
        return frame
    if SOURCE.startswith("http"):
        r = requests.get(SOURCE, timeout=5)               # ask camera for photo
        arr = np.frombuffer(r.content, np.uint8)          # bytes -> numpy array
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)        # array -> image
    img = cv2.imread(SOURCE)                              # local image file
    if img is None:
        raise RuntimeError(f"Cannot open image file: {SOURCE}")
    return img


# ---------- 3. Find the number plate in the image ----------
def find_plate(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)         # colour -> grey
    gray = cv2.bilateralFilter(gray, 11, 17, 17)         # remove noise, keep edges
    edges = cv2.Canny(gray, 30, 200)                     # detect edges
    cnts, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:10]   # 10 biggest shapes
    for c in cnts:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.018 * peri, True)  # simplify shape
        if len(approx) == 4:                              # plate = 4 corners
            x, y, w, h = cv2.boundingRect(approx)
            if 2 < w / float(h) < 6:                      # plate is wide, not square
                return gray[y:y + h, x:x + w]             # crop the plate
    return None


# ---------- 4. Read the text on the plate ----------
def read_plate(plate_img):
    plate_img = cv2.resize(plate_img, None, fx=2, fy=2)   # enlarge for OCR
    _, th = cv2.threshold(plate_img, 0, 255,
                          cv2.THRESH_BINARY + cv2.THRESH_OTSU)  # black & white
    text = pytesseract.image_to_string(
        th,
        config="--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
    return "".join(ch for ch in text if ch.isalnum()).upper()   # clean text


# ---------- 5. Save to log file ----------
def log_event(plate, event):
    with open(LOG_FILE, "a", newline="") as f:
        csv.writer(f).writerow(
            [datetime.now().strftime("%Y-%m-%d %H:%M:%S"), plate, event])


# ---------- 6. Send a command to the ESP32 (O=open, C=close, F=full) ----------
def send_to_esp32(cmd):
    if ser is not None:
        ser.write(cmd.encode())


# ---------- 7. Entry / Exit decision ----------
def handle_plate(plate):
    if plate in inside:                                   # already inside -> EXIT
        del inside[plate]
        log_event(plate, "EXIT")
        send_to_esp32("C")
        print(f"EXIT  : {plate} | Free slots: {TOTAL_SLOTS - len(inside)}")
    elif len(inside) < TOTAL_SLOTS:                       # space available -> ENTRY
        inside[plate] = time.time()
        log_event(plate, "ENTRY")
        send_to_esp32("O")
        print(f"ENTRY : {plate} | Free slots: {TOTAL_SLOTS - len(inside)}")
    else:
        send_to_esp32("F")
        print(f"FULL  : {plate} denied, parking is full")


# ---------- 8. Main loop ----------
def main():
    global ser
    if SERIAL_PORT:
        import serial                                     # pip install pyserial
        ser = serial.Serial(SERIAL_PORT, 115200, timeout=1)
        time.sleep(2)                                     # ESP32 resets on connect
    print("Smart Parking started. Press 'q' on the window to quit.")
    last = ""
    while True:
        try:
            img = get_frame()
        except Exception as e:
            print("Camera error:", e)
            time.sleep(2)
            continue

        plate_img = find_plate(img)
        if plate_img is not None:
            plate = read_plate(plate_img)
            if len(plate) >= 6 and plate != last:         # ignore junk and repeats
                handle_plate(plate)
                last = plate

        cv2.imshow("Smart Parking", img)
        if cv2.waitKey(2000) & 0xFF == ord("q"):         # check every 2 seconds
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
