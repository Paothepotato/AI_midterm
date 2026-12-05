"""AI Agents package for Tank Battle."""

from agents.alphabeta_agent import AlphaBetaAgent, HeuristicAlphaBetaAgent
from agents.base_agent import BaseAgent
from agents.heuristic import evaluate_state, ordered_actions
from agents.loader import BUILTIN_AGENTS, create_builtin_agent, load_agent_from_file
from agents.minimax_agent import HeuristicMinimaxAgent, MinimaxAgent

__all__ = [
    "BUILTIN_AGENTS",
    "AlphaBetaAgent",
    "BaseAgent",
    "HeuristicAlphaBetaAgent",
    "HeuristicMinimaxAgent",
    "MinimaxAgent",
    "create_builtin_agent",
    "evaluate_state",
    "load_agent_from_file",
    "ordered_actions",
]
