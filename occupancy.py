import time
from gpiozero import DigitalInputDevice

# left square, right square (BCM numbers: physical pins 11 and 13)
PINS = [17, 27]
sensors = [DigitalInputDevice(p, pull_up=True) for p in PINS]  # 1 = occupied

while True:
    row = " ".join("X" if s.value else "." for s in sensors)
    raw = " ".join(str(int(s.pin.state)) for s in sensors)  # 1 = HIGH, 0 = LOW
    print("\033[H\033[J" + row + "    raw: " + raw, flush=True)
    time.sleep(0.1)