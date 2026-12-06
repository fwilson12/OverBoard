"""Physical feedback: sounds through the Pi's audio output, and the LEDs under the board."""
import shutil
import subprocess
from pathlib import Path

SOUND_DIR = Path(__file__).parent / "sounds"


def play_sound(name):
    """Play sounds/<name>.wav (move, capture, game_over) without blocking. Missing files are skipped."""
    path = SOUND_DIR / f"{name}.wav"
    player = shutil.which("aplay")
    if path.exists() and player:
        subprocess.Popen([player, "-q", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def show_leds(moves, alerts):
    """Light the valid-move squares and the problem squares. Each is a set of (col, row).

    Not wired yet: map each (col, row) to its LED index on the strip and set the colours here
    (e.g. green for moves, red for alerts, everything else off).
    """
