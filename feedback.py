"""Physical feedback: the LEDs under the board. (Sounds play in the browser; see static/index.html.)"""


def show_leds(moves, alerts):
    """Light the valid-move squares and the problem squares. Each is a set of (col, row).

    Not wired yet: map each (col, row) to its LED index on the strip and set the colours here
    (e.g. green for moves, red for alerts, everything else off).
    """
