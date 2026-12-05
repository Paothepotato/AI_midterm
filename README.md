# AI Midterm — Constraint Solvers and Search Agents

Python implementations for constraint-satisfaction problems and adversarial game search. The project includes N-Queens (Task 1), Tank Battle AI (Task 2), and Kakuro (Task 3).

**Branch:** [`CK`](https://github.com/Paothepotato/AI_midterm/tree/CK)  
**Language:** Python 100%

## Requirements and environment

- Python 3.8 or later
- Pygame
- NumPy
- SciPy
- `python-sat`
- Matplotlib

Install dependencies:

```bash
python -m pip install pygame numpy scipy python-sat matplotlib
```

The committed benchmark environment files record Windows 10 (`10.0.19045-SP0`), Python 3.14.7, and an Intel64 Family 6 Model 140 processor. Timing results depend on hardware and runtime environment; use them as reference measurements, not guaranteed performance.

## Task 1 — N-Queens

Solves N-Queens using a SAT encoding with Glucose3 and two minimum-conflicts search strategies: `random` and `max_conflict`.

Solve a board:

```bash
python task1/run.py queens 8 --method sat
python task1/run.py queens 8 --method random --seed 0
python task1/run.py queens 8 --method max_conflict --seed 0
```

Run the benchmark (results are written under `task1/results/`):

```bash
python task1/run.py benchmark --ns 4 8 16 32 --trials 10 --max-steps 3000
```

### N-Queens benchmark summary

Existing results in `task1/results/nqueens_summary.csv` report 10 trials per size and strategy. Mean steps and elapsed time below include all trials, including unsuccessful trials.

| N | Strategy | Success rate | Mean steps | Mean time (s) |
|---:|---|---:|---:|---:|
| 4 | Random | 100% | 7.8 | 0.000143 |
| 4 | Max-conflict | 100% | 7.7 | 0.000102 |
| 8 | Random | 90% | 153.6 | 0.004909 |
| 8 | Max-conflict | 70% | 332.5 | 0.010705 |
| 16 | Random | 100% | 107.7 | 0.011418 |
| 16 | Max-conflict | 90% | 144.0 | 0.015170 |
| 32 | Random | 100% | 89.8 | 0.034625 |
| 32 | Max-conflict | 100% | 73.5 | 0.028414 |

## Task 2 — Tank Battle AI

A Pygame Tank Battle game with built-in Minimax, Alpha-Beta, Heuristic Minimax, and Heuristic Alpha-Beta agents. The game supports configurable maps, search depth, health, and match length. Run commands from the repository root:

```bash
# Launch the game with the default 13x13 map and default agents
python task2/main.py

# Choose agents, map, and search depth
python task2/main.py \
  --map task2/maps/default_13x13.txt \
  --p1 heuristic_alphabeta \
  --p2 heuristic_minimax \
  --depth 3

# Use the 5x5 endgame map
python task2/main.py --map task2/maps/endgame_5x5.txt --depth 2
```

Available built-in agent names are `minimax`, `alphabeta`, `heuristic_minimax`, and `heuristic_alphabeta`. For the complete set of options, run `python task2/main.py --help`. The interface supports pausing/stepping, stepping backward and forward through match history, resetting, and changing simulation speed.

Run the headless benchmark from the Task 2 directory:

```bash
cd task2
python benchmark.py --depths 2 3 4 --output benchmark_results.csv
```

The benchmark compares agents against a Heuristic Alpha-Beta opponent on 5x5 endgame and 13x13 full-game scenarios. Existing data in `task2/benchmark_results.csv` includes these representative results:

| Scenario | Algorithm | Depth | Avg. time (ms) | Nodes explored | Recorded win rate |
|---|---|---:|---:|---:|---:|
| Endgame (5x5) | Minimax | 3 | 152.457 | 268,170 | 0.50 |
| Endgame (5x5) | Alpha-Beta | 3 | 2.448 | 3,390 | 0.50 |
| Endgame (5x5) | Heuristic Alpha-Beta | 3 | 3.344 | 3,390 | 0.50 |
| Full-Game (13x13) | Heuristic Minimax | 3 | 419.988 | 2,688,924 | 0.50 |
| Full-Game (13x13) | Heuristic Alpha-Beta | 3 | 9.540 | 54,118 | 0.50 |

These figures are from the committed benchmark CSV. Each recorded row represents a single match; the `0.50` value denotes a draw in this benchmark's win-rate encoding and should not be interpreted as a statistically established win rate. Minimax at depth 4 is omitted from the existing benchmark data by default because it can be slow.

## Task 3 — Kakuro

Solves Kakuro puzzles using run constraints, domain filtering/constraint propagation, backtracking, and search heuristics. The available boards are `small` and `large`.

```bash
python task3/run.py kakuro --board small
python task3/run.py kakuro --board large
```

Launch the interactive Pygame visualizer:

```bash
python task3/run.py ui --board small
python task3/run.py ui --board large
python task3/run.py ui --board backtrack_demo
```

Run benchmarks (default: 10 trials):

```bash
python task3/run.py benchmark --trials 10
```

### Kakuro benchmark summary

The committed `task3/results/kakuro.csv` contains 10 trials per board and heuristic setting. All recorded solutions are valid; each small-board run explored 1 node and each large-board run explored 384 nodes. Approximate mean elapsed times from those trials:

| Board | Heuristics | Success | Nodes | Mean time (s) |
|---|---|---:|---:|---:|
| Small | Off | 10/10 | 1 | 0.00208 |
| Small | On | 10/10 | 1 | 0.00216 |
| Large | Off | 10/10 | 384 | 0.51296 |
| Large | On | 10/10 | 384 | 0.51813 |

The Kakuro CSV notes that its cache is warm after the first trial; timings can vary accordingly. Benchmark rows are available in full in `task3/results/kakuro.csv`.

## Interactive controls

### Kakuro visualizer

| Key | Action |
|---|---|
| Right Arrow | Advance to the next search step |
| Space | Play or pause |
| R | Reset the board |
| Tab | Switch puzzle |
| `+` / `-` | Change playback speed |
| Escape | Close the visualizer |

### Tank Battle interface

| Input | Action |
|---|---|
| Space | Play or pause |
| Left / Right Arrow | Step backward / forward through history |
| R | Reset the match |
| 1 / 2 / 3 | Set playback speed |
| Sidebar controls | Change the selected built-in agent |

## Repository structure

```text
.
├── task1/
│   ├── nqueens.py                 # SAT and minimum-conflicts solvers
│   ├── run.py                     # Command-line interface
│   ├── experiments.py             # N-Queens benchmarks
│   ├── test_solvers.py            # Solver tests
│   └── results/                   # Benchmark CSVs and environment details
├── task2/
│   ├── agents/                    # Minimax and Alpha-Beta agents
│   ├── core/                      # Game state, entities, rules, and engine
│   ├── maps/                      # Default, obstacle, and endgame maps
│   ├── tests/                     # Game engine tests
│   ├── ui/                        # Pygame renderer
│   ├── benchmark.py               # Headless agent benchmarks
│   ├── benchmark_results.csv      # Recorded benchmark results
│   └── main.py                    # Game entry point
└── task3/
    ├── data/                      # Kakuro puzzle definitions and references
    ├── results/                   # Solutions, previews, and benchmark CSVs
    ├── kakuro.py                  # Puzzle model and constraint solver
    ├── run.py                     # Command-line interface
    ├── experiments.py             # Kakuro benchmarks
    ├── test_solvers.py            # Solver tests
    └── ui.py                      # Pygame visualizer
```

## Running tests

Run Task 1 and Task 3 test scripts from the repository root:

```bash
python task1/test_solvers.py
python task3/test_solvers.py
```

Run Task 2 unit tests from its directory so its package imports resolve correctly:

```bash
cd task2
python -m unittest discover -s tests -v
```
