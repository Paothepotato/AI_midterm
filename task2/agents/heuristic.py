"""Multi-criteria zero-sum heuristic with BFS weighted pathfinding and move ordering."""

from __future__ import annotations

from functools import lru_cache
import heapq

from core.constants import (
    ACTION_FIRE,
    ACTION_MOVE_DOWN,
    ACTION_MOVE_LEFT,
    ACTION_MOVE_RIGHT,
    ACTION_MOVE_UP,
    ACTION_STAY,
    ACTION_TO_DIR,
    CELL_BASE_1,
    CELL_BASE_2,
    CELL_BRICK_1,
    CELL_BRICK_3,
    CELL_STEEL,
    DIR_DELTAS,
)
from core.entities import Bullet, Tank
from core.game_state import GameState

_STATIC_MOVE_PRIORITY = (
    ACTION_MOVE_UP,
    ACTION_MOVE_DOWN,
    ACTION_MOVE_LEFT,
    ACTION_MOVE_RIGHT,
)

_INF = 9999


@lru_cache(maxsize=4096)
def _bfs_weighted_cached(
    cells_tuple: tuple[tuple[int, ...], ...],
    rows: int,
    cols: int,
    start_r: int,
    start_c: int,
    target_base_idx: int,
    target_tank_idx: int,
    own_base_cell: int,
) -> tuple[int, int]:
    total = rows * cols
    start_idx = start_r * cols + start_c

    dist_base = 0 if start_idx == target_base_idx else _INF
    dist_tank = 0 if start_idx == target_tank_idx else _INF
    if dist_base != _INF and dist_tank != _INF:
        return dist_base, dist_tank

    dist = [_INF] * total
    dist[start_idx] = 0
    pq: list[tuple[int, int]] = [(0, start_idx)]

    while pq:
        d, idx = heapq.heappop(pq)
        if d > dist[idx]:
            continue

        if idx == target_base_idx:
            dist_base = d
        if idx == target_tank_idx:
            dist_tank = d
        if dist_base != _INF and dist_tank != _INF:
            break

        r, c = divmod(idx, cols)
        if r > 0:
            nidx = idx - cols
            cell = cells_tuple[r - 1][c]
            if cell != CELL_STEEL and cell != own_base_cell:
                nd = d + (1 + cell if 1 <= cell <= 3 else 1)
                if nd < dist[nidx]:
                    dist[nidx] = nd
                    heapq.heappush(pq, (nd, nidx))
        if r + 1 < rows:
            nidx = idx + cols
            cell = cells_tuple[r + 1][c]
            if cell != CELL_STEEL and cell != own_base_cell:
                nd = d + (1 + cell if 1 <= cell <= 3 else 1)
                if nd < dist[nidx]:
                    dist[nidx] = nd
                    heapq.heappush(pq, (nd, nidx))
        if c > 0:
            nidx = idx - 1
            cell = cells_tuple[r][c - 1]
            if cell != CELL_STEEL and cell != own_base_cell:
                nd = d + (1 + cell if 1 <= cell <= 3 else 1)
                if nd < dist[nidx]:
                    dist[nidx] = nd
                    heapq.heappush(pq, (nd, nidx))
        if c + 1 < cols:
            nidx = idx + 1
            cell = cells_tuple[r][c + 1]
            if cell != CELL_STEEL and cell != own_base_cell:
                nd = d + (1 + cell if 1 <= cell <= 3 else 1)
                if nd < dist[nidx]:
                    dist[nidx] = nd
                    heapq.heappush(pq, (nd, nidx))

    return dist_base, dist_tank


def bfs_weighted_distances(
    state: GameState,
    start_r: int,
    start_c: int,
    player_id: int,
) -> tuple[int, int]:
    """Compute shortest weighted path costs from (start_r, start_c) to Enemy Base and Enemy Tank.

    Costs:
        - Empty cell / target cell: 1
        - Brick Wall: 1 + brick_hp (2..4)
        - Steel Wall / Own Base / Out of bounds: impassable
    """
    opp_id = 2 if player_id == 1 else 1
    opp_base = state.get_base(opp_id)
    opp_tank = state.get_tank(opp_id)
    own_base_cell = CELL_BASE_1 if player_id == 1 else CELL_BASE_2

    rows = state.grid.rows
    cols = state.grid.cols
    cells_tuple = tuple(tuple(row) for row in state.grid.cells)
    target_base_idx = opp_base.row * cols + opp_base.col
    target_tank_idx = opp_tank.row * cols + opp_tank.col

    return _bfs_weighted_cached(
        cells_tuple,
        rows,
        cols,
        start_r,
        start_c,
        target_base_idx,
        target_tank_idx,
        own_base_cell,
    )


def _raycast_target(state: GameState, player_id: int) -> tuple[str, int, int, int]:
    """Cast a ray along the tank's facing direction.

    Returns (hit_kind, dist, hit_r, hit_c) where hit_kind is one of:
        'OPP_TANK', 'OPP_BASE', 'BRICK', 'OWN_BASE', 'STEEL', 'BOUNDARY'.
    """
    tank = state.get_tank(player_id)
    opp_id = 2 if player_id == 1 else 1
    opp_tank = state.get_tank(opp_id)
    opp_base_cell = CELL_BASE_1 if opp_id == 1 else CELL_BASE_2
    own_base_cell = CELL_BASE_1 if player_id == 1 else CELL_BASE_2

    dr, dc = DIR_DELTAS[tank.direction]
    rows, cols = state.grid.rows, state.grid.cols
    cells = state.grid.cells

    r, c = tank.row, tank.col
    steps = 0
    while True:
        r += dr
        c += dc
        steps += 1
        if not (0 <= r < rows and 0 <= c < cols):
            return ("BOUNDARY", steps, r, c)
        if r == opp_tank.row and c == opp_tank.col:
            return ("OPP_TANK", steps, r, c)
        cell = cells[r][c]
        if cell == opp_base_cell:
            return ("OPP_BASE", steps, r, c)
        if cell == own_base_cell:
            return ("OWN_BASE", steps, r, c)
        if cell == CELL_STEEL:
            return ("STEEL", steps, r, c)
        if CELL_BRICK_1 <= cell <= CELL_BRICK_3:
            return ("BRICK", steps, r, c)


def is_useful_fire(state: GameState, player_id: int) -> bool:
    """Return True if firing now hits an enemy tank/base or a strategic brick wall."""
    hit_kind, dist, hr, hc = _raycast_target(state, player_id)
    if hit_kind in ("OPP_TANK", "OPP_BASE"):
        return True
    if hit_kind != "BRICK":
        return False

    # Brick is strategic if it lies along the axis toward enemy base/tank or blocks progress
    tank = state.get_tank(player_id)
    opp_id = 2 if player_id == 1 else 1
    opp_base = state.get_base(opp_id)
    opp_tank = state.get_tank(opp_id)

    dr, dc = DIR_DELTAS[tank.direction]
    # Check if firing direction moves closer to either enemy base or enemy tank
    toward_base = (opp_base.row - tank.row) * dr + (opp_base.col - tank.col) * dc > 0
    toward_tank = (opp_tank.row - tank.row) * dr + (opp_tank.col - tank.col) * dc > 0
    aligned_base = (dr != 0 and tank.col == opp_base.col) or (dc != 0 and tank.row == opp_base.row)
    aligned_tank = (dr != 0 and tank.col == opp_tank.col) or (dc != 0 and tank.row == opp_tank.row)

    if aligned_base or aligned_tank:
        return True
    if dist <= 3 and (toward_base or toward_tank):
        return True
    return False


def _bullet_threat_score(state: GameState, player_id: int) -> float:
    """Compute danger penalty for bullets threatening player_id's tank or base."""
    tank = state.get_tank(player_id)
    base = state.get_base(player_id)
    cells = state.grid.cells
    rows = state.grid.rows
    cols = state.grid.cols
    threat = 0.0

    for bullet in state.bullets:
        if bullet.owner_id == player_id:
            continue
        dr, dc = DIR_DELTAS[bullet.direction]

        if (dr != 0 and bullet.col == tank.col) or (dc != 0 and bullet.row == tank.row):
            dist = (tank.row - bullet.row) * dr + (tank.col - bullet.col) * dc
            if 0 < dist <= 6 and _path_clear(cells, rows, cols, bullet, dist):
                threat += 180.0 / (dist + 1.0)

        if (dr != 0 and bullet.col == base.col) or (dc != 0 and bullet.row == base.row):
            dist = (base.row - bullet.row) * dr + (base.col - bullet.col) * dc
            if 0 < dist <= 6 and _path_clear(cells, rows, cols, bullet, dist):
                threat += 220.0 / (dist + 1.0)

    return threat


def _path_clear(
    cells: list[list[int]],
    rows: int,
    cols: int,
    bullet: Bullet,
    steps: int,
) -> bool:
    """Return True if no static wall blocks the bullet before reaching `steps`."""
    dr, dc = DIR_DELTAS[bullet.direction]
    r, c = bullet.row, bullet.col
    for _ in range(steps - 1):
        r += dr
        c += dc
        if not (0 <= r < rows and 0 <= c < cols):
            return False
        if cells[r][c] != 0:
            return False
    return True


def _player_potential(state: GameState, player_id: int) -> float:
    """Compute one-sided positional and tactical potential for player_id."""
    tank = state.get_tank(player_id)
    base = state.get_base(player_id)

    score = 500.0 * tank.hp + 450.0 * base.hp

    dist_base, dist_tank = bfs_weighted_distances(state, tank.row, tank.col, player_id)
    score -= 15.0 * dist_base + 8.0 * dist_tank

    hit_kind, _, _, _ = _raycast_target(state, player_id)
    if hit_kind == "OPP_BASE":
        score += 130.0
    elif hit_kind == "OPP_TANK":
        score += 110.0
    elif hit_kind == "BRICK" and is_useful_fire(state, player_id):
        score += 35.0
    elif hit_kind in ("STEEL", "BOUNDARY", "OWN_BASE"):
        # Discourage staring into steel walls or boundaries without penalizing normal movement
        score -= 2.0

    score -= _bullet_threat_score(state, player_id)
    return score


def evaluate_state(state: GameState, player_id: int) -> float:
    """Zero-sum heuristic evaluation H(s) from player_id's perspective.

    Satisfies evaluate_state(s, 1) + evaluate_state(s, 2) == 0.
    """
    if state.is_terminal():
        return state.get_utility(player_id)

    opp_id = 2 if player_id == 1 else 1
    return _player_potential(state, player_id) - _player_potential(state, opp_id)


def ordered_actions(
    state: GameState,
    player_id: int,
    use_bfs: bool = False,
) -> list[str]:
    """Return valid actions in deterministic priority / move-ordering order.

    Order:
        1. Valid moves that reduce distance to target (BFS at root, Manhattan in tree)
        2. FIRE (only if allowed and raycast hits enemy or strategic brick)
        3. Remaining valid passable moves
        4. Blocked moves (rotation only)
        5. STAY
        6. FIRE (if allowed but hits steel wall / boundary / own base)
    """
    valid_actions = state.get_valid_actions(player_id)
    can_fire = ACTION_FIRE in valid_actions
    tank = state.get_tank(player_id)
    opp_id = 2 if player_id == 1 else 1
    opp_tank = state.get_tank(opp_id)
    opp_base = state.get_base(opp_id)

    if use_bfs:
        cur_base_d, cur_tank_d = bfs_weighted_distances(state, tank.row, tank.col, player_id)
        cur_score = cur_base_d * 2 + cur_tank_d
    else:
        cur_score = (
            abs(tank.row - opp_base.row) + abs(tank.col - opp_base.col)
        ) * 2 + (abs(tank.row - opp_tank.row) + abs(tank.col - opp_tank.col))

    reducing_moves: list[tuple[int, int, str]] = []
    other_passable_moves: list[tuple[int, int, str]] = []
    blocked_moves: list[tuple[int, str]] = []

    for idx, action in enumerate(_STATIC_MOVE_PRIORITY):
        direction = ACTION_TO_DIR[action]
        dr, dc = DIR_DELTAS[direction]
        nr, nc = tank.row + dr, tank.col + dc
        if state.grid.is_empty(nr, nc):
            if use_bfs:
                nb_d, nt_d = bfs_weighted_distances(state, nr, nc, player_id)
                new_score = nb_d * 2 + nt_d
            else:
                new_score = (
                    abs(nr - opp_base.row) + abs(nc - opp_base.col)
                ) * 2 + (abs(nr - opp_tank.row) + abs(nc - opp_tank.col))
            if new_score < cur_score:
                reducing_moves.append((new_score, idx, action))
            else:
                other_passable_moves.append((new_score, idx, action))
        else:
            blocked_moves.append((idx, action))

    reducing_moves.sort()
    other_passable_moves.sort()

    ordered: list[str] = [item[2] for item in reducing_moves]
    useful_fire = can_fire and is_useful_fire(state, player_id)
    if useful_fire:
        ordered.append(ACTION_FIRE)
    ordered.extend(item[2] for item in other_passable_moves)
    ordered.extend(item[1] for item in blocked_moves)
    ordered.append(ACTION_STAY)
    if can_fire and not useful_fire:
        ordered.append(ACTION_FIRE)

    return ordered
