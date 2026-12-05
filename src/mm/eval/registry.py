"""Name -> strategy factory. Ablations isolate each Aegis component."""

from __future__ import annotations

from collections.abc import Callable

from mm.agents.aegis import AegisAgent, AegisConfig
from mm.agents.base import Strategy
from mm.agents.baselines import ASMM, GLFTGridMM, NaiveMM, TouchMM

Factory = Callable[[int], Strategy]  # n_steps -> strategy

REGISTRY: dict[str, Factory] = {
    "aegis": lambda n: AegisAgent(name="aegis"),
    "naive": lambda n: NaiveMM(name="naive"),
    "avellaneda": lambda n: ASMM(name="avellaneda", session_steps=n),
    "touch": lambda n: TouchMM(name="touch"),
    "glft_grid": lambda n: GLFTGridMM(name="glft_grid"),   # hftbacktest's published example
    # ablations: remove one defence at a time
    "aegis_no_toxicity": lambda n: AegisAgent(
        AegisConfig(markout_coef=0.0, vpin_coef=0.0, jump_widen_sigmas=0.0, toxic_size_floor=1.0),
        name="aegis_no_toxicity"),
    "aegis_no_alpha": lambda n: AegisAgent(
        AegisConfig(alpha_flow=0.0, alpha_ofi=0.0), name="aegis_no_alpha"),
    "aegis_no_join": lambda n: AegisAgent(AegisConfig(join_touch=False), name="aegis_no_join"),
    "aegis_no_gate": lambda n: AegisAgent(AegisConfig(min_street_spread=0), name="aegis_no_gate"),
}


def make(name: str, n_steps: int) -> Strategy:
    if name not in REGISTRY:
        raise ValueError(f"unknown strategy {name!r}; known: {sorted(REGISTRY)}")
    return REGISTRY[name](n_steps)
