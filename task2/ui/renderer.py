"""PyGame Battle City NES-style Renderer, Startup Menu, and HUD Sidebar."""

from __future__ import annotations

import pygame

from core.constants import (
    BASE_INITIAL_HP,
    CELL_BASE_1,
    CELL_BASE_2,
    CELL_BRICK_1,
    CELL_BRICK_3,
    CELL_STEEL,
    COLOR_BLACK,
    COLOR_DARK_GRAY,
    COLOR_FLAG_ORANGE,
    COLOR_NES_GRAY,
    COLOR_P1_MAIN,
    COLOR_P2_MAIN,
    COLOR_TEXT_DIM,
    COLOR_TEXT_LIGHT,
    COLOR_WHITE,
    TANK_INITIAL_HP,
)
from core.game_engine import CycleEvents
from core.game_state import GameState
from ui.sprites import SpriteSheet

ALGO_OPTIONS: list[tuple[str, str]] = [
    ("minimax", "Pure Minimax"),
    ("alphabeta", "Pure Alpha-Beta"),
    ("heuristic_minimax", "Heuristic Minimax"),
    ("heuristic_alphabeta", "Heuristic Alpha-Beta"),
]


class GameRenderer:
    """Renders the 2D arena on the left and the NES HUD sidebar on the right."""

    ARENA_TARGET_PX = 624
    PADDING_PX = 16
    SIDEBAR_WIDTH_PX = 292

    def __init__(self, rows: int, cols: int) -> None:
        self.rows = rows
        self.cols = cols
        self.cell_size = max(24, self.ARENA_TARGET_PX // max(rows, cols))
        self.arena_w = self.cell_size * cols
        self.arena_h = self.cell_size * rows
        self.width = self.PADDING_PX * 2 + self.arena_w + self.SIDEBAR_WIDTH_PX
        self.height = self.PADDING_PX * 2 + self.arena_h

        pygame.init()
        pygame.display.set_caption("Tank Battle AI - Battle City NES Edition")
        self.screen = pygame.display.set_mode((self.width, self.height))
        self.sprites = SpriteSheet(self.cell_size)

        self.font_title = pygame.font.SysFont("consolas", 20, bold=True)
        self.font_label = pygame.font.SysFont("consolas", 15, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 13)
        self.font_banner = pygame.font.SysFont("consolas", 30, bold=True)

        self._active_explosions: list[tuple[int, int, int]] = []
        self._active_trails: list[tuple[int, int, int, int]] = []
        self.selector_rects: dict[tuple[int, str], pygame.Rect] = {}

    def add_events(self, events: CycleEvents) -> None:
        """Register visual effects from the latest simulation cycle.

        Clears previous cycle bullet trails immediately so no ghost bullets linger.
        """
        self._active_trails = list(events.bullet_trails)
        for r, c in events.explosions:
            self._active_explosions.append((r, c, 4))

    def clear_events(self) -> None:
        """Clear all transient bullet trails and explosion animations."""
        self._active_explosions.clear()
        self._active_trails.clear()

    def handle_sidebar_click(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        """Return (player_id, delta) if a `<` or `>` algorithm arrow was clicked."""
        for (player_id, direction), rect in self.selector_rects.items():
            if rect.collidepoint(pos):
                return player_id, (-1 if direction == "prev" else 1)
        return None

    def render(
        self,
        state: GameState,
        p1_name: str,
        p2_name: str,
        p1_metrics: dict[str, float | int | str],
        p2_metrics: dict[str, float | int | str],
        paused: bool,
        speed_mult: int,
        stage_label: str = "STAGE 1",
        p1_selectable: bool = True,
        p2_selectable: bool = True,
    ) -> None:
        """Draw the complete frame: NES border, arena, entities, and HUD sidebar."""
        self.screen.fill(COLOR_NES_GRAY)

        arena_rect = pygame.Rect(
            self.PADDING_PX, self.PADDING_PX, self.arena_w, self.arena_h
        )
        pygame.draw.rect(self.screen, COLOR_BLACK, arena_rect)

        self._draw_arena(state)
        self._draw_effects()
        if state.is_terminal():
            self._draw_terminal_banner(state)

        self._draw_sidebar(
            state=state,
            p1_name=p1_name,
            p2_name=p2_name,
            p1_metrics=p1_metrics,
            p2_metrics=p2_metrics,
            paused=paused,
            speed_mult=speed_mult,
            stage_label=stage_label,
            p1_selectable=p1_selectable,
            p2_selectable=p2_selectable,
        )
        pygame.display.flip()

    def _cell_origin(self, r: int, c: int) -> tuple[int, int]:
        return (
            self.PADDING_PX + c * self.cell_size,
            self.PADDING_PX + r * self.cell_size,
        )

    def _draw_arena(self, state: GameState) -> None:
        cells = state.grid.cells
        for r in range(state.grid.rows):
            for c in range(state.grid.cols):
                cell = cells[r][c]
                if cell == 0:
                    continue
                pos = self._cell_origin(r, c)
                if CELL_BRICK_1 <= cell <= CELL_BRICK_3:
                    self.screen.blit(self.sprites.brick_sprites[cell], pos)
                elif cell == CELL_STEEL:
                    self.screen.blit(self.sprites.steel_sprite, pos)
                elif cell == CELL_BASE_1:
                    sprite = (
                        self.sprites.base_alive
                        if state.base1.hp > 0
                        else self.sprites.base_dead
                    )
                    self.screen.blit(sprite, pos)
                elif cell == CELL_BASE_2:
                    sprite = (
                        self.sprites.base_alive
                        if state.base2.hp > 0
                        else self.sprites.base_dead
                    )
                    self.screen.blit(sprite, pos)

        if state.tank1.hp > 0:
            self.screen.blit(
                self.sprites.tanks[(1, state.tank1.direction)],
                self._cell_origin(state.tank1.row, state.tank1.col),
            )
        if state.tank2.hp > 0:
            self.screen.blit(
                self.sprites.tanks[(2, state.tank2.direction)],
                self._cell_origin(state.tank2.row, state.tank2.col),
            )

        blink_on = (pygame.time.get_ticks() // 175) % 2 == 0
        bullet_sprites = self.sprites.bullets_on if blink_on else self.sprites.bullets_off
        for bullet in state.bullets:
            if (
                0 <= bullet.row < state.grid.rows
                and 0 <= bullet.col < state.grid.cols
            ):
                self.screen.blit(
                    bullet_sprites[bullet.direction],
                    self._cell_origin(bullet.row, bullet.col),
                )

    def _draw_effects(self) -> None:
        half = self.cell_size // 2
        for r0, c0, r1, c1 in self._active_trails:
            dr = 0 if r1 == r0 else (1 if r1 > r0 else -1)
            dc = 0 if c1 == c0 else (1 if c1 > c0 else -1)
            steps = max(abs(r1 - r0), abs(c1 - c0))
            for step_idx in range(steps):
                sr = r0 + dr * step_idx
                sc = c0 + dc * step_idx
                sx, sy = self._cell_origin(sr, sc)
                alpha_shade = 100 + int(120 * (step_idx + 1) / max(1, steps))
                radius = max(2, self.cell_size // 12)
                pygame.draw.circle(
                    self.screen,
                    (alpha_shade, min(255, int(alpha_shade * 0.85)), 90),
                    (sx + half, sy + half),
                    radius,
                )

        remaining_explosions = []
        for r, c, ttl in self._active_explosions:
            frame_idx = min(2, max(0, (4 - ttl) // 2))
            self.screen.blit(
                self.sprites.explosion_frames[frame_idx],
                self._cell_origin(r, c),
            )
            if ttl > 1:
                remaining_explosions.append((r, c, ttl - 1))
        self._active_explosions = remaining_explosions

    def _draw_terminal_banner(self, state: GameState) -> None:
        """Render a clean NES-style result banner over the arena when game ends."""
        winner = state.get_winner()
        if winner is None:
            return
        if winner == 1:
            msg = "PLAYER 1 WINS!"
            color = COLOR_P1_MAIN
        elif winner == 2:
            msg = "PLAYER 2 WINS!"
            color = COLOR_P2_MAIN
        else:
            msg = "DRAW GAME!"
            color = COLOR_WHITE

        overlay = pygame.Surface((self.arena_w, 72), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        y_center = self.PADDING_PX + self.arena_h // 2 - 36
        self.screen.blit(overlay, (self.PADDING_PX, y_center))
        text = self.font_banner.render(msg, True, color)
        rect = text.get_rect(
            center=(self.PADDING_PX + self.arena_w // 2, self.PADDING_PX + self.arena_h // 2)
        )
        self.screen.blit(text, rect)

    def _draw_hp_bar(
        self, x: int, y: int, width: int, current: int, maximum: int, color: tuple[int, int, int]
    ) -> None:
        pygame.draw.rect(self.screen, COLOR_DARK_GRAY, (x, y, width, 12))
        ratio = max(0.0, min(1.0, current / max(1, maximum)))
        fill_w = int(width * ratio)
        if fill_w > 0:
            pygame.draw.rect(self.screen, color, (x, y, fill_w, 12))
        pygame.draw.rect(self.screen, COLOR_WHITE, (x, y, width, 12), 1)

    def _draw_player_panel(
        self,
        player_id: int,
        x: int,
        y: int,
        w: int,
        label: str,
        icon: pygame.Surface,
        agent_name: str,
        tank_hp: int,
        base_hp: int,
        metrics: dict[str, float | int | str],
        accent: tuple[int, int, int],
        selectable: bool,
    ) -> int:
        pygame.draw.rect(self.screen, (40, 40, 40), (x, y, w, 156))
        pygame.draw.rect(self.screen, accent, (x, y, w, 156), 2)

        self.screen.blit(icon, (x + 10, y + 10))
        title = self.font_title.render(label, True, accent)
        self.screen.blit(title, (x + 40, y + 10))

        # Algorithm selector row: < Algorithm Name >
        row_y = y + 38
        if selectable:
            prev_rect = pygame.Rect(x + 8, row_y - 2, 20, 20)
            next_rect = pygame.Rect(x + w - 28, row_y - 2, 20, 20)
            self.selector_rects[(player_id, "prev")] = prev_rect
            self.selector_rects[(player_id, "next")] = next_rect

            pygame.draw.rect(self.screen, (64, 64, 64), prev_rect)
            pygame.draw.rect(self.screen, accent, prev_rect, 1)
            pygame.draw.rect(self.screen, (64, 64, 64), next_rect)
            pygame.draw.rect(self.screen, accent, next_rect, 1)

            lt = self.font_small.render("<", True, COLOR_WHITE)
            gt = self.font_small.render(">", True, COLOR_WHITE)
            self.screen.blit(lt, lt.get_rect(center=prev_rect.center))
            self.screen.blit(gt, gt.get_rect(center=next_rect.center))

            algo_surf = self.font_small.render(agent_name[:22], True, COLOR_TEXT_LIGHT)
            self.screen.blit(
                algo_surf,
                algo_surf.get_rect(center=(x + w // 2, row_y + 8)),
            )
        else:
            algo_surf = self.font_small.render(agent_name[:28], True, COLOR_TEXT_LIGHT)
            self.screen.blit(algo_surf, (x + 10, row_y))

        t_lbl = self.font_small.render(
            f"TANK HP: {max(0, tank_hp)}/{TANK_INITIAL_HP}", True, COLOR_TEXT_LIGHT
        )
        self.screen.blit(t_lbl, (x + 10, y + 63))
        self._draw_hp_bar(x + 10, y + 80, w - 20, tank_hp, TANK_INITIAL_HP, accent)

        b_lbl = self.font_small.render(
            f"BASE HP: {max(0, base_hp)}/{BASE_INITIAL_HP}", True, COLOR_TEXT_LIGHT
        )
        self.screen.blit(b_lbl, (x + 10, y + 98))
        self._draw_hp_bar(x + 10, y + 115, w - 20, base_hp, BASE_INITIAL_HP, accent)

        ms = float(metrics.get("execution_time_ms", 0.0))
        nodes = int(metrics.get("nodes_explored", 0))
        stat_surf = self.font_small.render(
            f"Time: {ms:.1f}ms | Nodes: {nodes}", True, COLOR_TEXT_DIM
        )
        self.screen.blit(stat_surf, (x + 10, y + 134))
        return y + 166

    def _draw_sidebar(
        self,
        state: GameState,
        p1_name: str,
        p2_name: str,
        p1_metrics: dict[str, float | int | str],
        p2_metrics: dict[str, float | int | str],
        paused: bool,
        speed_mult: int,
        stage_label: str,
        p1_selectable: bool,
        p2_selectable: bool,
    ) -> None:
        self.selector_rects.clear()
        sx = self.PADDING_PX * 2 + self.arena_w
        sw = self.SIDEBAR_WIDTH_PX - self.PADDING_PX
        y = self.PADDING_PX

        pygame.draw.rect(self.screen, (40, 40, 40), (sx, y, sw, 96))
        self.screen.blit(self.sprites.flag_icon, (sx + 10, y + 10))
        stage_surf = self.font_title.render(stage_label, True, COLOR_WHITE)
        self.screen.blit(stage_surf, (sx + 42, y + 12))

        cycle_surf = self.font_label.render(
            f"CYCLE: {state.cycle:03d} / {state.max_cycles:03d}", True, COLOR_TEXT_LIGHT
        )
        self.screen.blit(cycle_surf, (sx + 10, y + 44))

        status_text = "PAUSED" if paused else f"RUNNING ({speed_mult}x)"
        if state.is_terminal():
            status_text = "FINISHED"
        status_surf = self.font_small.render(f"STATUS: {status_text}", True, (234, 158, 34))
        self.screen.blit(status_surf, (sx + 10, y + 68))
        y += 108

        y = self._draw_player_panel(
            1, sx, y, sw, "1P", self.sprites.mini_tank_p1, p1_name,
            state.tank1.hp, state.base1.hp, p1_metrics, COLOR_P1_MAIN, p1_selectable,
        )
        y = self._draw_player_panel(
            2, sx, y, sw, "2P", self.sprites.mini_tank_p2, p2_name,
            state.tank2.hp, state.base2.hp, p2_metrics, COLOR_P2_MAIN, p2_selectable,
        )

        controls = [
            "CONTROLS:",
            "[SPACE]   Pause / Resume",
            "[\u2190 / \u2192]   Step -1 / +1 Cycle",
            "[R]       Restart Match",
            "[1/2/3]   Speed (1x/2x/5x)",
        ]
        cy = max(y + 6, self.height - self.PADDING_PX - len(controls) * 18 - 8)
        pygame.draw.rect(self.screen, (40, 40, 40), (sx, cy, sw, len(controls) * 18 + 10))
        for idx, line in enumerate(controls):
            color = COLOR_WHITE if idx == 0 else COLOR_TEXT_DIM
            surf = self.font_small.render(line, True, color)
            self.screen.blit(surf, (sx + 10, cy + 6 + idx * 18))
