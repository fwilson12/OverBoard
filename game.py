"""Chess rules for the 3x3 board and the tracker that turns sensor changes into moves.

Squares are (col, row), 1-indexed, row 1 = top. White sits at the bottom (row 3) and its
pawns move toward row 1. Pieces are two-letter codes: colour (w/b) + kind (K Q R B N P).
"""
from occupancy import COLS, ROWS

WHITE, BLACK = "w", "b"
KINDS = "KQRBNP"
NAMES = {"K": "King", "Q": "Queen", "R": "Rook", "B": "Bishop", "N": "Knight", "P": "Pawn"}

ROOK_DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
BISHOP_DIRS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
KNIGHT_JUMPS = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]


def other(color):
    return BLACK if color == WHITE else WHITE


def on_board(c, r):
    return 1 <= c <= COLS and 1 <= r <= ROWS


def square_name(sq):
    c, r = sq
    return f"{'abc'[c - 1]}{ROWS + 1 - r}"  # a1 = bottom-left, from White's side


def pawn_dir(color):
    return -1 if color == WHITE else 1


def promotion_row(color):
    return 1 if color == WHITE else ROWS


def _targets(board, sq, attacks_only=False):
    """Squares the piece on sq could move to, ignoring check. attacks_only gives the squares it attacks."""
    color, kind = board[sq]
    c, r = sq
    out = []

    def add(t):
        if on_board(*t) and (t not in board or board[t][0] != color):
            out.append(t)

    if kind == "P":
        d = pawn_dir(color)
        if not attacks_only and on_board(c, r + d) and (c, r + d) not in board:
            out.append((c, r + d))
        for dc in (-1, 1):
            t = (c + dc, r + d)
            if on_board(*t) and (attacks_only or (t in board and board[t][0] != color)):
                out.append(t)
    elif kind == "N":
        for dc, dr in KNIGHT_JUMPS:
            add((c + dc, r + dr))
    elif kind == "K":
        for dc, dr in ROOK_DIRS + BISHOP_DIRS:
            add((c + dc, r + dr))
    else:
        dirs = {"R": ROOK_DIRS, "B": BISHOP_DIRS, "Q": ROOK_DIRS + BISHOP_DIRS}[kind]
        for dc, dr in dirs:
            t = (c + dc, r + dr)
            while on_board(*t):
                add(t)
                if t in board:
                    break
                t = (t[0] + dc, t[1] + dr)
    return out


def in_check(board, color):
    """True if color has a king and it is attacked. A side with no king can never be in check."""
    kings = [sq for sq, p in board.items() if p == color + "K"]
    enemy = other(color)
    return any(k in _targets(board, sq, attacks_only=True)
               for k in kings for sq, p in board.items() if p[0] == enemy)


def apply_move(board, src, dst):
    """Return (new_board, captured_piece_or_None). Pawns reaching the far row become queens."""
    new = dict(board)
    piece = new.pop(src)
    captured = new.get(dst)
    if piece[1] == "P" and dst[1] == promotion_row(piece[0]):
        piece = piece[0] + "Q"
    new[dst] = piece
    return new, captured


def legal_moves(board, sq):
    color = board[sq][0]
    return [t for t in _targets(board, sq) if not in_check(apply_move(board, sq, t)[0], color)]


def has_any_move(board, color):
    return any(legal_moves(board, sq) for sq, p in board.items() if p[0] == color)


def outcome(board, to_move):
    """None while the game is on, otherwise a dict with winner (w/b/None for a draw) and reason."""
    for color in (WHITE, BLACK):
        if not any(p[0] == color for p in board.values()):
            return {"winner": other(color), "reason": "all pieces captured"}
    if not has_any_move(board, to_move):
        if in_check(board, to_move):
            return {"winner": other(to_move), "reason": "checkmate"}
        return {"winner": None, "reason": "stalemate"}
    return None


def setup_errors(board, to_move):
    errors = []
    for color, label in ((WHITE, "White"), (BLACK, "Black")):
        pieces = [p for p in board.values() if p[0] == color]
        if not pieces:
            errors.append(f"{label} needs at least one piece")
        if sum(p[1] == "K" for p in pieces) > 1:
            errors.append(f"{label} can have at most one king")
    for sq, p in board.items():
        if p[1] == "P" and sq[1] == promotion_row(p[0]):
            errors.append(f"Pawn on {square_name(sq)} is already on its promotion row")
    if in_check(board, other(to_move)):
        errors.append(f"{'White' if to_move == BLACK else 'Black'} starts in check while it isn't their move")
    return errors


class Game:
    """Board state plus the physical-move tracker.

    on_event(name) is called with "move", "capture" or "game_over" so the caller can play sounds.
    """

    def __init__(self, on_event=lambda name: None):
        self.on_event = on_event
        self.occupied = set()
        self.reset()

    def reset(self):
        self.phase = "setup"     # setup -> play -> over
        self.board = {}
        self.to_move = WHITE
        self.history = []        # (board, to_move, log length) before each move, for undo
        self.log = []
        self.result = None
        self.syncing = False     # after an undo: ignore sensors until the physical board matches
        self._prev_vacated = set()

    #  setup phase
    
    def place(self, sq, piece):
        if self.phase == "setup":
            self.board[sq] = piece

    def move_setup(self, src, dst):
        if self.phase == "setup" and src in self.board and src != dst:
            self.board[dst] = self.board.pop(src)

    def remove(self, sq):
        if self.phase == "setup":
            self.board.pop(sq, None)

    def set_first(self, color):
        if self.phase == "setup":
            self.to_move = color

    def start_errors(self):
        errors = []
        unassigned = self.occupied - set(self.board)
        missing = set(self.board) - self.occupied
        if unassigned:
            errors.append("Drag a piece onto each red square")
        if missing:
            errors.append("Some pieces on screen aren't on the physical board")
        return errors + setup_errors(self.board, self.to_move)

    def start(self):
        if self.phase == "setup" and not self.start_errors():
            self.phase = "play"
            self._prev_vacated = set()
            self.result = outcome(self.board, self.to_move)
            if self.result:
                self.phase = "over"

    #  play phase
    def on_sensors(self, occupied):
        self.occupied = set(occupied)
        if self.phase == "play":
            self._track()

    def _track(self):
        pieces = set(self.board)
        vacated = pieces - self.occupied
        appeared = self.occupied - pieces

        if self.syncing:
            if not vacated and not appeared:
                self.syncing = False
            self._prev_vacated = set()
            return

        if not appeared and len(vacated) == 1 and len(self._prev_vacated) == 2 and vacated < self._prev_vacated:
            # Two pieces were up (mover + victim) and one has just come down where the victim was.
            (src,) = vacated
            (dst,) = self._prev_vacated - vacated
            if self.board[src][0] == self.to_move and dst in legal_moves(self.board, src):
                self._commit(src, dst)
                return

        if len(vacated) == 1 and len(appeared) == 1:
            (src,) = vacated
            (dst,) = appeared
            if self.board[src][0] == self.to_move and dst in legal_moves(self.board, src):
                self._commit(src, dst)
                return

        self._prev_vacated = vacated

    def _commit(self, src, dst):
        piece = self.board[src]
        self.history.append((dict(self.board), self.to_move, len(self.log)))
        self.board, captured = apply_move(self.board, src, dst)
        promoted = self.board[dst] != piece
        text = f"{NAMES[piece[1]]} {square_name(src)}{'x' if captured else '-'}{square_name(dst)}"
        if promoted:
            text += "=Q"
        self.to_move = other(self.to_move)
        if in_check(self.board, self.to_move):
            text += "+"
        self.log.append({"color": piece[0], "text": text})
        self._prev_vacated = set()
        self.on_event("capture" if captured else "move")
        self.result = outcome(self.board, self.to_move)
        if self.result:
            self.phase = "over"
            self.on_event("game_over")

    def undo(self):
        if self.phase in ("play", "over") and self.history:
            self.board, self.to_move, n = self.history.pop()
            del self.log[n:]
            self.result = None
            self.phase = "play"
            self.syncing = True
            self._track()

    #  what to show 
    def indicators(self):
        """(lifted, moves, alerts): squares to mark as picked up, valid targets, and problems."""
        pieces = set(self.board)
        vacated = pieces - self.occupied
        appeared = self.occupied - pieces
        if self.phase == "setup":
            return set(), set(), vacated | appeared
        if self.phase == "over" or self.syncing:
            return set(), set(), vacated | appeared
        moves = set()
        if not appeared:
            for sq in vacated:
                if self.board[sq][0] == self.to_move:
                    moves.update(legal_moves(self.board, sq))
            if len(vacated) == 2:  # mover and victim both up: show only the capture square
                moves &= vacated
        return vacated, moves, appeared

    def message(self):
        side = "White" if self.to_move == WHITE else "Black"
        if self.phase == "setup":
            errors = self.start_errors()
            if self.occupied - set(self.board):
                return "Drag the matching piece onto each red square."
            return errors[0] if errors else "Board ready. Press Start game."
        if self.phase == "over":
            r = self.result
            if r["winner"] is None:
                return f"Draw by {r['reason']}."
            return f"{'White' if r['winner'] == WHITE else 'Black'} wins: {r['reason']}."
        if self.syncing:
            return "Move undone. Put the pieces back to match the screen."
        lifted, moves, alerts = self.indicators()
        if alerts:
            return "That move isn't legal. Put the piece back."
        if lifted and not moves:
            if any(self.board[sq][0] != self.to_move for sq in lifted) and len(lifted) == 1:
                return f"It's {side}'s move. Put that piece back (or lift the capturing piece)."
            return "That piece has no legal moves. Put it back."
        check = " (check)" if in_check(self.board, self.to_move) else ""
        return f"{side} to move{check}."

    def state(self):
        key = lambda sq: f"{sq[0]},{sq[1]}"
        lifted, moves, alerts = self.indicators()
        return {
            "phase": self.phase,
            "to_move": self.to_move,
            "board": {key(sq): p for sq, p in self.board.items()},
            "occupied": [key(sq) for sq in self.occupied],
            "lifted": [key(sq) for sq in lifted],
            "moves": [key(sq) for sq in moves],
            "alerts": [key(sq) for sq in alerts],
            "message": self.message(),
            "can_start": self.phase == "setup" and not self.start_errors(),
            "can_undo": self.phase != "setup" and bool(self.history),
            "result": self.result,
            "log": self.log,
            "cols": COLS,
            "rows": ROWS,
        }
