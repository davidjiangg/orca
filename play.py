#!/usr/bin/env python3
import sys
import time
from orca import Position, Searcher, Move, parse, render, initial, A1, H1, A8, H8

PIECE_SYMBOLS = {
    'R': '♖', 'N': '♘', 'B': '♗', 'Q': '♕', 'K': '♔', 'P': '♙',
    'r': '♜', 'n': '♞', 'b': '♝', 'q': '♛', 'k': '♚', 'p': '♟', '.': '·'
}

def print_board(board, flip=False):
    # orca board is 120 chars, but we can split by newline if we used the string initial
    # or just slice it if it's the raw string. 
    # The orca Position.board is the 120-char string.
    
    # Extract only the 8x8 visible board from the 120-cell mailbox
    # Squares are index 21-28, 31-38, ... 91-98
    rows = []
    for r in range(2, 10):
        row_str = ""
        for f in range(1, 9):
            char = board[r*10 + f]
            row_str += PIECE_SYMBOLS.get(char, char) + " "
        rows.append(row_str)

    print("\n    a b c d e f g h")
    print("  +-----------------+")
    
    if not flip:
        for i, row in enumerate(rows):
            print(f"{8-i} | {row}| {8-i}")
        print("  +-----------------+")
        print("    a b c d e f g h\n")
    else:
        for i, row in enumerate(reversed(rows)):
            # Flip the row characters (symbols + space)
            flipped_row = " ".join(reversed(row.split())) + " "
            print(f"{i+1} | {flipped_row}| {i+1}")
        print("  +-----------------+")
        print("    h g f e d c b a\n")

def main():
    print("Welcome to Orca Chess!")
    side = input("Play as White or Black? (w/b): ").lower()
    human_white = side != 'b'
    
    # Orca uses 24 for full pieces, we count them to determine phase
    # (Simplified for the play script)
    def get_phase(board):
        p = 0
        for c in board:
            if c.upper() == 'Q': p += 4
            elif c.upper() == 'R': p += 2
            elif c.upper() in 'BN': p += 1
        return p

    pos = Position(initial, 0, (True, True), (True, True), 0, 0)
    searcher = Searcher()
    history = [pos]
    
    while True:
        # Determine if it's White's turn based on history length
        # (White moves when len is odd because 1st element is startpos)
        is_white_turn = len(history) % 2 != 0
        
        # In our internal logic, the 'current player' always sees their pieces as Uppercase.
        # This means the board is rotated every move.
        display_board = history[-1].board
        if not is_white_turn:
            # If it's Black's turn, the engine's internal board is already rotated
            # so Black's pieces are uppercase. We swap back for display.
            display_board = display_board[::-1].swapcase()

        print_board(display_board)
        
        if (is_white_turn and human_white) or (not is_white_turn and not human_white):
            # Human move
            move_str = input(f"{'White' if is_white_turn else 'Black'} move (e.g. e2e4): ").strip().lower()
            if move_str == 'quit': break
            if move_str == 'undo' and len(history) > 2:
                history.pop()
                history.pop()
                continue
                
            try:
                i, j = parse(move_str[:2]), parse(move_str[2:4])
                prom = move_str[4:].upper() if len(move_str) > 4 else ""
                
                # In Black's turn, we must rotate the input coordinates
                if not is_white_turn:
                    i, j = 119 - i, 119 - j
                
                my_move = Move(i, j, prom)
                
                # Check legality
                legal_moves = list(history[-1].gen_moves())
                if my_move not in legal_moves:
                    print("Illegal move! Try again.")
                    continue
                
                history.append(history[-1].move(my_move))
            except Exception as e:
                print(f"Invalid input: {e}")
                continue
        else:
            # Orca move
            print("Orca is thinking...")
            best_move = None
            # Search with 1 second limit for a casual game
            for depth, score, move in searcher.search(history[-1], 1.0):
                best_move = move
                # Show some info
                move_desc = render(move.i) + render(move.j) + move.prom.lower()
                # If it's Black's turn, Orca is playing 'uppercase' but we need to render 
                # from White's perspective for the terminal.
                if not is_white_turn:
                    ri, rj = 119 - move.i, 119 - move.j
                    move_desc = render(ri) + render(rj) + move.prom.lower()
                print(f"info depth {depth} score {score} move {move_desc}")
            
            if not best_move:
                print("Game over!")
                break
                
            history.append(history[-1].move(best_move))
            
            # Check for game end (no moves)
            if not any(history[-1].gen_moves()):
                # This check is simple, checkmate vs stalemate is inside engine logic
                # but we'll just announce end.
                print_board(history[-1].board if len(history)%2!=0 else history[-1].board[::-1].swapcase())
                print("Game Over!")
                break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
