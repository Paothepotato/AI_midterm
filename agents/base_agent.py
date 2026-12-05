"""Abstract base class for all Tank Battle AI agents."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod

from core.game_state import GameState


class BaseAgent(ABC):
    """Standardized competition interface for Tank Battle AI agents."""

    def __init__(
        self,
        player_id: int,
        max_depth: int = 3,
        name: str | None = None,
    ) -> None:
        if player_id not in (1, 2):
            raise ValueError(f"player_id must be 1 or 2, got {player_id}.")
        self.player_id = player_id
        self.opponent_id = 2 if player_id == 1 else 1
        self.max_depth = max_depth
        self.name = name or self.__class__.__name__

        self.execution_time_ms: float = 0.0
        self.nodes_explored: int = 0
        self.depth_reached: int = 0

    def get_action(self, state: GameState) -> str:
        """Select an action for the given state while recording search metrics."""
        self.nodes_explored = 0
        self.depth_reached = 0
        start = time.perf_counter()
        action = self.select_action(state)
        self.execution_time_ms = (time.perf_counter() - start) * 1000.0
        return action

    @abstractmethod
    def select_action(self, state: GameState) -> str:
        """Compute and return one of the 6 legal actions for the current state."""
        raise NotImplementedError

    def get_metrics(self) -> dict[str, float | int | str]:
        """Return the latest search performance metrics."""
        return {
            "agent": self.name,
            "execution_time_ms": self.execution_time_ms,
            "nodes_explored": self.nodes_explored,
            "depth_reached": self.depth_reached,
        }
