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
import json
from pathlib import Path

# Nstavte spravny COM port a baudrate
COM_PORT = "COM13"  # Zmente podle sve Arduino desky
BAUDRATE = 9600
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_IMAGE_FILE = SCRIPT_DIR / "image_linear.dat"
MAGIC = b"POVM"
# The Arduino reconstructs the 32-bit header using little-endian byte order.
# Keep the byte stream and the firmware constant in the same order to avoid the
# "Invalid serial header" error.


def auto_detect_port():
    ports = [p.device for p in list_ports.comports()]
    if not ports:
        return COM_PORT
    if COM_PORT in ports:
        return COM_PORT
    return ports[0]


def expected_payload_size(image_file):
    metadata_file = image_file.with_suffix(".json")
    if not metadata_file.exists():
        raise ValueError(f"Missing metadata file: {metadata_file}")
    try:
        metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
        expected = int(metadata["payload_bytes"])
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid metadata file: {metadata_file}") from exc
    if expected <= 0:
        raise ValueError(f"Invalid payload size in metadata: {expected}")
    return expected


def send_image(image_file):
    """Posila obrazova data z binary souboru do Arduina pres Serial"""
    port = auto_detect_port()
    print(f"Available serial ports: {[p.device for p in list_ports.comports()]}")
    print(f"Using serial port: {port}")

    try:
        ser = serial.Serial(port, BAUDRATE, timeout=2)
        time.sleep(1)
        try:
            ser.setDTR(False)
            ser.setRTS(False)
            time.sleep(0.2)
            ser.setDTR(True)
            ser.setRTS(True)
        except Exception:
            pass
        time.sleep(1)
        ser.reset_input_buffer()
        ser.reset_output_buffer()

        deadline = time.time() + 3
        while time.time() < deadline:
            if ser.in_waiting:
                try:
                    line = ser.readline().decode('utf-8', errors='replace').strip()
                except Exception:
                    break
                if line:
                    print(f"Arduino: {line}")
            else:
                time.sleep(0.05)

        with open(image_file, 'rb') as f:
            data = f.read()

        expected = expected_payload_size(Path(image_file))
        if len(data) != expected:
            raise ValueError(f"Unexpected payload size: {len(data)} bytes (expected {expected})")

        frame = MAGIC + len(data).to_bytes(4, byteorder='little') + data
        print(f"Image file size: {len(data)} bytes")
        print(f"Full frame size: {len(frame)} bytes")
        print(f"Header bytes (first 8): {frame[:8].hex()}")
        print(f"Sending {len(frame)} bytes from {image_file}...")
        written = ser.write(frame)
        print(f"Serial write() returned: {written} bytes")
        ser.flush()

        time.sleep(0.5)
        deadline = time.time() + 5
        while time.time() < deadline and ser.in_waiting:
            line = ser.readline().decode('utf-8', errors='replace').strip()
            if line:
                print(f"Arduino: {line}")

        ser.close()
        print("Done!")

    except serial.SerialException as e:
        print(f"Serial error: {e}")
        print(f"Check if the Arduino is connected, the port is correct, and no other app is using {port}.")
        print("Close Arduino IDE Serial Monitor / Putty / other serial terminals and try again.")
        sys.exit(1)
    except FileNotFoundError:
        print(f"File {image_file} not found")
        sys.exit(1)
    except ValueError as e:
        print(e)
        sys.exit(1)

if __name__ == "__main__":
    image_file = DEFAULT_IMAGE_FILE
    send_image(str(image_file))
