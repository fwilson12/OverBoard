import time
from gpiozero import DigitalInputDevice

COLS, ROWS = 3, 3

# BCM pin -> (column, row), 1-indexed, row 1 = top
SQUARES = {

    17: (3, 1), 14: (3, 2), 15: (3, 3),
    18: (2, 1), 27: (2, 2), 22: (2, 3),
    23: (1, 1), 24: (1, 2), 10: (1, 3)  
}
sensors = {sq: DigitalInputDevice(p, pull_up=True) for p, sq in SQUARES.items()}  # value 1 = occupied


def bit_index(col, row):
    return (row - 1) * COLS + (col - 1)


def bitmap():
    """Occupancy as an int: bit (row-1)*COLS + (col-1) is set when that square is occupied."""
    return sum(int(s.value) << bit_index(*sq) for sq, s in sensors.items())


def render(bits):
    lines = []
    for row in range(1, ROWS + 1):
        cells = []
        for col in range(1, COLS + 1):
            if (col, row) not in sensors:
                cells.append(" ")  # no sensor wired
            else:
                cells.append("X" if (bits >> bit_index(col, row)) & 1 else ".")
        lines.append(" ".join(cells))
    return "\n".join(lines)


try:
    while True:
        bits = bitmap()
        print(f"\033[H\033[J{render(bits)}\n\nbitmap: {bits:0{COLS * ROWS}b} ({bits})", flush=True)
        time.sleep(0.1)
except KeyboardInterrupt:
    pass
finally:
    for s in sensors.values():
        s.close()
