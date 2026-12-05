"""3-Phase Game Engine implementing exact Battle City Tank Battle rules."""

from __future__ import annotations

from dataclasses import dataclass

from core.constants import (
    ACTION_FIRE,
    ACTION_TO_DIR,
    BULLET_DAMAGE,
    BULLET_SPEED,
    CELL_BASE_1,
    CELL_BASE_2,
    CELL_BRICK_1,
    CELL_BRICK_3,
    CELL_STEEL,
    DIR_DELTAS,
)
from core.entities import Bullet, Tank
from core.game_state import GameState


@dataclass(slots=True)
class CycleEvents:
    """Visual events recorded during a single cycle for UI rendering."""

    explosions: list[tuple[int, int]]
    bullet_trails: list[tuple[int, int, int, int]]


class GameEngine:
    """Stateless 3-phase transition engine for Tank Battle."""

    @staticmethod
    def transition(
        state: GameState,
        action1: str,
        action2: str,
        clone: bool = True,
    ) -> GameState:
        """Execute one full 3-phase cycle and return the resulting GameState."""
        next_state = state.clone() if clone else state
        GameEngine._phase1_move_tanks(next_state, action1, action2)
        GameEngine._phase2_existing_bullets(next_state, events=None)
        GameEngine._phase3_fire_bullets(next_state, action1, action2, events=None)
        next_state.cycle += 1
        return next_state

    @staticmethod
    def step_with_events(
        state: GameState,
        action1: str,
        action2: str,
        clone: bool = True,
    ) -> tuple[GameState, CycleEvents]:
        """Execute one full 3-phase cycle and also return visual events for UI."""
        next_state = state.clone() if clone else state
        events = CycleEvents(explosions=[], bullet_trails=[])
        GameEngine._phase1_move_tanks(next_state, action1, action2)
        GameEngine._phase2_existing_bullets(next_state, events=events)
        GameEngine._phase3_fire_bullets(next_state, action1, action2, events=events)
        next_state.cycle += 1
        return next_state, events

    @staticmethod
    def _compute_candidate_pos(
        state: GameState, tank: Tank, action: str
    ) -> tuple[int, int]:
        """Update tank facing direction and return its candidate target cell."""
        if action not in ACTION_TO_DIR:
            return tank.row, tank.col

        new_dir = ACTION_TO_DIR[action]
        tank.direction = new_dir
        dr, dc = DIR_DELTAS[new_dir]
        nr, nc = tank.row + dr, tank.col + dc
        if state.grid.is_empty(nr, nc):
            return nr, nc
        return tank.row, tank.col

    @staticmethod
    def _phase1_move_tanks(
        state: GameState, action1: str, action2: str
    ) -> None:
        """Phase 1: Simultaneously rotate and resolve tank movement and collisions."""
        t1 = state.tank1
        t2 = state.tank2

        orig1 = (t1.row, t1.col)
        orig2 = (t2.row, t2.col)

        cand1 = GameEngine._compute_candidate_pos(state, t1, action1)
        cand2 = GameEngine._compute_candidate_pos(state, t2, action2)

        # Same-cell conflict or head-on swap conflict
        if cand1 == cand2 or (cand1 == orig2 and cand2 == orig1):
            return

        t1.row, t1.col = cand1
        t2.row, t2.col = cand2

    @staticmethod
    def _advance_bullet(
        state: GameState,
        bullet: Bullet,
        events: CycleEvents | None,
    ) -> bool:
        """Advance a bullet up to BULLET_SPEED cells, one cell at a time.

        Returns True if the bullet remains active after this cycle, False if destroyed.
        """
        dr, dc = DIR_DELTAS[bullet.direction]
        cells = state.grid.cells
        rows = state.grid.rows
        cols = state.grid.cols
        t1 = state.tank1
        t2 = state.tank2

        start_r, start_c = bullet.row, bullet.col

        for _ in range(BULLET_SPEED):
            nr = bullet.row + dr
            nc = bullet.col + dc

            if not (0 <= nr < rows and 0 <= nc < cols):
                if events is not None:
                    events.bullet_trails.append((start_r, start_c, bullet.row, bullet.col))
                return False

            bullet.row = nr
            bullet.col = nc
            cell = cells[nr][nc]

            if CELL_BRICK_1 <= cell <= CELL_BRICK_3:
                cells[nr][nc] = cell - BULLET_DAMAGE
                if events is not None:
                    events.bullet_trails.append((start_r, start_c, nr, nc))
                    events.explosions.append((nr, nc))
                return False

            if cell == CELL_STEEL:
                if events is not None:
                    events.bullet_trails.append((start_r, start_c, nr, nc))
                    events.explosions.append((nr, nc))
                return False

            if cell == CELL_BASE_1:
                state.base1.hp -= BULLET_DAMAGE
                if events is not None:
                    events.bullet_trails.append((start_r, start_c, nr, nc))
                    events.explosions.append((nr, nc))
                return False

            if cell == CELL_BASE_2:
                state.base2.hp -= BULLET_DAMAGE
                if events is not None:
                    events.bullet_trails.append((start_r, start_c, nr, nc))
                    events.explosions.append((nr, nc))
                return False

            if bullet.owner_id != 1 and nr == t1.row and nc == t1.col:
                t1.hp -= BULLET_DAMAGE
                if events is not None:
                    events.bullet_trails.append((start_r, start_c, nr, nc))
                    events.explosions.append((nr, nc))
                return False

            if bullet.owner_id != 2 and nr == t2.row and nc == t2.col:
                t2.hp -= BULLET_DAMAGE
                if events is not None:
                    events.bullet_trails.append((start_r, start_c, nr, nc))
                    events.explosions.append((nr, nc))
                return False

        if events is not None:
            events.bullet_trails.append((start_r, start_c, bullet.row, bullet.col))
        return True

    @staticmethod
    def _phase2_existing_bullets(
        state: GameState, events: CycleEvents | None
    ) -> None:
        """Phase 2: Advance all bullets that existed before this cycle."""
        if not state.bullets:
            return
        surviving: list[Bullet] = []
        for bullet in state.bullets:
            if GameEngine._advance_bullet(state, bullet, events):
                surviving.append(bullet)
        state.bullets = surviving

    @staticmethod
    def _phase3_fire_bullets(
        state: GameState,
        action1: str,
        action2: str,
        events: CycleEvents | None,
    ) -> None:
        """Phase 3: Spawn and immediately advance newly fired bullets simultaneously."""
        t1_can_fire = (
            action1 == ACTION_FIRE
            and state.tank1.hp > 0
            and state.tank1.consecutive_fires < 2
        )
        t2_can_fire = (
            action2 == ACTION_FIRE
            and state.tank2.hp > 0
            and state.tank2.consecutive_fires < 2
        )

        if t1_can_fire:
            state.tank1.consecutive_fires += 1
            b1 = Bullet(
                state.tank1.row,
                state.tank1.col,
                state.tank1.direction,
                1,
            )
            if GameEngine._advance_bullet(state, b1, events):
                state.bullets.append(b1)
        else:
            state.tank1.consecutive_fires = 0

        if t2_can_fire:
            state.tank2.consecutive_fires += 1
            b2 = Bullet(
                state.tank2.row,
                state.tank2.col,
                state.tank2.direction,
                2,
            )
            if GameEngine._advance_bullet(state, b2, events):
                state.bullets.append(b2)
        else:
            state.tank2.consecutive_fires = 0
