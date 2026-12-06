import time

COLS, ROWS = 3, 3

# BCM pin -> (column, row), 1-indexed, row 1 = top
SQUARES = {
    17: (3, 3), 14: (2, 3), 15: (1, 3),
    18: (3, 2), 27: (2, 2), 22: (1, 2),
    23: (3, 1), 24: (2, 1), 10: (1, 1)
}


def bit_index(col, row):
    return (row - 1) * COLS + (col - 1)


class Sensors:
    """Hall-sensor grid. occupied() returns the set of (col, row) squares with a piece on them."""

    def __init__(self):
        from gpiozero import DigitalInputDevice  # imported here so this module loads off-Pi
        self._devices = {sq: DigitalInputDevice(p, pull_up=True) for p, sq in SQUARES.items()}  # value 1 = occupied

    def occupied(self):
        return {sq for sq, d in self._devices.items() if d.value}

    def close(self):
        for d in self._devices.values():
            d.close()


def bitmap(occupied):
    """Occupancy as an int: bit (row-1)*COLS + (col-1) is set when that square is occupied."""
    return sum(1 << bit_index(*sq) for sq in occupied)


def render(bits):
    wired = set(SQUARES.values())
    lines = []
    for row in range(1, ROWS + 1):
        cells = []
        for col in range(1, COLS + 1):
            if (col, row) not in wired:
                cells.append(" ")  # no sensor wired
            else:
                cells.append("X" if (bits >> bit_index(col, row)) & 1 else ".")
        lines.append(" ".join(cells))
    return "\n".join(lines)


if __name__ == "__main__":
    sensors = Sensors()
    try:
        while True:
            bits = bitmap(sensors.occupied())
            print(f"\033[H\033[J{render(bits)}\n\nbitmap: {bits:0{COLS * ROWS}b} ({bits})", flush=True)
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        sensors.close()
