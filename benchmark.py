#!/usr/bin/env python3
import subprocess
import time
import sys
import math

class UCIEngine:
    def __init__(self, command, name):
        self.process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        self.name = name
        
        # Init UCI
        self.send("uci")
        while True:
            line = self.recv()
            if line == "uciok":
                break
                
        self.send("isready")
        while True:
            line = self.recv()
            if line == "readyok":
                break

    def send(self, cmd):
        self.process.stdin.write(cmd + "\n")
        self.process.stdin.flush()

    def recv(self):
        return self.process.stdout.readline().strip()

    def get_best_move(self, wtime, btime, winc, binc):
        self.send(f"go wtime {wtime} btime {btime} winc {winc} binc {binc}")
        while True:
            line = self.recv()
            if not line:
                err = self.process.stderr.read()
                print(f"[{self.name}] EOF! Stderr: {err}")
                return None
            if line.startswith("bestmove"):
                parts = line.split()
                if len(parts) > 1:
                    return parts[1]
                return None

    def quit(self):
        try:
            self.send("quit")
        except BrokenPipeError:
            pass
        self.process.terminate()

def play_game(engine_w, engine_b, time_control_ms, inc_ms, max_moves=150):
    moves = []
    wtime, btime = time_control_ms, time_control_ms
    
    for move_num in range(max_moves):
        # White to move
        pos_str = "position startpos"
        if moves:
            pos_str += " moves " + " ".join(moves)
            
        engine_w.send(pos_str)
        start_t = time.time()
        move = engine_w.get_best_move(wtime, btime, inc_ms, inc_ms)
        elapsed_w = int((time.time() - start_t) * 1000)
        wtime -= elapsed_w
        wtime += inc_ms
        
        move_desc = move if move else "(none)"
        print(f"  {move_num+1}.W: {move_desc.ljust(5)} | Time: {elapsed_w}ms | Left: {wtime}ms")
        
        if not move or move == "(none)" or wtime < 0:
            if not move:
                print(f"    [{engine_w.name}] CRASHED or TIMED OUT")
            elif wtime < 0:
                print(f"    [{engine_w.name}] FLAGGED")
            return -1 # Black wins
        moves.append(move)

        # Black to move
        pos_str = "position startpos"
        if moves:
            pos_str += " moves " + " ".join(moves)
            
        engine_b.send(pos_str)
        start_t = time.time()
        move = engine_b.get_best_move(wtime, btime, inc_ms, inc_ms)
        elapsed_b = int((time.time() - start_t) * 1000)
        btime -= elapsed_b
        btime += inc_ms
        
        move_desc = move if move else "(none)"
        print(f"  {move_num+1}.B: {move_desc.ljust(5)} | Time: {elapsed_b}ms | Left: {btime}ms")
        
        if not move or move == "(none)" or btime < 0:
            if not move:
                print(f"    [{engine_b.name}] CRASHED or TIMED OUT")
            elif btime < 0:
                print(f"    [{engine_b.name}] FLAGGED")
            return 1 # White wins
        moves.append(move)

    return 0 # Draw by rule

def calculate_elo_diff(wins, losses, draws):
    total = wins + losses + draws
    if total == 0: return 0.0
    score = (wins + 0.5 * draws) / total
    if score == 1.0: return 800.0 # upper bound
    if score == 0.0: return -800.0 # lower bound
    return -400 * math.log10(1 / score - 1)

def run_benchmark():
    engine_cmd1 = ["python3", "orca/orca.py"]
    engine_cmd2 = ["python3", "/Users/davidjianjg/sunfish/sunfish.py"]
    
    print("Starting Orca vs Sunfish Benchmark (Longer Time Control)...")
    print(f"Orca: {engine_cmd1}")
    print(f"Sunfish: {engine_cmd2}")
    
    num_games = 5 # 5 games as requested
    time_control_ms = 20000 # 20 seconds per game
    inc_ms = 200 # 200ms increment
    
    results = {"Orca": 0, "Sunfish": 0, "Draws": 0}
    
    for i in range(num_games):
        # Alternate colors
        if i % 2 == 0:
            eng_w = UCIEngine(engine_cmd1, "Orca")
            eng_b = UCIEngine(engine_cmd2, "Sunfish")
            orca_is_white = True
        else:
            eng_w = UCIEngine(engine_cmd2, "Sunfish")
            eng_b = UCIEngine(engine_cmd1, "Orca")
            orca_is_white = False
            
        print(f"Game {i+1}/{num_games}: {eng_w.name} (W) vs {eng_b.name} (B) ...", end="", flush=True)
        
        res = play_game(eng_w, eng_b, time_control_ms, inc_ms)
        
        eng_w.quit()
        eng_b.quit()
        
        if res == 1:
            winner = eng_w.name
            results[winner] += 1
            print(f" 1-0 ({winner} wins)")
        elif res == -1:
            winner = eng_b.name
            results[winner] += 1
            print(f" 0-1 ({winner} wins)")
        else:
            results["Draws"] += 1
            print(" 1/2-1/2 (Draw)")
            
    print("\n--- Benchmark Results ---")
    print(f"Orca Wins: {results['Orca']}")
    print(f"Sunfish Wins: {results['Sunfish']}")
    print(f"Draws: {results['Draws']}")
    
    elo_diff = calculate_elo_diff(results["Orca"], results["Sunfish"], results["Draws"])
    print(f"Estimated ELO Difference: Orca is {'+' if elo_diff >= 0 else ''}{elo_diff:.1f} ELO compared to Sunfish.")

if __name__ == "__main__":
    run_benchmark()