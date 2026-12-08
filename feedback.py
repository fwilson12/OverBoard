"""Physical feedback: the LEDs on the board. (Sounds play in the browser; see static/index.html.)"""

# BCM pin numbers for the status LEDs
WHITE_TURN_PIN = 16   # green: on while it's White's turn
BLACK_TURN_PIN = 21   # yellow: on while it's Black's turn
ALERT_PIN = 20        # red: blinks on an invalid board during play, solid when the game is over
BLINK_SECONDS = 0.25


def show_leds(moves, alerts):
    """Light the valid-move squares and the problem squares. Each is a set of (col, row).

    Not wired yet: map each (col, row) to its LED index on the strip and set the colours here
    (e.g. green for moves, red for alerts, everything else off).
    """


class StatusLights:
    """The turn (green/yellow) and alert (red) LEDs. Does nothing where gpiozero can't drive pins."""

    def __init__(self):
        self._state = None
        try:
            from gpiozero import LED  # imported here so this module loads off-Pi
            self._white = LED(WHITE_TURN_PIN)
            self._black = LED(BLACK_TURN_PIN)
            self._red = LED(ALERT_PIN)
        except Exception as e:  # no gpiozero / not a Pi (e.g. --mock on a laptop)
            print(f"Status LEDs disabled: {e}")
            self._white = self._black = self._red = None

    def show(self, phase, to_move, invalid):
        """phase is setup/play/over; to_move is "w" or "b"; invalid is True when the board needs fixing."""
        white = phase == "play" and to_move == "w"
        black = phase == "play" and to_move == "b"
        red = "solid" if phase == "over" else "blink" if phase == "play" and invalid else "off"
        state = (white, black, red)
        if state == self._state or self._red is None:
            return  # unchanged (calling blink() again would restart the blink thread)
        self._state = state
        self._white.value = white
        self._black.value = black
        if red == "solid":
            self._red.on()
        elif red == "blink":
            self._red.blink(on_time=BLINK_SECONDS, off_time=BLINK_SECONDS)
        else:
            self._red.off()

    def close(self):
        for led in (self._white, self._black, self._red):
            if led is not None:
                led.off()
                led.close()
