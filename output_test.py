from signal import pause
from gpiozero import DigitalOutputDevice

# Physical pin 15 = BCM GPIO22 -> driven HIGH (3.3V)
# Physical pin 9 is a fixed GND pin on the header, so no code is needed for it.
out = DigitalOutputDevice(22, initial_value=True)

print("Pin 15 (GPIO22) is HIGH (3.3V). Pin 9 is GND. Ctrl+C to stop.")
try:
    pause()
except KeyboardInterrupt:
    pass
finally:
    out.off()
    out.close()
