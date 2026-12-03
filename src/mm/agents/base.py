"""Strategy interface.

A strategy is a pure decision function over an :class:`Observation`. It never
touches the exchange directly; it returns a list of actions that the hosting
environment (simulator, stdio tournament adapter, or a live gateway) executes.
This keeps the agent portable to any tournament harness.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from mm.core.types import Action, Observation


class Strategy(ABC):
    #: unique participant id on the exchange
    name: str = "strategy"
    #: hard inventory limit this strategy promises to respect (lots)
    max_position: int = 0

    @abstractmethod
    def on_observation(self, obs: Observation) -> list[Action]:
        """Return the actions to execute at this decision point."""

    def diagnostics(self) -> dict:
        """Optional internal state for reporting (never used for decisions)."""
        return {}
