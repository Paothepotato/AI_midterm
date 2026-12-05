"""Pure Minimax and Heuristic Minimax adversarial search agents."""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.heuristic import evaluate_state, is_useful_fire, ordered_actions
from core.constants import ACTION_FIRE, ALL_ACTIONS
from core.game_engine import GameEngine
from core.game_state import GameState


class MinimaxAgent(BaseAgent):
    """Pure Minimax Search (evaluates terminal states only; returns 0 at depth cutoff)."""

    def __init__(
        self,
        player_id: int,
        max_depth: int = 3,
        name: str | None = None,
    ) -> None:
        super().__init__(
            player_id=player_id,
            max_depth=max_depth,
            name=name or "Minimax",
        )

    def _evaluate_leaf(
        self,
        state: GameState,
        root_sig: tuple[int, int, int, int, int],
    ) -> float:
        if state.is_terminal():
            return state.get_utility(self.player_id)
        return 0.0

    def _get_actions(
        self, state: GameState, active_player_id: int, use_bfs: bool = False
    ) -> list[str]:
        return ordered_actions(state, active_player_id, use_bfs=use_bfs)

    def select_action(self, state: GameState) -> str:
        actions = self._get_actions(state, self.player_id, use_bfs=True)
        best_action = actions[0] if actions else ALL_ACTIONS[0]
        best_score = float("-inf")

        self_tank = state.get_tank(self.player_id)
        opp_tank = state.get_tank(self.opponent_id)
        opp_base = state.get_base(self.opponent_id)
        root_sig = (
            self_tank.row,
            self_tank.col,
            self_tank.direction,
            opp_tank.hp,
            opp_base.hp,
        )
        useless_fire = not is_useful_fire(state, self.player_id)

        for action_max in actions:
            score = self._min_value(state, action_max, self.max_depth, root_sig)
            if isinstance(self, HeuristicMinimaxAgent) and action_max == ACTION_FIRE and useless_fire:
                score -= 2.0
            if score > best_score:
                best_score = score
                best_action = action_max

        return best_action

    def _max_value(
        self,
        state: GameState,
        depth_remaining: int,
        root_sig: tuple[int, int, int, int, int],
    ) -> float:
        self.nodes_explored += 1
        current_depth = self.max_depth - depth_remaining
        if current_depth > self.depth_reached:
            self.depth_reached = current_depth

        if depth_remaining == 0 or state.is_terminal():
            return self._evaluate_leaf(state, root_sig)

        best = float("-inf")
        for action_max in self._get_actions(state, self.player_id):
            val = self._min_value(state, action_max, depth_remaining, root_sig)
            if val > best:
                best = val
        return best

    def _min_value(
        self,
        state: GameState,
        action_max: str,
        depth_remaining: int,
        root_sig: tuple[int, int, int, int, int],
    ) -> float:
        self.nodes_explored += 1
        best = float("inf")

        for action_min in self._get_actions(state, self.opponent_id):
            if self.player_id == 1:
                next_state = GameEngine.transition(state, action_max, action_min, clone=True)
            else:
                next_state = GameEngine.transition(state, action_min, action_max, clone=True)

            val = self._max_value(next_state, depth_remaining - 1, root_sig)
            if val < best:
                best = val
        return best


class HeuristicMinimaxAgent(MinimaxAgent):
    """Depth-limited Minimax Search with multi-criteria heuristic evaluation H(s)."""

    def __init__(
        self,
        player_id: int,
        max_depth: int = 3,
        name: str | None = None,
    ) -> None:
        super().__init__(
            player_id=player_id,
            max_depth=max_depth,
            name=name or "Heuristic Minimax",
        )

    def _evaluate_leaf(
        self,
        state: GameState,
        root_sig: tuple[int, int, int, int, int],
    ) -> float:
        score = evaluate_state(state, self.player_id)
        if not state.is_terminal():
            self_tank = state.get_tank(self.player_id)
            opp_tank = state.get_tank(self.opponent_id)
            opp_base = state.get_base(self.opponent_id)
            if (
                self_tank.row == root_sig[0]
                and self_tank.col == root_sig[1]
                and self_tank.direction == root_sig[2]
                and opp_tank.hp == root_sig[3]
                and opp_base.hp == root_sig[4]
            ):
                score -= 1.5
        return score
