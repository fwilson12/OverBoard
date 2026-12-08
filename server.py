"""OverBoard web UI. Run on the Pi and open http://<pi-address>:8000 in a browser.

    python3 server.py           # read the Hall sensors
    python3 server.py --mock    # no sensors: click squares in the UI to place/lift pieces
"""
import argparse
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import feedback
from game import Game

INDEX = Path(__file__).parent / "static" / "index.html"
SOUND_DIR = Path(__file__).parent / "sounds"
SOUND_TYPES = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".ogg": "audio/ogg"}
SOUND_FALLBACKS = {"move-check": ["move-self"]}  # used when a file is missing
POLL_SECONDS = 0.02
STABLE_READS = 3  # a reading must repeat this many times in a row before it counts (debounce)


class MockSensors:
    def __init__(self):
        self.squares = set()

    def occupied(self):
        return set(self.squares)

    def toggle(self, sq):
        self.squares ^= {sq}

    def close(self):
        pass


lock = threading.Lock()
game = Game()
sensors = None
mock = False
lights = None
_last_leds = None


def refresh_leds():
    global _last_leds
    _, moves, alerts = game.indicators()
    if (moves, alerts) != _last_leds:
        _last_leds = (moves, alerts)
        feedback.show_leds(moves, alerts)
    lights.show(game.phase, game.to_move, invalid=bool(alerts))


def sensor_loop():
    candidate, count, applied = None, 0, None
    while True:
        reading = sensors.occupied()
        if reading == candidate:
            count += 1
        else:
            candidate, count = reading, 1
        if count >= STABLE_READS and candidate != applied:
            applied = candidate
            with lock:
                game.on_sensors(candidate)
                refresh_leds()
        time.sleep(POLL_SECONDS)


def find_sound(name):
    """sounds/<name>.mp3 (or .wav/.ogg), falling back to related sounds. None if nothing matches."""
    if not name.replace("-", "").replace("_", "").isalnum():
        return None  # plain names only, never paths
    for ext in SOUND_TYPES:
        path = SOUND_DIR / f"{name}{ext}"
        if path.is_file():
            return path
    for fallback in SOUND_FALLBACKS.get(name, []):
        if path := find_sound(fallback):
            return path
    return None


def parse_sq(value):
    c, r = value
    return int(c), int(r)


def handle_action(path, body):
    if path == "/api/place":
        game.place(parse_sq(body["square"]), body["piece"])
    elif path == "/api/move":
        game.move_setup(parse_sq(body["from"]), parse_sq(body["to"]))
    elif path == "/api/remove":
        game.remove(parse_sq(body["square"]))
    elif path == "/api/first":
        game.set_first(body["color"])
    elif path == "/api/start":
        game.start()
    elif path == "/api/undo":
        game.undo()
    elif path == "/api/reset":
        game.reset()
    elif path == "/api/mock/toggle" and mock:
        sensors.toggle(parse_sq(body["square"]))
        return  # the sensor loop picks the change up
    else:
        raise KeyError(path)
    refresh_leds()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_state(self):
        with lock:
            state = game.state()
        state["mock"] = mock
        self._send(200, json.dumps(state), "application/json")

    def do_GET(self):
        if self.path == "/":
            self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            self._send_state()
        elif self.path.startswith("/sounds/") and (path := find_sound(self.path.removeprefix("/sounds/"))):
            self._send(200, path.read_bytes(), SOUND_TYPES[path.suffix])
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            with lock:
                handle_action(self.path, body)
        except KeyError:
            self._send(404, "not found", "text/plain")
            return
        except (ValueError, TypeError) as e:
            self._send(400, str(e), "text/plain")
            return
        if self.path == "/api/mock/toggle":
            time.sleep(POLL_SECONDS * (STABLE_READS + 1))  # let the debounced reading land first
        self._send_state()

    def log_message(self, *args):
        pass  # the UI polls constantly; keep the console quiet


def lan_address():
    """This machine's address on the local network (connecting a UDP socket sends nothing)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return socket.gethostname() + ".local"


def main():
    global sensors, mock, lights
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mock", action="store_true", help="simulate the sensors (click squares to toggle)")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    mock = args.mock
    if mock:
        sensors = MockSensors()
    else:
        from occupancy import Sensors
        sensors = Sensors()
    lights = feedback.StatusLights()
    refresh_leds()

    threading.Thread(target=sensor_loop, daemon=True).start()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"OverBoard UI{' (mock sensors)' if mock else ''}:")
    print(f"  on this machine:   http://localhost:{args.port}")
    if args.host == "0.0.0.0":
        print(f"  from other devices: http://{lan_address()}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        sensors.close()
        lights.close()


if __name__ == "__main__":
    main()
