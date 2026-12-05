"""Unit tests for the 3-phase Tank Battle GameEngine and GameState."""

import os
import unittest

from core.constants import (
    ACTION_FIRE,
    ACTION_MOVE_DOWN,
    ACTION_MOVE_LEFT,
    ACTION_MOVE_RIGHT,
    ACTION_MOVE_UP,
    ACTION_STAY,
    BASE_INITIAL_HP,
    BRICK_INITIAL_HP,
    CELL_BRICK_1,
    CELL_BRICK_2,
    CELL_BRICK_3,
    CELL_EMPTY,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    TANK_INITIAL_HP,
    UTILITY_DRAW,
    UTILITY_LOSS,
    UTILITY_WIN,
)
from core.entities import Base, Bullet, GridMap, Tank
from core.game_engine import GameEngine
from core.game_state import GameState

MAPS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "maps")


def make_empty_state(rows: int = 13, cols: int = 13) -> GameState:
    cells = [[CELL_EMPTY for _ in range(cols)] for _ in range(rows)]
    grid = GridMap(rows, cols, cells)
    t1 = Tank(1, rows - 1, 2, DIR_UP, TANK_INITIAL_HP)
    t2 = Tank(2, 0, cols - 3, DIR_DOWN, TANK_INITIAL_HP)
    b1 = Base(1, rows - 1, cols // 2, BASE_INITIAL_HP)
    b2 = Base(2, 0, cols // 2, BASE_INITIAL_HP)
    grid.cells[b1.row][b1.col] = 5
    grid.cells[b2.row][b2.col] = 6
    return GameState(grid, t1, t2, b1, b2)


class TestGameEngine(unittest.TestCase):
    def test_load_all_maps(self) -> None:
        for name, expected_dim in (
            ("default_13x13.txt", (13, 13)),
            ("endgame_5x5.txt", (5, 5)),
            ("obstacle_13x13.txt", (13, 13)),
        ):
            state = GameState.from_map_file(os.path.join(MAPS_DIR, name))
            self.assertEqual((state.grid.rows, state.grid.cols), expected_dim)
            self.assertEqual(state.tank1.hp, TANK_INITIAL_HP)
            self.assertEqual(state.tank2.hp, TANK_INITIAL_HP)
            self.assertEqual(state.base1.hp, BASE_INITIAL_HP)
            self.assertEqual(state.base2.hp, BASE_INITIAL_HP)
            self.assertEqual(state.tank1.direction, DIR_UP)
            self.assertEqual(state.tank2.direction, DIR_DOWN)

    def test_rotate_before_blocked_move(self) -> None:
        state = make_empty_state(5, 5)
        state.tank1.row, state.tank1.col, state.tank1.direction = 0, 0, DIR_DOWN
        next_state = GameEngine.transition(state, ACTION_MOVE_UP, ACTION_STAY)
        self.assertEqual((next_state.tank1.row, next_state.tank1.col), (0, 0))
        self.assertEqual(next_state.tank1.direction, DIR_UP)

    def test_same_cell_tank_collision(self) -> None:
        state = make_empty_state(7, 7)
        state.tank1.row, state.tank1.col, state.tank1.direction = 3, 2, DIR_UP
        state.tank2.row, state.tank2.col, state.tank2.direction = 3, 4, DIR_UP

        next_state = GameEngine.transition(state, ACTION_MOVE_RIGHT, ACTION_MOVE_LEFT)
        self.assertEqual((next_state.tank1.row, next_state.tank1.col), (3, 2))
        self.assertEqual((next_state.tank2.row, next_state.tank2.col), (3, 4))
        self.assertEqual(next_state.tank1.direction, DIR_RIGHT)
        self.assertEqual(next_state.tank2.direction, DIR_LEFT)

    def test_head_on_swap_collision(self) -> None:
        state = make_empty_state(7, 7)
        state.tank1.row, state.tank1.col, state.tank1.direction = 3, 2, DIR_UP
        state.tank2.row, state.tank2.col, state.tank2.direction = 3, 3, DIR_UP

        next_state = GameEngine.transition(state, ACTION_MOVE_RIGHT, ACTION_MOVE_LEFT)
        self.assertEqual((next_state.tank1.row, next_state.tank1.col), (3, 2))
        self.assertEqual((next_state.tank2.row, next_state.tank2.col), (3, 3))
        self.assertEqual(next_state.tank1.direction, DIR_RIGHT)
        self.assertEqual(next_state.tank2.direction, DIR_LEFT)

    def test_tank_vacating_cell_allows_follow(self) -> None:
        state = make_empty_state(7, 7)
        state.tank1.row, state.tank1.col = 3, 2
        state.tank2.row, state.tank2.col = 3, 3

        next_state = GameEngine.transition(state, ACTION_MOVE_RIGHT, ACTION_MOVE_RIGHT)
        self.assertEqual((next_state.tank1.row, next_state.tank1.col), (3, 3))
        self.assertEqual((next_state.tank2.row, next_state.tank2.col), (3, 4))

    def test_instant_launch_and_rapid_fire_positions(self) -> None:
        state = make_empty_state(13, 13)
        state.tank1.row, state.tank1.col, state.tank1.direction = 11, 2, DIR_UP
        state.tank2.row, state.tank2.col = 0, 10

        # 2 consecutive FIREs allowed
        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(state.tank1.consecutive_fires, 1)
        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(state.tank1.consecutive_fires, 2)
        self.assertNotIn(ACTION_FIRE, state.get_valid_actions(1))

        # 3rd consecutive FIRE is blocked; resets counter
        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(state.tank1.consecutive_fires, 0)
        self.assertIn(ACTION_FIRE, state.get_valid_actions(1))

        # After reset, can fire again
        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(len(state.bullets), 2)
        rows = sorted(b.row for b in state.bullets)
        # Bullet 1 exited top; Bullet 2 at row 2, Bullet 4 at row 8
        self.assertEqual(rows, [2, 8])

    def test_brick_wall_three_hp_and_non_penetration(self) -> None:
        state = make_empty_state(9, 9)
        state.tank1.row, state.tank1.col, state.tank1.direction = 7, 2, DIR_UP
        state.tank2.row, state.tank2.col = 2, 2  # Directly behind the brick
        state.grid.cells[5][2] = BRICK_INITIAL_HP  # Distance 2 from tank1

        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(state.grid.cells[5][2], CELL_BRICK_2)
        self.assertEqual(len(state.bullets), 0)
        self.assertEqual(state.tank2.hp, TANK_INITIAL_HP)

        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(state.grid.cells[5][2], CELL_BRICK_1)
        self.assertEqual(state.tank2.hp, TANK_INITIAL_HP)

        # Reset consecutive_fires with STAY, then fire 3rd shot
        state = GameEngine.transition(state, ACTION_STAY, ACTION_STAY)
        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(state.grid.cells[5][2], CELL_EMPTY)
        self.assertEqual(state.tank2.hp, TANK_INITIAL_HP)

        # Now brick is gone, next shot hits tank2
        state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        # Bullet reaches row 4 in cycle 4; in cycle 5 reaches row 1 (passes through row 2)
        state = GameEngine.transition(state, ACTION_STAY, ACTION_STAY)
        self.assertEqual(state.tank2.hp, TANK_INITIAL_HP - 1)

    def test_steel_wall_indestructible(self) -> None:
        state = make_empty_state(7, 7)
        state.tank1.row, state.tank1.col, state.tank1.direction = 5, 2, DIR_UP
        state.grid.cells[3][2] = 4  # Steel wall

        for _ in range(5):
            state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(state.grid.cells[3][2], 4)
        self.assertEqual(len(state.bullets), 0)

    def test_bullets_pass_through_each_other(self) -> None:
        state = make_empty_state(9, 9)
        state.tank1.row, state.tank1.col, state.tank1.direction = 6, 1, DIR_RIGHT
        state.tank2.row, state.tank2.col, state.tank2.direction = 6, 7, DIR_LEFT

        # Both fire: b1 at col 4, b2 at col 4 (same cell!)
        state = GameEngine.transition(state, ACTION_FIRE, ACTION_FIRE)
        self.assertEqual(len(state.bullets), 2)
        cols_by_owner = {b.owner_id: b.col for b in state.bullets}
        self.assertEqual(cols_by_owner[1], 4)
        self.assertEqual(cols_by_owner[2], 4)

        # Next cycle: both continue and hit opposite tanks
        state = GameEngine.transition(state, ACTION_STAY, ACTION_STAY)
        self.assertEqual(state.tank1.hp, TANK_INITIAL_HP - 1)
        self.assertEqual(state.tank2.hp, TANK_INITIAL_HP - 1)
        self.assertEqual(len(state.bullets), 0)

    def test_movement_priority_dodges_bullet(self) -> None:
        state = make_empty_state(9, 9)
        state.tank1.row, state.tank1.col, state.tank1.direction = 6, 2, DIR_UP
        state.tank2.row, state.tank2.col, state.tank2.direction = 2, 2, DIR_DOWN
        # Existing bullet at (4, 2) heading DOWN toward tank1 at (6, 2)
        state.bullets.append(Bullet(4, 2, DIR_DOWN, 2))

        # Tank1 moves RIGHT to (6, 3) in Phase 1 -> dodges bullet in Phase 2
        next_state = GameEngine.transition(state, ACTION_MOVE_RIGHT, ACTION_STAY)
        self.assertEqual((next_state.tank1.row, next_state.tank1.col), (6, 3))
        self.assertEqual(next_state.tank1.hp, TANK_INITIAL_HP)

        # If Tank1 stayed at (6, 2), it gets hit
        hit_state = GameEngine.transition(state, ACTION_STAY, ACTION_STAY)
        self.assertEqual(hit_state.tank1.hp, TANK_INITIAL_HP - 1)

    def test_friendly_fire_on_own_base(self) -> None:
        state = make_empty_state(7, 7)
        state.tank1.row, state.tank1.col, state.tank1.direction = 6, 1, DIR_RIGHT
        # Base 1 is at (6, 3)
        next_state = GameEngine.transition(state, ACTION_FIRE, ACTION_STAY)
        self.assertEqual(next_state.base1.hp, BASE_INITIAL_HP - 1)

    def test_simultaneous_draw_and_zero_sum_utility(self) -> None:
        state = make_empty_state(9, 9)
        state.tank1.row, state.tank1.col, state.tank1.direction = 6, 2, DIR_RIGHT
        state.tank2.row, state.tank2.col, state.tank2.direction = 6, 5, DIR_LEFT
        state.tank1.hp = 1
        state.tank2.hp = 1

        next_state = GameEngine.transition(state, ACTION_FIRE, ACTION_FIRE)
        self.assertTrue(next_state.is_terminal())
        self.assertEqual(next_state.get_winner(), 0)
        self.assertEqual(next_state.get_utility(1), float(UTILITY_DRAW))
        self.assertEqual(next_state.get_utility(2), float(UTILITY_DRAW))
        self.assertEqual(next_state.get_utility(1) + next_state.get_utility(2), 0.0)

    def test_zero_sum_win_loss_and_max_cycles(self) -> None:
        state = make_empty_state(7, 7)
        state.tank2.hp = 0
        self.assertEqual(state.get_winner(), 1)
        self.assertEqual(state.get_utility(1), float(UTILITY_WIN))
        self.assertEqual(state.get_utility(2), float(UTILITY_LOSS))
        self.assertEqual(state.get_utility(1) + state.get_utility(2), 0.0)

        timeout_state = make_empty_state(7, 7)
        timeout_state.cycle = timeout_state.max_cycles
        timeout_state.tank1.hp = 5
        timeout_state.tank2.hp = 3
        self.assertTrue(timeout_state.is_terminal())
        self.assertEqual(
            timeout_state.get_utility(1) + timeout_state.get_utility(2), 0.0
        )

    def test_clone_independence(self) -> None:
        state = GameState.from_map_file(os.path.join(MAPS_DIR, "default_13x13.txt"))
        cloned = state.clone()
        cloned.grid.cells[1][1] = 0
        cloned.tank1.hp = 1
        cloned.bullets.append(Bullet(5, 5, DIR_UP, 1))

        self.assertEqual(state.grid.cells[1][1], BRICK_INITIAL_HP)
        self.assertEqual(state.tank1.hp, TANK_INITIAL_HP)
        self.assertEqual(len(state.bullets), 0)


if __name__ == "__main__":
    unittest.main()
