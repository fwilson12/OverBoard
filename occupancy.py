import time
from gpiozero import DigitalInputDevice, DigitalOutputDevice

# Outputs: left square, right square (BCM 17, 27 = physical pins 11, 13)
OPINS = [17, 27]
outputs = [DigitalOutputDevice(p) for p in OPINS]  # driven 3.3V / 0V

# Inputs: left square, right square (BCM 22, 23 = physical pins 15, 16)
IPINS = [22, 23]
sensors = [DigitalInputDevice(p, pull_up=True) for p in IPINS]  # value 1 = occupied

try:
    while True:
        # Mirror each input onto its output: input HIGH -> output 3.3V
        for s, out in zip(sensors, outputs):
            out.value = s.pin.state

        row = " ".join("X" if s.value else "." for s in sensors)
        raw = " ".join(str(int(s.pin.state)) for s in sensors)  # 1 = HIGH, 0 = LOW
        print("\033[H\033[J" + row + "    raw: " + raw, flush=True)
        time.sleep(0.1)
except KeyboardInterrupt:
    pass
finally:
    for out in outputs:
        out.off()
        out.close()
    for s in sensors:
        s.close()
