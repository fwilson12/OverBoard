import time
from gpiozero import DigitalInputDevice

# a1 b1 c1 a2 b2 c2 a3 b3 c3 (BCM numbers)
PINS = [4, 17, 27, 22, 5, 6, 13, 19, 26]
sensors = [DigitalInputDevice(p, pull_up=True) for p in PINS]  # 1 = occupied

while True:
    occ = [s.value for s in sensors]
    rows = [" ".join("X" if occ[r * 3 + c] else "." for c in range(3)) for r in (2, 1, 0)]
    print("\033[H\033[J" + "\n".join(rows), flush=True)  # clear screen, redraw
    time.sleep(0.1)