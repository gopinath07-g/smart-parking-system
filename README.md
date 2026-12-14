# Smart Parking System using Number Plate Detection

A Python and OpenCV based smart parking prototype that reads vehicle number plates, logs entry and exit, and tracks free parking slots. An ESP32 can be connected over USB serial to show gate-open and parking-full status.

## How it works
1. A camera image is taken (laptop camera, phone camera, or an image file).
2. OpenCV finds the number plate using edge detection and contour analysis.
3. Tesseract OCR reads the plate number.
4. The program records ENTRY or EXIT with a timestamp in `parking_log.csv` and updates the free slot count.
5. (Optional) The ESP32 receives a command over serial and lights an LED: gate open, exit, or parking full.

## Files
- `parking.py`: main Python program
- `esp32_gate.ino`: ESP32 firmware for the LED indicators
- `requirements.txt`: Python libraries

## Setup
1. Install Python libraries: `pip install -r requirements.txt`
2. Install Tesseract OCR and, on Windows, set its path in `parking.py`.
3. Set `SOURCE` in `parking.py` (`plate.jpg`, `webcam`, or a camera URL).
4. Run: `python parking.py`

## Author
Gopinath K, ECE
