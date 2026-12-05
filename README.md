# AI Midterm — Constraint Solvers

Python projects for solving constraint satisfaction problems, comparing search algorithms, and visualizing Kakuro solving.

**Branch:** [`CK`](https://github.com/Paothepotato/AI_midterm/tree/CK)  
**Language:** Python 100%

## Projects

### Task 1 — N-Queens

Solves the N-Queens problem using:

- SAT encoding with the Glucose3 solver
- Random minimum-conflicts search
- Maximum-conflict minimum-conflicts search

```bash
python task1/run.py queens 8 --method sat
python task1/run.py queens 8 --method random --seed 0
python task1/run.py queens 8 --method max_conflict --seed 0
```

Run benchmarks and generate CSV results:

```bash
python task1/run.py benchmark --ns 4 8 16 32 --trials 10 --max-steps 3000
```

Benchmark output is written to `task1/results/`.

### Task 3 — Kakuro

Solves Kakuro puzzles using constraint propagation, domain filtering, backtracking, and search heuristics.

```bash
# Solve a board
python task3/run.py kakuro --board small
python task3/run.py kakuro --board large
```

Launch the interactive Pygame visualizer:

```bash
python task3/run.py ui --board small
python task3/run.py ui --board large
python task3/run.py ui --board backtrack_demo
```

Run Kakuro benchmarks:

```bash
python task3/run.py benchmark --trials 10
```

## Interactive Controls

| Key | Action |
|---|---|
| Right Arrow | Next search step |
| Space | Play or pause |
| R | Reset the board |
| Tab | Switch puzzle |
| `+` / `-` | Change speed |
| Escape | Close the visualizer |

## Requirements

- Python 3.8 or later
- Pygame
- NumPy
- SciPy
- python-sat
- Matplotlib

Install the dependencies:

```bash
python -m pip install pygame numpy scipy matplotlib python-sat
```

## Repository Structure

```text
task1/
├── nqueens.py        # SAT and minimum-conflicts solvers
├── run.py            # Command-line interface
├── experiments.py    # N-Queens benchmarks
├── test_solvers.py   # Solver tests
└── results/          # Generated benchmark data

task3/
├── kakuro.py         # Puzzle model and constraint solver
├── run.py            # Command-line interface
├── experiments.py    # Kakuro benchmarks
├── ui.py             # Pygame visualizer
├── test_solvers.py   # Solver tests
├── data/             # Puzzle definitions and references
└── results/          # Generated solutions and benchmark data
```

## Running Tests

```bash
python task1/test_solvers.py
python task3/test_solvers.py
```
