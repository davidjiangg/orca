#!/usr/bin/env python3
import time
import math
from itertools import count
from collections import namedtuple

version = "Orca 3.0 (Depth Focused)"

###############################################################################
# Faster Single-Table Evaluation (Merged PST)
###############################################################################
piece = {"P": 100, "N": 280, "B": 320, "R": 479, "Q": 929, "K": 60000}
pst = {
    'P': (   0,   0,   0,   0,   0,   0,   0,   0,
            78,  83,  86,  73, 102,  82,  85,  90,
             7,  29,  21,  44,  40,  31,  44,   7,
           -17,  16,  -2,  15,  14,   0,  15, -13,
           -26,   3,  10,   9,   6,   1,   0, -23,
           -22,   9,   5, -11, -10,  -2,   3, -19,
           -31,   8,  -7, -37, -36, -14,   3, -31,
             0,   0,   0,   0,   0,   0,   0,   0),
    'N': ( -66, -53, -75, -75, -10, -55, -58, -70,
            -3,  -6, 100, -36,   4,  62,  -4, -14,
            10,  67,   1,  74,  73,  27,  62,  -2,
            24,  24,  45,  37,  33,  41,  25,  17,
            -1,   5,  31,  21,  22,  35,   2,   0,
           -18,  10,  13,  22,  18,  15,  11, -14,
           -23, -15,   2,   0,   2,   0, -23, -20,
           -74, -23, -26, -24, -19, -35, -22, -69),
    'B': ( -59, -78, -82, -76, -23,-107, -37, -50,
           -11,  20,  35, -42, -39,  31,   2, -22,
            -9,  39, -32,  41,  52, -10,  28, -14,
            25,  17,  20,  34,  26,  25,  15,  10,
            13,  10,  17,  23,  17,  16,   0,   7,
            14,  25,  24,  15,   8,  25,  20,  15,
            19,  20,  11,   6,   7,   6,  20,  16,
            -7,   2, -15, -12, -14, -15, -10, -10),
    'R': (  35,  29,  33,   4,  37,  33,  56,  50,
            55,  29,  56,  67,  55,  62,  34,  60,
            19,  35,  28,  33,  45,  27,  25,  15,
             0,   5,  16,  13,  18,  -4,  -9,  -6,
           -28, -35, -16, -21, -13, -29, -46, -30,
           -42, -28, -42, -25, -25, -35, -26, -46,
           -53, -38, -31, -26, -29, -43, -44, -53,
           -30, -24, -18,   5,  -2, -18, -31, -32),
    'Q': (   6,   1,  -8,-104,  69,  24,  88,  26,
            14,  32,  60, -10,  20,  76,  57,  24,
            -2,  43,  32,  60,  72,  63,  43,   2,
             1, -16,  22,  17,  25,  20, -13,  -6,
           -14, -15,  -2,  -5,  -1, -10, -20, -22,
           -30,  -6, -13, -11, -16, -11, -16, -27,
           -36, -18,   0, -19, -15, -15, -21, -38,
           -39, -30, -31, -13, -31, -36, -34, -42),
    'K': (   4,  54,  47, -99, -99,  60,  83, -62,
           -32,  10,  55,  56,  56,  55,  10,   3,
           -62,  12, -57,  44, -67,  28,  37, -31,
           -55,  50,  11,  -4, -19,  13,   0, -49,
           -55, -43, -52, -28, -51, -47,  -8, -50,
           -47, -42, -43, -79, -64, -32, -29, -32,
            -4,   3, -14, -50, -57, -18,  13,   4,
            17,  30,  -3, -14,   6,  -1,  40,  18),
}

for k, table in pst.items():
    padrow = lambda row: (0,) + tuple(x + piece[k] for x in row) + (0,)
    pst[k] = sum((padrow(table[i * 8 : i * 8 + 8]) for i in range(8)), ())
    pst[k] = (0,) * 20 + pst[k] + (0,) * 20

A1, H1, A8, H8 = 91, 98, 21, 28
initial = (
    "         \n"
    "         \n"
    " rnbqkbnr\n"
    " pppppppp\n"
    " ........\n"
    " ........\n"
    " ........\n"
    " ........\n"
    " PPPPPPPP\n"
    " RNBQKBNR\n"
    "         \n"
    "         \n"
)

N, E, S, W = -10, 1, 10, -1
directions = {
    "P": (N, N+N, N+W, N+E),
    "N": (N+N+E, E+N+E, E+S+E, S+S+E, S+S+W, W+S+W, W+N+W, N+N+W),
    "B": (N+E, S+E, S+W, N+W),
    "R": (N, E, S, W),
    "Q": (N, E, S, W, N+E, S+E, S+W, N+W),
    "K": (N, E, S, W, N+E, S+E, S+W, N+W)
}

MATE_LOWER = piece["K"] - 10 * piece["Q"]
MATE_UPPER = piece["K"] + 10 * piece["Q"]

Move = namedtuple("Move", "i j prom")

class Position(namedtuple("Position", "board score wc bc ep kp")):
    def gen_moves(self):
        for i, p in enumerate(self.board):
            if not p.isupper(): continue
            for d in directions[p]:
                for j in count(i + d, d):
                    q = self.board[j]
                    if q.isspace() or q.isupper(): break
                    if p == "P":
                        if d in (N, N + N) and q != ".": break
                        if d == N + N and (i < A1 + N or self.board[i + N] != "."): break
                        if d in (N + W, N + E) and q == "." and j not in (self.ep, self.kp, self.kp - 1, self.kp + 1): break
                        if A8 <= j <= H8:
                            for prom in "NBRQ": yield Move(i, j, prom)
                            break
                    yield Move(i, j, "")
                    if p in "PNK" or q.islower(): break
                    if i == A1 and self.board[j + E] == "K" and self.wc[0]: yield Move(j + E, j + W, "")
                    if i == H1 and self.board[j + W] == "K" and self.wc[1]: yield Move(j + W, j + E, "")

    def rotate(self, nullmove=False):
        return Position(self.board[::-1].swapcase(), -self.score, self.bc, self.wc, 119 - self.ep if self.ep and not nullmove else 0, 119 - self.kp if self.kp and not nullmove else 0)

    def move(self, move):
        i, j, prom = move
        p, q = self.board[i], self.board[j]
        put = lambda board, i, p: board[:i] + p + board[i + 1 :]
        board, wc, bc, ep, kp = self.board, self.wc, self.bc, 0, 0
        score = self.score + self.value(move)
        board = put(board, j, prom or board[i]); board = put(board, i, ".")
        if i == A1: wc = (False, wc[1])
        if i == H1: wc = (wc[0], False)
        if j == A8: bc = (bc[0], False)
        if j == H8: bc = (False, bc[1])
        if p == "K":
            wc = (False, False)
            if abs(j - i) == 2:
                kp = (i + j) // 2
                board = put(board, A1 if j < i else H1, "."); board = put(board, kp, "R")
        if p == "P":
            if j - i == 2 * N: ep = i + N
            if j == self.ep: board = put(board, j + S, ".")
        return Position(board, score, wc, bc, ep, kp).rotate()

    def value(self, move):
        i, j, prom = move
        p, q = self.board[i], self.board[j]
        score = pst[p][j] - pst[p][i]
        if q.islower(): score += pst[q.upper()][119 - j]
        if abs(j - self.kp) < 2: score += pst["K"][119 - j]
        if p == "K" and abs(i - j) == 2:
            score += pst["R"][(i + j) // 2] - pst["R"][A1 if j < i else H1]
        if p == "P":
            if A8 <= j <= H8: score += pst[prom][j] - pst["P"][j]
            if j == self.ep: score += pst["P"][119 - (j + S)]
        return score

class Searcher:
    def __init__(self):
        self.tt = {}; self.history = {}; self.killer = {}; self.nodes = 0
        self.start_time = 0; self.time_limit = 0; self.stop = False

    def quiesce(self, pos, alpha, beta):
        self.nodes += 1
        stand_pat = pos.score
        if stand_pat >= beta: return beta
        if alpha < stand_pat: alpha = stand_pat
        moves = [m for m in pos.gen_moves() if pos.board[m.j] != "." or m.prom or m.j == pos.ep or abs(m.j - pos.kp) < 2]
        moves.sort(key=lambda m: pos.value(m), reverse=True)
        for move in moves:
            score = -self.quiesce(pos.move(move), -beta, -alpha)
            if score >= beta: return beta
            if score > alpha: alpha = score
        return alpha

    def negamax(self, pos, depth, alpha, beta, is_pv):
        self.nodes += 1
        if self.nodes & 4095 == 0 and time.time() - self.start_time > self.time_limit:
            self.stop = True; return 0
        
        entry = self.tt.get(pos)
        hash_move = None
        if entry and entry[0] >= depth:
            if entry[1] == 'EXACT': return entry[2]
            if entry[1] == 'LOWER' and entry[2] >= beta: return entry[2]
            if entry[1] == 'UPPER' and entry[2] <= alpha: return entry[2]
            hash_move = entry[3]
        
        if pos.score <= -MATE_LOWER: return -MATE_UPPER
        if depth <= 0: return self.quiesce(pos, alpha, beta)
        
        if not is_pv and depth >= 3 and pos.score >= beta and any(c in pos.board for c in "RBNQ"):
            score = -self.negamax(pos.rotate(nullmove=True), depth - 4, -beta, -beta + 1, False)
            if score >= beta: return beta

        def fast_score(m):
            if m == hash_move: return 1000000
            q = pos.board[m.j]
            if q != '.': return 900000 + piece.get(q.upper(), 100)
            if m.prom: return 800000
            if self.killer.get(depth) == m: return 700000
            return self.history.get((pos.board[m.i], m.j), 0)

        moves = list(pos.gen_moves())
        if not moves:
            if -self.quiesce(pos.rotate(nullmove=True), -MATE_UPPER, -MATE_LOWER) >= MATE_LOWER: return -MATE_UPPER + (100 - depth)
            return 0
            
        moves.sort(key=fast_score, reverse=True)
        best_score = -float('inf'); best_move = None; alpha_orig = alpha
        
        for i, move in enumerate(moves):
            child = pos.move(move)
            if i > 0 and depth >= 2 and pos.board[move.j] == '.' and not move.prom:
                reduction = 1 if i < 4 else 2
                score = -self.negamax(child, depth - 1 - reduction, -alpha - 1, -alpha, False)
                if score > alpha: score = -self.negamax(child, depth - 1, -beta, -alpha, True)
            else:
                score = -self.negamax(child, depth - 1, -beta, -alpha, is_pv and i == 0)
            
            if self.stop: return 0
            if score > best_score: best_score = score; best_move = move
            if score > alpha: alpha = score
            if alpha >= beta:
                if pos.board[move.j] == ".":
                    self.killer[depth] = move
                    self.history[(pos.board[move.i], move.j)] = self.history.get((pos.board[move.i], move.j), 0) + depth
                break
        
        if not self.stop:
            flag = 'EXACT' if alpha_orig < best_score < beta else ('LOWER' if best_score >= beta else 'UPPER')
            self.tt[pos] = (depth, flag, best_score, best_move)
        return best_score

    def search(self, pos, time_limit):
        self.nodes, self.start_time, self.stop = 0, time.time(), False
        self.time_limit = min(time_limit, 0.5) * 0.98
        best_move = None
        for depth in range(1, 100):
            score = self.negamax(pos, depth, -MATE_UPPER, MATE_UPPER, True)
            if self.stop: break
            entry = self.tt.get(pos); best_move = entry[3] if entry else best_move
            yield depth, score, best_move
            if time.time() - self.start_time > self.time_limit * 0.4: break

def parse(c):
    fil, rank = ord(c[0]) - ord("a"), int(c[1]) - 1
    return A1 + fil - 10 * rank
def render(i):
    rank, fil = divmod(i - A1, 10)
    return chr(fil + ord("a")) + str(-rank + 1)
def main():
    hist = [Position(initial, 0, (True, True), (True, True), 0, 0)]
    searcher = Searcher()
    while True:
        try: line = input().strip()
        except EOFError: break
        if not line: continue
        args = line.split()
        if args[0] == "uci": print(f"id name {version}\nuciok", flush=True)
        elif args[0] == "isready": print("readyok", flush=True)
        elif args[0] == "position":
            hist = [Position(initial, 0, (True, True), (True, True), 0, 0)]
            if "moves" in args:
                for move in args[args.index("moves") + 1:]:
                    i, j, prom = parse(move[:2]), parse(move[2:4]), move[4:].upper()
                    if len(hist) % 2 == 0: i, j = 119 - i, 119 - j
                    hist.append(hist[-1].move(Move(i, j, prom)))
        elif args[0] == "go":
            times = {args[i]: int(args[i+1]) for i in range(1, len(args)-1, 2) if args[i] in ("wtime", "btime", "winc", "binc")}
            t, inc = (times.get("wtime", 5000), times.get("winc", 0)) if len(hist) % 2 != 0 else (times.get("btime", 5000), times.get("binc", 0))
            think = min(t / 1000.0 / 40.0 + inc / 1000.0, t / 1000.0 / 2.0 - 0.1)
            move_str = None
            for depth, score, move in searcher.search(hist[-1], max(think, 0.1)):
                if move:
                    i, j = (move.i, move.j) if len(hist) % 2 != 0 else (119 - move.i, 119 - move.j)
                    move_str = render(i) + render(j) + move.prom.lower()
                    print(f"info depth {depth} score cp {score} pv {move_str}", flush=True)
            print(f"bestmove {move_str or '(none)'}", flush=True)
        elif args[0] == "quit": break
if __name__ == "__main__": main()
