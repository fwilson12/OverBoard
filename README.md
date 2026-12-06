# OverBoard

3x3 Hall-sensor chess board for Raspberry Pi 5, with a web UI.

## Run

Clone and cd into a local copy on your Pi, then run:

```bash
python3 server.py
```

and open `http://<pi-address>:8000` in a browser (or `http://localhost:8000` on the Pi itself).

To try the UI without sensors (e.g. on your laptop), run `python3 server.py --mock` and click squares to simulate putting pieces down and lifting them.

`python3 occupancy.py` still prints the raw sensor grid in the terminal.

## How it works

**Setup:** put a piece on the physical board and its square turns red in the UI. Drag the matching piece from the White/Black trays onto that square. Repeat until the board is set, choose who moves first, then press **Start game**. Each side needs at least one piece. A king is optional.

**Playing:** lift a piece and its legal moves are highlighted. Put it on a highlighted square to make the move. To capture, lift both pieces (in either order) and put the capturing piece on the captured piece's square. An illegal placement shows red until you put the piece back. **Undo move** rolls back the last move. Then put the pieces back to match the screen.

The game ends by checkmate or stalemate (only when kings are on the board), or when one side has no pieces left.

## Sounds and LEDs

- Sounds: drop `move.wav`, `capture.wav` and `game_over.wav` into a `sounds/` folder. They are played with `aplay`.
- LEDs: `feedback.show_leds()` gets the valid-move and problem squares, but doesn't drive any hardware yet.
