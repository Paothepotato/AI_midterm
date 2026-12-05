"""Procedural NES Battle City (1985) pixel-art sprite generator."""

from __future__ import annotations

import pygame

from core.constants import (
    COLOR_BASE_RED,
    COLOR_BASE_SILVER,
    COLOR_BLACK,
    COLOR_BRICK,
    COLOR_BRICK_HIGHLIGHT,
    COLOR_BRICK_MORTAR,
    COLOR_BULLET,
    COLOR_EXPLOSION,
    COLOR_FLAG_ORANGE,
    COLOR_P1_DARK,
    COLOR_P1_LIGHT,
    COLOR_P1_MAIN,
    COLOR_P2_DARK,
    COLOR_P2_LIGHT,
    COLOR_P2_MAIN,
    COLOR_STEEL_BODY,
    COLOR_STEEL_LIGHT,
    COLOR_STEEL_SHADOW,
    COLOR_WHITE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
)


class SpriteSheet:
    """Generates and caches procedural pixel-art surfaces scaled to cell_size."""

    def __init__(self, cell_size: int) -> None:
        self.cell_size = cell_size
        self.brick_sprites: dict[int, pygame.Surface] = {
            3: self._make_brick(3),
            2: self._make_brick(2),
            1: self._make_brick(1),
        }
        self.steel_sprite = self._make_steel()
        self.base_alive = self._make_eagle(alive=True)
        self.base_dead = self._make_eagle(alive=False)
        self.tanks: dict[tuple[int, int], pygame.Surface] = {}
        for pid in (1, 2):
            base_tank = self._make_tank_up(pid)
            self.tanks[(pid, DIR_UP)] = base_tank
            self.tanks[(pid, DIR_RIGHT)] = pygame.transform.rotate(base_tank, -90)
            self.tanks[(pid, DIR_DOWN)] = pygame.transform.rotate(base_tank, 180)
            self.tanks[(pid, DIR_LEFT)] = pygame.transform.rotate(base_tank, 90)

        self.bullets_on: dict[int, pygame.Surface] = {}
        self.bullets_off: dict[int, pygame.Surface] = {}
        base_bullet_on = self._make_bullet_up(bright=True)
        base_bullet_off = self._make_bullet_up(bright=False)
        for d, angle in ((DIR_UP, 0), (DIR_RIGHT, -90), (DIR_DOWN, 180), (DIR_LEFT, 90)):
            self.bullets_on[d] = (
                base_bullet_on if angle == 0 else pygame.transform.rotate(base_bullet_on, angle)
            )
            self.bullets_off[d] = (
                base_bullet_off if angle == 0 else pygame.transform.rotate(base_bullet_off, angle)
            )
        self.bullets = self.bullets_on

        self.explosion_frames = [self._make_explosion(step) for step in range(3)]
        self.mini_tank_p1 = pygame.transform.scale(self.tanks[(1, DIR_UP)], (22, 22))
        self.mini_tank_p2 = pygame.transform.scale(self.tanks[(2, DIR_UP)], (22, 22))
        self.flag_icon = self._make_flag_icon()

    def _scaled_surface(self, grid_16: pygame.Surface) -> pygame.Surface:
        return pygame.transform.scale(grid_16, (self.cell_size, self.cell_size))

    def _make_brick(self, hp: int) -> pygame.Surface:
        surf = pygame.Surface((16, 16))
        surf.fill(COLOR_BRICK_MORTAR)

        for row in range(4):
            y = row * 4
            offset = 2 if row % 2 == 1 else 0
            for col in range(-1, 4):
                x = col * 4 + offset
                rect = pygame.Rect(x, y, 3, 3)
                clipped = rect.clip(pygame.Rect(0, 0, 16, 16))
                if clipped.width > 0 and clipped.height > 0:
                    pygame.draw.rect(surf, COLOR_BRICK, clipped)
                    if clipped.width >= 2 and clipped.height >= 2:
                        surf.set_at((clipped.x, clipped.y), COLOR_BRICK_HIGHLIGHT)

        if hp == 2:
            # Cracks and chipped corners
            chips = [
                (0, 0, 4, 3),
                (12, 2, 4, 4),
                (5, 7, 3, 3),
                (2, 12, 4, 4),
                (10, 11, 3, 2),
            ]
            for cx, cy, cw, ch in chips:
                pygame.draw.rect(surf, COLOR_BLACK, (cx, cy, cw, ch))
        elif hp == 1:
            # Heavily shattered, ~1/3 remaining
            pygame.draw.rect(surf, COLOR_BLACK, (0, 0, 16, 6))
            pygame.draw.rect(surf, COLOR_BLACK, (0, 6, 5, 10))
            pygame.draw.rect(surf, COLOR_BLACK, (11, 6, 5, 10))
            pygame.draw.rect(surf, COLOR_BLACK, (5, 13, 6, 3))

        return self._scaled_surface(surf)

    def _make_steel(self) -> pygame.Surface:
        surf = pygame.Surface((16, 16))
        surf.fill(COLOR_BLACK)
        for qy in (0, 8):
            for qx in (0, 8):
                pygame.draw.rect(surf, COLOR_STEEL_BODY, (qx, qy, 8, 8))
                pygame.draw.line(surf, COLOR_STEEL_SHADOW, (qx + 7, qy), (qx + 7, qy + 7))
                pygame.draw.line(surf, COLOR_STEEL_SHADOW, (qx, qy + 7), (qx + 7, qy + 7))
                pygame.draw.rect(surf, COLOR_STEEL_LIGHT, (qx + 2, qy + 2, 4, 4))
                pygame.draw.line(surf, COLOR_STEEL_LIGHT, (qx, qy), (qx + 6, qy))
                pygame.draw.line(surf, COLOR_STEEL_LIGHT, (qx, qy), (qx, qy + 6))
        return self._scaled_surface(surf)

    def _make_tank_up(self, player_id: int) -> pygame.Surface:
        if player_id == 1:
            main, light, dark = COLOR_P1_MAIN, COLOR_P1_LIGHT, COLOR_P1_DARK
        else:
            main, light, dark = COLOR_P2_MAIN, COLOR_P2_LIGHT, COLOR_P2_DARK

        surf = pygame.Surface((16, 16), pygame.SRCALPHA)
        # Left and right treads with horizontal grooves
        for tx in (1, 11):
            pygame.draw.rect(surf, dark, (tx, 2, 4, 13))
            pygame.draw.rect(surf, main, (tx + 1, 3, 2, 11))
            for ty in range(3, 15, 2):
                pygame.draw.line(surf, dark, (tx, ty), (tx + 3, ty))

        # Hull
        pygame.draw.rect(surf, dark, (4, 4, 8, 10))
        pygame.draw.rect(surf, main, (5, 5, 6, 8))
        pygame.draw.line(surf, light, (5, 5), (10, 5))

        # Turret
        pygame.draw.rect(surf, dark, (5, 6, 6, 6))
        pygame.draw.rect(surf, light, (6, 7, 4, 4))
        pygame.draw.rect(surf, main, (7, 8, 2, 2))

        # Gun barrel pointing UP
        pygame.draw.rect(surf, dark, (7, 0, 2, 7))
        pygame.draw.line(surf, light, (7, 0), (7, 6))
        return self._scaled_surface(surf)

    def _make_eagle(self, alive: bool) -> pygame.Surface:
        surf = pygame.Surface((16, 16))
        surf.fill(COLOR_BLACK)
        if alive:
            # Eagle silhouette in Battle City style
            pygame.draw.polygon(
                surf,
                COLOR_BASE_SILVER,
                [(8, 2), (10, 4), (14, 4), (13, 8), (10, 10), (12, 14), (4, 14), (6, 10), (3, 8), (2, 4), (6, 4)],
            )
            pygame.draw.rect(surf, COLOR_WHITE, (7, 3, 2, 8))
            pygame.draw.rect(surf, COLOR_BASE_RED, (6, 6, 4, 4))
            pygame.draw.line(surf, COLOR_WHITE, (3, 5), (5, 7))
            pygame.draw.line(surf, COLOR_WHITE, (12, 5), (10, 7))
        else:
            # Destroyed base: rubble + white flag
            pygame.draw.rect(surf, (80, 80, 80), (2, 10, 12, 4))
            pygame.draw.rect(surf, (50, 50, 50), (4, 12, 8, 3))
            pygame.draw.line(surf, COLOR_WHITE, (7, 3), (7, 12))
            pygame.draw.rect(surf, COLOR_WHITE, (8, 3, 5, 3))
        return self._scaled_surface(surf)

    def _make_bullet_up(self, bright: bool = True) -> pygame.Surface:
        surf = pygame.Surface((16, 16), pygame.SRCALPHA)
        if bright:
            # Halo in #FC9838 + bright #FFFFFF core
            pygame.draw.polygon(
                surf,
                (252, 152, 56),
                [(8, 2), (11, 7), (10, 13), (6, 13), (5, 7)],
            )
            pygame.draw.polygon(
                surf,
                COLOR_BULLET,
                [(8, 3), (10, 7), (9, 12), (7, 12), (6, 7)],
            )
        else:
            # Dim / smaller silver-gray #BCBCBC core for pulsing effect
            pygame.draw.polygon(
                surf,
                (188, 188, 188),
                [(8, 4), (9, 7), (9, 11), (7, 11), (7, 7)],
            )
        return self._scaled_surface(surf)

    def _make_explosion(self, step: int) -> pygame.Surface:
        surf = pygame.Surface((16, 16), pygame.SRCALPHA)
        radii = [(6, 4, 2), (7, 5, 3), (5, 3, 1)][step]
        cx, cy = 8, 8
        for r, color in zip(radii, reversed(COLOR_EXPLOSION)):
            pts = [
                (cx, cy - r),
                (cx + r // 2, cy - r // 2),
                (cx + r, cy),
                (cx + r // 2, cy + r // 2),
                (cx, cy + r),
                (cx - r // 2, cy + r // 2),
                (cx - r, cy),
                (cx - r // 2, cy - r // 2),
            ]
            pygame.draw.polygon(surf, color, pts)
        return self._scaled_surface(surf)

    def _make_flag_icon(self) -> pygame.Surface:
        surf = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.rect(surf, COLOR_WHITE, (4, 2, 2, 20))
        pygame.draw.polygon(surf, COLOR_FLAG_ORANGE, [(6, 3), (20, 8), (6, 13)])
        pygame.draw.rect(surf, COLOR_BLACK, (2, 20, 8, 2))
        return surf
