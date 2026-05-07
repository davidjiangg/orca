# Orca Chess Engine

Orca is a depth-focused, minimalist UCI chess engine written in Python. It is designed for efficiency and strength, utilizing a simplified mailbox board representation and advanced search techniques.
Currently plays at a 1950 elo against other bots under 10 seconds.

## Features

- **UCI Protocol Support**: Compatible with popular chess GUIs (e.g., Arena, Cute Chess).
- **Advanced Search**: Implements Negamax with Alpha-Beta pruning, Quiescence search, Transposition Tables (TT), Null Move Pruning (NMP), Late Move Reductions (LMR), and Killer/History heuristics.
- **Evaluation**: Uses piece-square tables (PST) and piece values for position assessment.
- **Minimalist**: Core engine logic contained in a single file (`orca.py`).

## File Overview

- `orca.py`: The core UCI engine.
- `play.py`: A command-line script to play against Orca directly in the terminal.
- `benchmark.py`: A script to benchmark Orca's performance against other engines (e.g., Sunfish).

## Usage

### Playing in the Terminal
To play a casual game against Orca:
```bash
python3 play.py
```

### Using as a UCI Engine
You can point your favorite chess GUI to `orca.py`:
```bash
python3 orca.py
```

### Running Benchmarks
To run a benchmark match against another engine:
```bash
python3 benchmark.py
```
*Note: You may need to update the path to the opponent engine in `benchmark.py`.*

## Performance
Orca is optimized for depth and includes several pruning and reduction techniques to search efficiently even in a high-level language like Python.
