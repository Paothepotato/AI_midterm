"""Dynamic agent loader for plug-and-play external AI modules."""

from __future__ import annotations

import importlib.util
import inspect
import os
import sys
from typing import Type

from agents.alphabeta_agent import AlphaBetaAgent, HeuristicAlphaBetaAgent
from agents.base_agent import BaseAgent
from agents.minimax_agent import HeuristicMinimaxAgent, MinimaxAgent

BUILTIN_AGENTS: dict[str, Type[BaseAgent]] = {
    "minimax": MinimaxAgent,
    "alphabeta": AlphaBetaAgent,
    "heuristic_minimax": HeuristicMinimaxAgent,
    "heuristic_alphabeta": HeuristicAlphaBetaAgent,
}


def create_builtin_agent(
    algo_key: str,
    player_id: int,
    max_depth: int = 3,
) -> BaseAgent:
    """Instantiate one of the 4 built-in search agents by key."""
    normalized = algo_key.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized not in BUILTIN_AGENTS:
        valid = ", ".join(BUILTIN_AGENTS.keys())
        raise ValueError(f"Unknown built-in agent '{algo_key}'. Valid options: {valid}")
    cls = BUILTIN_AGENTS[normalized]
    return cls(player_id=player_id, max_depth=max_depth)


def load_agent_from_file(
    file_path: str,
    player_id: int,
    max_depth: int = 3,
    class_name: str | None = None,
) -> BaseAgent:
    """Dynamically import a .py file and instantiate its BaseAgent subclass.

    Args:
        file_path: Path to an external Python file defining a BaseAgent subclass.
        player_id: 1 or 2.
        max_depth: Search depth in full cycles.
        class_name: Optional explicit class name if the file defines multiple agents.
    """
    abs_path = os.path.abspath(file_path)
    if not os.path.isfile(abs_path):
        raise FileNotFoundError(f"Agent file not found: {abs_path}")

    module_name = f"external_agent_{os.path.splitext(os.path.basename(abs_path))[0]}_{player_id}"
    spec = importlib.util.spec_from_file_location(module_name, abs_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module specification from {abs_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    candidates: list[Type[BaseAgent]] = []
    for _, obj in inspect.getmembers(module, inspect.isclass):
        if (
            issubclass(obj, BaseAgent)
            and obj is not BaseAgent
            and not inspect.isabstract(obj)
            and obj.__module__ == module_name
        ):
            candidates.append(obj)

    if not candidates:
        raise ValueError(f"No concrete BaseAgent subclass found in {abs_path}")

    target_cls: Type[BaseAgent]
    if class_name is not None:
        matched = [c for c in candidates if c.__name__ == class_name]
        if not matched:
            available = ", ".join(c.__name__ for c in candidates)
            raise ValueError(
                f"Class '{class_name}' not found in {abs_path}. Available: {available}"
            )
        target_cls = matched[0]
    else:
        target_cls = candidates[0]

    sig = inspect.signature(target_cls.__init__)
    params = sig.parameters
    kwargs: dict[str, object] = {}
    if "player_id" in params:
        kwargs["player_id"] = player_id
    if "max_depth" in params:
        kwargs["max_depth"] = max_depth

    if kwargs:
        return target_cls(**kwargs)
    return target_cls(player_id)
