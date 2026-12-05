"""Headless benchmark suite comparing all 4 adversarial search configurations."""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass

from agents.loader import create_builtin_agent
from core.constants import BASE_INITIAL_HP, MAX_CYCLES, TANK_INITIAL_HP
from core.game_engine import GameEngine
from core.game_state import GameState


@dataclass(slots=True)
class BenchmarkRow:
    algorithm: str
    scenario: str
    depth: int
    avg_time_ms: float
    total_nodes_explored: int
    win_rate: float


def run_match(
    p1_algo: str,
    p2_algo: str,
    p1_depth: int,
    p2_depth: int,
    map_path: str,
    tank_hp: int,
    base_hp: int,
    max_cycles: int,
) -> tuple[int, float, int]:
    """Run a single headless match and return (winner, p1_avg_time_ms, p1_total_nodes)."""
    state = GameState.from_map_file(
        map_path,
        max_cycles=max_cycles,
        tank_hp=tank_hp,
        base_hp=base_hp,
    )
    agent1 = create_builtin_agent(p1_algo, player_id=1, max_depth=p1_depth)
    agent2 = create_builtin_agent(p2_algo, player_id=2, max_depth=p2_depth)

    total_time_ms = 0.0
    total_nodes = 0
    moves = 0

    while not state.is_terminal():
        a1 = agent1.get_action(state)
        a2 = agent2.get_action(state)
        total_time_ms += agent1.execution_time_ms
        total_nodes += agent1.nodes_explored
        moves += 1
        state = GameEngine.transition(state, a1, a2, clone=False)

    avg_time = total_time_ms / max(1, moves)
    winner = state.get_winner()
    return (winner if winner is not None else 0), avg_time, total_nodes


def run_benchmark(
    depths: list[int],
    output_csv: str,
    include_pure_depth4: bool = False,
    full_cycles: int = 50,
) -> list[BenchmarkRow]:
    """Execute Endgame and Full-Game benchmarks and export results to CSV."""
    maps_dir = os.path.join(os.path.dirname(__file__), "maps")
    endgame_map = os.path.join(maps_dir, "endgame_5x5.txt")
    fullgame_map = os.path.join(maps_dir, "default_13x13.txt")

    results: list[BenchmarkRow] = []

    endgame_algos = [
        ("minimax", "Minimax"),
        ("alphabeta", "Alpha-Beta"),
        ("heuristic_minimax", "Heuristic Minimax"),
        ("heuristic_alphabeta", "Heuristic Alpha-Beta"),
    ]

    for depth in depths:
        for algo_key, display_name in endgame_algos:
            if not include_pure_depth4 and algo_key == "minimax" and depth >= 4:
                continue
            print(f"Running Endgame (5x5): {display_name} (depth={depth})...", flush=True)
            winner, avg_ms, total_nodes = run_match(
                p1_algo=algo_key,
                p2_algo="heuristic_alphabeta",
                p1_depth=depth,
                p2_depth=2,
                map_path=endgame_map,
                tank_hp=2,
                base_hp=2,
                max_cycles=30,
            )
            win_rate = 1.0 if winner == 1 else (0.5 if winner == 0 else 0.0)
            results.append(
                BenchmarkRow(
                    algorithm=display_name,
                    scenario="Endgame (5x5)",
                    depth=depth,
                    avg_time_ms=round(avg_ms, 3),
                    total_nodes_explored=total_nodes,
                    win_rate=win_rate,
                )
            )

    fullgame_algos = [
        ("heuristic_minimax", "Heuristic Minimax"),
        ("heuristic_alphabeta", "Heuristic Alpha-Beta"),
    ]

    for depth in depths:
        for algo_key, display_name in fullgame_algos:
            if not include_pure_depth4 and algo_key == "heuristic_minimax" and depth >= 4:
                continue
            print(f"Running Full-Game (13x13): {display_name} (depth={depth})...", flush=True)
            winner, avg_ms, total_nodes = run_match(
                p1_algo=algo_key,
                p2_algo="heuristic_alphabeta",
                p1_depth=depth,
                p2_depth=2,
                map_path=fullgame_map,
                tank_hp=TANK_INITIAL_HP,
                base_hp=BASE_INITIAL_HP,
                max_cycles=full_cycles,
            )
            win_rate = 1.0 if winner == 1 else (0.5 if winner == 0 else 0.0)
            results.append(
                BenchmarkRow(
                    algorithm=display_name,
                    scenario="Full-Game (13x13)",
                    depth=depth,
                    avg_time_ms=round(avg_ms, 3),
                    total_nodes_explored=total_nodes,
                    win_rate=win_rate,
                )
            )

    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Algorithm",
                "Scenario",
                "Depth",
                "Avg_Time_ms",
                "Total_Nodes_Explored",
                "Win_Rate",
            ]
        )
        for row in results:
            writer.writerow(
                [
                    row.algorithm,
                    row.scenario,
                    row.depth,
                    f"{row.avg_time_ms:.3f}",
                    row.total_nodes_explored,
                    f"{row.win_rate:.2f}",
                ]
            )

    return results


def print_table(rows: list[BenchmarkRow]) -> None:
    header = (
        f"{'Algorithm':<22} | {'Scenario':<19} | {'Depth':>5} | "
        f"{'Avg_Time_ms':>11} | {'Total_Nodes':>12} | {'Win_Rate':>8}"
    )
    sep = "-" * len(header)
    print(sep)
    print(header)
    print(sep)
    for r in rows:
        print(
            f"{r.algorithm:<22} | {r.scenario:<19} | {r.depth:>5} | "
            f"{r.avg_time_ms:>11.3f} | {r.total_nodes_explored:>12} | {r.win_rate:>8.2f}"
        )
    print(sep)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Tank Battle AI benchmarks.")
    parser.add_argument(
        "--depths",
        type=int,
        nargs="+",
        default=[2, 3, 4],
        help="Search depths (full cycles) to benchmark.",
    )
    parser.add_argument(
        "--output",
        default="benchmark_results.csv",
        help="Output CSV file path.",
    )
    parser.add_argument(
        "--include-unpruned-depth4",
        action="store_true",
        help="Include unpruned Minimax at depth >= 4 (slow).",
    )
    parser.add_argument(
        "--full-cycles",
        type=int,
        default=50,
        help="Max cycles for Full-Game benchmark scenarios.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = run_benchmark(
        depths=args.depths,
        output_csv=args.output,
        include_pure_depth4=args.include_unpruned_depth4,
        full_cycles=args.full_cycles,
    )
    print_table(rows)
    print(f"Saved benchmark results to {args.output}")


if __name__ == "__main__":
    main()
