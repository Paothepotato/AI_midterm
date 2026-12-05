"""Main entry point for running the Tank Battle AI game with PyGame UI."""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass

import pygame

from agents.base_agent import BaseAgent
from agents.loader import BUILTIN_AGENTS, create_builtin_agent, load_agent_from_file
from core.constants import BASE_INITIAL_HP, MAX_CYCLES, TANK_INITIAL_HP
from core.game_engine import GameEngine
from core.game_state import GameState
from ui.renderer import ALGO_OPTIONS, GameRenderer


@dataclass(slots=True)
class HistorySnapshot:
    """Stores a single cycle's GameState and AI metrics for step-back/forward."""

    state: GameState
    p1_metrics: dict[str, float | int | str]
    p2_metrics: dict[str, float | int | str]


def build_agent(
    algo: str,
    file_path: str | None,
    class_name: str | None,
    player_id: int,
    depth: int,
) -> BaseAgent:
    """Create either a built-in agent or a dynamically imported external agent."""
    if file_path:
        return load_agent_from_file(
            file_path=file_path,
            player_id=player_id,
            max_depth=depth,
            class_name=class_name,
        )
    return create_builtin_agent(algo, player_id=player_id, max_depth=depth)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tank Battle AI (Battle City NES Style) - Adversarial Search"
    )
    parser.add_argument(
        "--map",
        default=os.path.join("maps", "default_13x13.txt"),
        help="Path to the map file.",
    )
    parser.add_argument(
        "--p1",
        default="heuristic_alphabeta",
        choices=list(BUILTIN_AGENTS.keys()),
        help="Built-in algorithm for Player 1.",
    )
    parser.add_argument(
        "--p2",
        default="heuristic_minimax",
        choices=list(BUILTIN_AGENTS.keys()),
        help="Built-in algorithm for Player 2.",
    )
    parser.add_argument("--p1-file", default=None, help="External .py file for P1 agent.")
    parser.add_argument("--p2-file", default=None, help="External .py file for P2 agent.")
    parser.add_argument("--p1-class", default=None, help="Optional class name in P1 file.")
    parser.add_argument("--p2-class", default=None, help="Optional class name in P2 file.")
    parser.add_argument("--depth", type=int, default=3, help="Search depth (full cycles).")
    parser.add_argument("--tank-hp", type=int, default=TANK_INITIAL_HP, help="Initial tank HP.")
    parser.add_argument("--base-hp", type=int, default=BASE_INITIAL_HP, help="Initial base HP.")
    parser.add_argument("--max-cycles", type=int, default=MAX_CYCLES, help="Max game cycles.")
    parser.add_argument("--paused", action="store_true", help="Start in paused mode.")
    return parser.parse_args()


def _algo_index(algo_key: str) -> int:
    keys = [k for k, _ in ALGO_OPTIONS]
    return keys.index(algo_key) if algo_key in keys else 3


def main() -> None:
    args = parse_args()

    p1_idx = _algo_index(args.p1)
    p2_idx = _algo_index(args.p2)
    p1_selectable = args.p1_file is None
    p2_selectable = args.p2_file is None

    initial_state = GameState.from_map_file(
        args.map,
        max_cycles=args.max_cycles,
        tank_hp=args.tank_hp,
        base_hp=args.base_hp,
    )
    renderer = GameRenderer(initial_state.grid.rows, initial_state.grid.cols)

    def make_agents() -> tuple[BaseAgent, BaseAgent]:
        a1 = build_agent(ALGO_OPTIONS[p1_idx][0], args.p1_file, args.p1_class, 1, args.depth)
        a2 = build_agent(ALGO_OPTIONS[p2_idx][0], args.p2_file, args.p2_class, 2, args.depth)
        return a1, a2

    def reset_match() -> tuple[GameState, BaseAgent, BaseAgent, list[HistorySnapshot], int]:
        st = GameState.from_map_file(
            args.map,
            max_cycles=args.max_cycles,
            tank_hp=args.tank_hp,
            base_hp=args.base_hp,
        )
        a1, a2 = make_agents()
        snap = HistorySnapshot(st.clone(), a1.get_metrics(), a2.get_metrics())
        renderer.clear_events()
        return st, a1, a2, [snap], 0

    state, agent1, agent2, history, history_idx = reset_match()
    clock = pygame.time.Clock()

    paused = args.paused
    speed_mult = 1
    speed_intervals_ms = {1: 350, 2: 175, 5: 70}
    last_step_time = pygame.time.get_ticks()

    running = True
    while running:
        step_forward_req = False
        step_backward_req = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_RIGHT:
                    paused = True
                    step_forward_req = True
                elif event.key == pygame.K_LEFT:
                    paused = True
                    step_backward_req = True
                elif event.key == pygame.K_r:
                    state, agent1, agent2, history, history_idx = reset_match()
                    last_step_time = pygame.time.get_ticks()
                elif event.key == pygame.K_1:
                    speed_mult = 1
                elif event.key == pygame.K_2:
                    speed_mult = 2
                elif event.key == pygame.K_3:
                    speed_mult = 5
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clicked = renderer.handle_sidebar_click(event.pos)
                if clicked is not None:
                    pid, delta = clicked
                    if pid == 1 and p1_selectable:
                        p1_idx = (p1_idx + delta) % len(ALGO_OPTIONS)
                        agent1 = build_agent(
                            ALGO_OPTIONS[p1_idx][0], None, None, 1, args.depth
                        )
                        history = history[: history_idx + 1]
                    elif pid == 2 and p2_selectable:
                        p2_idx = (p2_idx + delta) % len(ALGO_OPTIONS)
                        agent2 = build_agent(
                            ALGO_OPTIONS[p2_idx][0], None, None, 2, args.depth
                        )
                        history = history[: history_idx + 1]

        if step_backward_req and history_idx > 0:
            history_idx -= 1
            snap = history[history_idx]
            state = snap.state.clone()
            renderer.clear_events()

        now = pygame.time.get_ticks()
        auto_step = not paused and now - last_step_time >= speed_intervals_ms[speed_mult]

        if step_forward_req or auto_step:
            if history_idx + 1 < len(history):
                history_idx += 1
                snap = history[history_idx]
                state = snap.state.clone()
                renderer.clear_events()
                last_step_time = pygame.time.get_ticks()
            elif not state.is_terminal():
                action1 = agent1.get_action(state)
                action2 = agent2.get_action(state)
                state, events = GameEngine.step_with_events(state, action1, action2)
                renderer.add_events(events)
                history.append(
                    HistorySnapshot(
                        state.clone(),
                        agent1.get_metrics(),
                        agent2.get_metrics(),
                    )
                )
                history_idx = len(history) - 1
                last_step_time = pygame.time.get_ticks()

        cur_snap = history[history_idx]
        renderer.render(
            state=state,
            p1_name=ALGO_OPTIONS[p1_idx][1] if p1_selectable else agent1.name,
            p2_name=ALGO_OPTIONS[p2_idx][1] if p2_selectable else agent2.name,
            p1_metrics=cur_snap.p1_metrics,
            p2_metrics=cur_snap.p2_metrics,
            paused=paused,
            speed_mult=speed_mult,
            stage_label="STAGE 1",
            p1_selectable=p1_selectable,
            p2_selectable=p2_selectable,
        )

        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
