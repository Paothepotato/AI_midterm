"""Core OOP entities for the Tank Battle game."""

from __future__ import annotations

from core.constants import (
    BASE_INITIAL_HP,
    BRICK_INITIAL_HP,
    CELL_BASE_1,
    CELL_BASE_2,
    CELL_EMPTY,
    CELL_STEEL,
    DIR_DOWN,
    DIR_UP,
    TANK_INITIAL_HP,
)


class Tank:
    """Represents a player-controlled tank on the grid."""

    __slots__ = ("player_id", "row", "col", "direction", "hp", "consecutive_fires")

    def __init__(
        self,
        player_id: int,
        row: int,
        col: int,
        direction: int,
        hp: int = TANK_INITIAL_HP,
        consecutive_fires: int = 0,
    ) -> None:
        self.player_id = player_id
        self.row = row
        self.col = col
        self.direction = direction
        self.hp = hp
        self.consecutive_fires = consecutive_fires

    def clone(self) -> Tank:
        """Return a fast copy of this tank."""
        return Tank(
            self.player_id,
            self.row,
            self.col,
            self.direction,
            self.hp,
            self.consecutive_fires,
        )

    @property
    def is_alive(self) -> bool:
        return self.hp > 0


class Base:
    """Represents a player's headquarters (Eagle) on the grid."""

    __slots__ = ("player_id", "row", "col", "hp")

    def __init__(
        self,
        player_id: int,
        row: int,
        col: int,
        hp: int = BASE_INITIAL_HP,
    ) -> None:
        self.player_id = player_id
        self.row = row
        self.col = col
        self.hp = hp

    def clone(self) -> Base:
        """Return a fast copy of this base."""
        return Base(self.player_id, self.row, self.col, self.hp)

    @property
    def is_alive(self) -> bool:
        return self.hp > 0


class Bullet:
    """Represents a projectile travelling in a straight line."""

    __slots__ = ("row", "col", "direction", "owner_id")

    def __init__(self, row: int, col: int, direction: int, owner_id: int) -> None:
        self.row = row
        self.col = col
        self.direction = direction
        self.owner_id = owner_id

    def clone(self) -> Bullet:
        """Return a fast copy of this bullet."""
        return Bullet(self.row, self.col, self.direction, self.owner_id)


class GridMap:
    """2D integer grid storing terrain, brick HP, and base cell markers."""

    __slots__ = ("rows", "cols", "cells")

    def __init__(self, rows: int, cols: int, cells: list[list[int]]) -> None:
        self.rows = rows
        self.cols = cols
        self.cells = cells

    def clone(self) -> GridMap:
        """Return a fast shallow-row copy of the 2D integer grid."""
        return GridMap(self.rows, self.cols, [row[:] for row in self.cells])

    def in_bounds(self, row: int, col: int) -> bool:
        """Check whether (row, col) is inside the grid."""
        return 0 <= row < self.rows and 0 <= col < self.cols

    def is_empty(self, row: int, col: int) -> bool:
        """Check whether (row, col) is in bounds and unoccupied by static entities."""
        return 0 <= row < self.rows and 0 <= col < self.cols and self.cells[row][col] == CELL_EMPTY

    @classmethod
    def parse_lines(
        cls,
        lines: list[str],
        tank_hp: int = TANK_INITIAL_HP,
        base_hp: int = BASE_INITIAL_HP,
    ) -> tuple[GridMap, Tank, Tank, Base, Base]:
        """Parse a text map into a GridMap and initial Tank/Base entities.

        Supported tokens (whitespace-separated):
            .  : Empty
            B  : Brick wall (3 HP)
            S  : Steel wall
            1  : Base P1
            2  : Base P2
            P1 : Tank P1 spawn (facing UP)
            P2 : Tank P2 spawn (facing DOWN)
        """
        parsed_rows = [line.strip().split() for line in lines if line.strip() and not line.strip().startswith("#")]
        if not parsed_rows:
            raise ValueError("Map data is empty.")

        rows = len(parsed_rows)
        cols = len(parsed_rows[0])
        cells: list[list[int]] = []
        tank1: Tank | None = None
        tank2: Tank | None = None
        base1: Base | None = None
        base2: Base | None = None

        for r, tokens in enumerate(parsed_rows):
            if len(tokens) != cols:
                raise ValueError(f"Inconsistent column count at row {r}: expected {cols}, got {len(tokens)}.")
            row_cells: list[int] = []
            for c, token in enumerate(tokens):
                if token == ".":
                    row_cells.append(CELL_EMPTY)
                elif token == "B":
                    row_cells.append(BRICK_INITIAL_HP)
                elif token == "S":
                    row_cells.append(CELL_STEEL)
                elif token == "1":
                    row_cells.append(CELL_BASE_1)
                    base1 = Base(1, r, c, base_hp)
                elif token == "2":
                    row_cells.append(CELL_BASE_2)
                    base2 = Base(2, r, c, base_hp)
                elif token == "P1":
                    row_cells.append(CELL_EMPTY)
                    tank1 = Tank(1, r, c, DIR_UP, tank_hp)
                elif token == "P2":
                    row_cells.append(CELL_EMPTY)
                    tank2 = Tank(2, r, c, DIR_DOWN, tank_hp)
                else:
                    raise ValueError(f"Unknown map token '{token}' at ({r}, {c}).")
            cells.append(row_cells)

        if tank1 is None or tank2 is None or base1 is None or base2 is None:
            raise ValueError("Map must contain P1, P2, Base 1 ('1'), and Base 2 ('2').")

        return cls(rows, cols, cells), tank1, tank2, base1, base2

    @classmethod
    def from_file(
        cls,
        path: str,
        tank_hp: int = TANK_INITIAL_HP,
        base_hp: int = BASE_INITIAL_HP,
    ) -> tuple[GridMap, Tank, Tank, Base, Base]:
        """Load a map from a text file."""
        with open(path, "r", encoding="utf-8") as f:
            return cls.parse_lines(f.readlines(), tank_hp=tank_hp, base_hp=base_hp)
