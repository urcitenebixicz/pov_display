try:
    import serial
    from serial.tools import list_ports
except ImportError as exc:
    raise SystemExit(
        "PySerial is not installed or the wrong 'serial' package is active. "
        "Install it with: d:/git/led/.venv/Scripts/python.exe -m pip install pyserial"
    ) from exc

import time
import sys
from pathlib import Path

# Nstavte spravny COM port a baudrate
COM_PORT = "COM12"  # Zmente podle sve Arduino desky
BAUDRATE = 9600
SCRIPT_DIR = Path(__file__).resolve().parent
MAGIC = b"POVM"


def auto_detect_port():
    ports = [p.device for p in list_ports.comports()]
    if not ports:
        return COM_PORT
    if COM_PORT in ports:
        return COM_PORT
    return ports[0]


def send_image(image_file):
    """Posila obrazova data z binary souboru do Arduina pres Serial"""
    port = auto_detect_port()
    print(f"Using serial port: {port}")

    try:
        ser = serial.Serial(port, BAUDRATE, timeout=2)
        time.sleep(2)  # Cekej az se Arduino inicializuje
        ser.reset_input_buffer()
        ser.reset_output_buffer()

        with open(image_file, 'rb') as f:
            data = f.read()

        expected = 30 * 14 * 3
        if len(data) != expected:
            raise ValueError(f"Unexpected payload size: {len(data)} bytes (expected {expected})")

        frame = MAGIC + len(data).to_bytes(4, byteorder='little') + data
        print(f"Sending {len(frame)} bytes from {image_file}...")
        ser.write(frame)

        time.sleep(0.2)
        while ser.in_waiting:
            line = ser.readline().decode('utf-8', errors='replace').strip()
            if line:
                print(f"Arduino: {line}")

        ser.close()
        print("Done!")

    except serial.SerialException as e:
        print(f"Serial error: {e}")
        print(f"Check if the Arduino is connected and the port is correct: {port}")
        sys.exit(1)
    except FileNotFoundError:
        print(f"File {image_file} not found")
        sys.exit(1)
    except ValueError as e:
        print(e)
        sys.exit(1)

if __name__ == "__main__":
    image_file = SCRIPT_DIR / "image.dat"
    send_image(str(image_file))
