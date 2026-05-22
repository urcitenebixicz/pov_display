import sys
import time
import threading
from PIL import Image
import serial

# Zadej název obrázku jako argument, jinak použije tvuj_obraz.png
image_path = sys.argv[1] if len(sys.argv) > 1 else 'tvuj_obraz.png'
print(f"Nahrávám obrázek: {image_path}")

try:
    img = Image.open(image_path).convert('RGB').resize((30, 14))
except FileNotFoundError:
    print(f"Soubor '{image_path}' nebyl nalezen. Vlož obrázek do složky nebo zadej správnou cestu.")
    sys.exit(1)

print(f"Velikost obrázku po zmenšení: {img.size}")
img.show()
pixels = list(img.getdata())

# Otevři serial port (změň COM port podle svého)
try:
    ser = serial.Serial('COM10', 9600, timeout=1)
except serial.SerialException as e:
    print(f"Chyba při otevírání portu: {e}")
    sys.exit(1)

stop_reader = threading.Event()

# Pomocná funkce pro čtení zpráv z Arduina v samostatném vlákně

def arduino_reader(serial_port, stop_event):
    while not stop_event.is_set():
        try:
            line = serial_port.readline()
        except serial.SerialException:
            break
        if not line:
            continue
        try:
            text = line.decode('utf-8', errors='replace').strip()
        except Exception:
            text = str(line)
        if text:
            print(f"Arduino: {text}")

print("Port otevřen. Spouštím čtení z Arduina...")
reader_thread = threading.Thread(target=arduino_reader, args=(ser, stop_reader), daemon=True)
reader_thread.start()

# Dáme Arduinu chvilku po spuštění, aby se sám inicializoval
time.sleep(2)
ser.reset_input_buffer()

print("Posílám data do Arduina...")
for x in range(30):
    for y in range(14):
        r, g, b = pixels[y * 30 + x][:3]
        ser.write(bytes([r, g, b]))

ser.flush()
print("Data odeslána. Čekám na odpověď Arduina...")

# Pošleme ještě chvíli času pro případné zpětné zprávy
try:
    time.sleep(3)
except KeyboardInterrupt:
    pass

stop_reader.set()
reader_thread.join(timeout=1)
ser.close()
print("Hotovo. Spojení uzavřeno.")