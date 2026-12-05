"""Lightweight GameState representation optimized for fast cloning in search trees."""

from __future__ import annotations

from core.constants import (
    ACTION_FIRE,
    ACTION_MOVE_DOWN,
    ACTION_MOVE_LEFT,
    ACTION_MOVE_RIGHT,
    ACTION_MOVE_UP,
    ACTION_STAY,
    ALL_ACTIONS,
    BASE_INITIAL_HP,
    MAX_CYCLES,
    TANK_INITIAL_HP,
    UTILITY_DRAW,
    UTILITY_LOSS,
    UTILITY_WIN,
)

_NON_FIRE_ACTIONS = (
    ACTION_MOVE_UP,
    ACTION_MOVE_DOWN,
    ACTION_MOVE_LEFT,
    ACTION_MOVE_RIGHT,
    ACTION_STAY,
)
from core.entities import Base, Bullet, GridMap, Tank


class GameState:
    """Encapsulates the complete, PyGame-independent state of a Tank Battle match."""

    __slots__ = (
        "grid",
        "tank1",
        "tank2",
        "base1",
        "base2",
        "bullets",
        "cycle",
        "max_cycles",
    )

    def __init__(
        self,
        grid: GridMap,
        tank1: Tank,
        tank2: Tank,
        base1: Base,
        base2: Base,
        bullets: list[Bullet] | None = None,
        cycle: int = 0,
        max_cycles: int = MAX_CYCLES,
    ) -> None:
        self.grid = grid
        self.tank1 = tank1
        self.tank2 = tank2
        self.base1 = base1
        self.base2 = base2
        self.bullets = bullets if bullets is not None else []
        self.cycle = cycle
        self.max_cycles = max_cycles

    def clone(self) -> GameState:
        """Return an independent, fast manual copy of the game state."""
        return GameState(
            grid=self.grid.clone(),
            tank1=self.tank1.clone(),
            tank2=self.tank2.clone(),
            base1=self.base1.clone(),
            base2=self.base2.clone(),
            bullets=[b.clone() for b in self.bullets],
            cycle=self.cycle,
            max_cycles=self.max_cycles,
        )

    @classmethod
    def from_map_file(
        cls,
        path: str,
        max_cycles: int = MAX_CYCLES,
        tank_hp: int = TANK_INITIAL_HP,
        base_hp: int = BASE_INITIAL_HP,
    ) -> GameState:
        """Create an initial GameState from a map file."""
        grid, tank1, tank2, base1, base2 = GridMap.from_file(
            path, tank_hp=tank_hp, base_hp=base_hp
        )
        return cls(
            grid=grid,
            tank1=tank1,
            tank2=tank2,
            base1=base1,
            base2=base2,
            bullets=[],
            cycle=0,
            max_cycles=max_cycles,
        )

    def get_tank(self, player_id: int) -> Tank:
        return self.tank1 if player_id == 1 else self.tank2

    def get_base(self, player_id: int) -> Base:
        return self.base1 if player_id == 1 else self.base2

    def get_valid_actions(self, player_id: int) -> tuple[str, ...]:
        """Return legal actions for player_id (FIRE is disallowed after 2 consecutive fires)."""
        tank = self.tank1 if player_id == 1 else self.tank2
        if tank.consecutive_fires >= 2:
            return _NON_FIRE_ACTIONS
        return ALL_ACTIONS

    def is_p1_destroyed(self) -> bool:
        return self.tank1.hp <= 0 or self.base1.hp <= 0

    def is_p2_destroyed(self) -> bool:
        return self.tank2.hp <= 0 or self.base2.hp <= 0

    def is_terminal(self) -> bool:
        """Return True if either side is destroyed or MAX_CYCLES is reached."""
        return (
            self.is_p1_destroyed()
            or self.is_p2_destroyed()
            or self.cycle >= self.max_cycles
        )

    def get_winner(self) -> int | None:
        """Return 1 if P1 wins, 2 if P2 wins, 0 if draw, or None if game continues."""
        p1_dead = self.is_p1_destroyed()
        p2_dead = self.is_p2_destroyed()

        if p1_dead and p2_dead:
            return 0
        if p2_dead:
            return 1
        if p1_dead:
            return 2
        if self.cycle >= self.max_cycles:
            return 0
        return None

    def get_utility(self, player_id: int) -> float:
        """Compute the zero-sum terminal utility from player_id's perspective.

        Guarantees U(P1) + U(P2) == 0 for every terminal state.
        """
        p1_dead = self.is_p1_destroyed()
        p2_dead = self.is_p2_destroyed()

        if p1_dead and p2_dead:
            return float(UTILITY_DRAW)

        if p2_dead:
            return float(UTILITY_WIN if player_id == 1 else UTILITY_LOSS)

        if p1_dead:
            return float(UTILITY_LOSS if player_id == 1 else UTILITY_WIN)

        if self.cycle >= self.max_cycles:
            tank_diff = self.tank1.hp - self.tank2.hp
            base_diff = self.base1.hp - self.base2.hp
            score_p1 = 100.0 * tank_diff + 150.0 * base_diff
            return score_p1 if player_id == 1 else -score_p1

        return 0.0
