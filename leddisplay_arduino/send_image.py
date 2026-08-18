import serial
import time
import sys
from pathlib import Path

# Nstavte spravny COM port a baudrate
COM_PORT = "COM12"  # Zmente podle sve Arduino desky
BAUDRATE = 9600
SCRIPT_DIR = Path(__file__).resolve().parent


def send_image(image_file):
    """Posila obrazova data z binary souboru do Arduina pres Serial"""
    try:
        ser = serial.Serial(COM_PORT, BAUDRATE, timeout=2)
        time.sleep(2)  # Cekej az se Arduino inicializuje

        # Nacti binarni data
        with open(image_file, 'rb') as f:
            data = f.read()

        expected = 30 * 14 * 3
        if len(data) != expected:
            print(f"Warning: unexpected payload size: {len(data)} bytes (expected {expected})")

        print(f"Sending {len(data)} bytes from {image_file}...")

        # Posli data
        ser.write(data)

        # Cekej na potvrzeni
        time.sleep(1)
        response = ser.readline().decode().strip()
        if response:
            print(f"Arduino: {response}")

        ser.close()
        print("Done!")

    except serial.SerialException as e:
        print(f"Serial error: {e}")
        print(f"Check if COM port {COM_PORT} is correct and Arduino is connected")
        sys.exit(1)
    except FileNotFoundError:
        print(f"File {image_file} not found")
        sys.exit(1)

if __name__ == "__main__":
    image_file = SCRIPT_DIR / "image.dat"
    send_image(str(image_file))
