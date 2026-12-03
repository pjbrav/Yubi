"""Market scenarios.

A scenario is a *distribution* of environment parameters, not a fixed tape:
every (scenario, seed) pair draws fresh parameters and fresh randomness, so a
strategy cannot be tuned to a recorded path. ``random_environment`` draws from
very wide ranges and is used for the out-of-sample generalisation sweep with a
seed range disjoint from the development seeds.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass, fields, replace


@dataclass(frozen=True)
class MarketParams:
    n_steps: int = 3000
    v0: float = 10_000.0             # initial fundamental value (ticks)
    sigma: float = 1.0               # diffusive vol of fundamental (ticks/sqrt(step))
    drift: float = 0.0               # ticks/step
    jump_prob: float = 0.005         # per step
    jump_mean: float = 12.0          # mean |jump| (ticks), exponential
    # takers
    noise_rate: float = 1.2          # Poisson arrivals / step
    noise_size: float = 3.0          # mean lots (geometric)
    informed_rate: float = 0.15      # Poisson arrivals / step
    informed_edge: float = 1.0       # min edge (ticks) an informed trader needs
    informed_size: float = 4.0
    snipers: bool = True             # latency arbitrage right after jumps
    sniper_max_qty: int = 40
    momentum_rate: float = 0.0
    momentum_lookback: int = 10
    # background liquidity provider (the rest of the street)
    lp_lag: float = 0.3              # fraction of gap to fundamental closed / step
    lp_noise: float = 1.0            # LP estimation noise (ticks)
    lp_half_spread: float = 2.0
    lp_levels: int = 5
    lp_size: int = 8
    # regime switching (toxic <-> benign)
    regime_switch_prob: float = 0.0
    toxic_informed_mult: float = 4.0
    # liquidity crisis window [start, end) as fraction of the session
    crisis_start: float = -1.0
    crisis_end: float = -1.0
    crisis_jump: float = 0.0         # one-off fundamental jump at crisis start (ticks)
    crisis_lp_mult: float = 4.0      # LP spread multiplier during crisis

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "MarketParams":
        names = {f.name for f in fields(MarketParams)}
        unknown = set(d) - names
        if unknown:
            raise ValueError(f"unknown market params: {sorted(unknown)}")
        return MarketParams(**d)


def _u(rng: random.Random, lo: float, hi: float) -> float:
    return rng.uniform(lo, hi)


# Each scenario: rng -> MarketParams. Ranges, not points.
def calm(rng: random.Random, n: int) -> MarketParams:
    return MarketParams(n_steps=n, sigma=_u(rng, 0.3, 0.7), jump_prob=_u(rng, 0, 0.001),
                        informed_rate=_u(rng, 0.0, 0.05), noise_rate=_u(rng, 1.0, 2.0))


def volatile(rng: random.Random, n: int) -> MarketParams:
    return MarketParams(n_steps=n, sigma=_u(rng, 1.8, 3.0), jump_prob=_u(rng, 0.002, 0.008),
                        informed_rate=_u(rng, 0.1, 0.25), lp_half_spread=_u(rng, 2.0, 4.0))


def toxic(rng: random.Random, n: int) -> MarketParams:
    return MarketParams(n_steps=n, sigma=_u(rng, 0.8, 1.5), informed_rate=_u(rng, 0.5, 0.9),
                        informed_edge=_u(rng, 0.5, 1.5), informed_size=_u(rng, 4.0, 8.0),
                        lp_lag=_u(rng, 0.1, 0.25))


def jumpy(rng: random.Random, n: int) -> MarketParams:
    return MarketParams(n_steps=n, sigma=_u(rng, 0.5, 1.0), jump_prob=_u(rng, 0.01, 0.025),
                        jump_mean=_u(rng, 10, 30), snipers=True)


def trending(rng: random.Random, n: int) -> MarketParams:
    sgn = 1 if rng.random() < 0.5 else -1
    return MarketParams(n_steps=n, sigma=_u(rng, 0.6, 1.2), drift=sgn * _u(rng, 0.05, 0.15),
                        momentum_rate=_u(rng, 0.2, 0.5), informed_rate=_u(rng, 0.1, 0.3))


def flash_crash(rng: random.Random, n: int) -> MarketParams:
    s = _u(rng, 0.3, 0.6)
    return MarketParams(n_steps=n, sigma=_u(rng, 0.7, 1.2), crisis_start=s, crisis_end=s + _u(rng, 0.05, 0.15),
                        crisis_jump=-_u(rng, 60, 150), crisis_lp_mult=_u(rng, 3, 6),
                        momentum_rate=_u(rng, 0.2, 0.6), informed_rate=_u(rng, 0.1, 0.3))


def regime_switch(rng: random.Random, n: int) -> MarketParams:
    return MarketParams(n_steps=n, sigma=_u(rng, 0.6, 1.4), regime_switch_prob=_u(rng, 0.002, 0.01),
                        informed_rate=_u(rng, 0.05, 0.15), toxic_informed_mult=_u(rng, 4, 8))


SCENARIOS = {
    "calm": calm,
    "volatile": volatile,
    "toxic": toxic,
    "jumpy": jumpy,
    "trending": trending,
    "flash_crash": flash_crash,
    "regime_switch": regime_switch,
}


def random_environment(rng: random.Random, n: int) -> MarketParams:
    """Wide-support environment for out-of-sample tests."""
    crisis = rng.random() < 0.25
    s = _u(rng, 0.2, 0.7)
    return MarketParams(
        n_steps=n,
        sigma=_u(rng, 0.2, 3.0),
        drift=_u(rng, -0.15, 0.15) if rng.random() < 0.3 else 0.0,
        jump_prob=_u(rng, 0.0, 0.02),
        jump_mean=_u(rng, 5, 35),
        noise_rate=_u(rng, 0.5, 3.0),
        noise_size=_u(rng, 1.5, 6.0),
        informed_rate=_u(rng, 0.0, 0.9),
        informed_edge=_u(rng, 0.5, 3.0),
        informed_size=_u(rng, 2.0, 10.0),
        snipers=rng.random() < 0.7,
        momentum_rate=_u(rng, 0.0, 0.5),
        lp_lag=_u(rng, 0.1, 0.6),
        lp_noise=_u(rng, 0.3, 2.0),
        lp_half_spread=_u(rng, 1.0, 5.0),
        lp_levels=rng.randint(3, 8),
        lp_size=rng.randint(3, 15),
        regime_switch_prob=_u(rng, 0.0, 0.01) if rng.random() < 0.3 else 0.0,
        toxic_informed_mult=_u(rng, 2, 8),
        crisis_start=s if crisis else -1.0,
        crisis_end=s + _u(rng, 0.05, 0.2) if crisis else -1.0,
        crisis_jump=_u(rng, -150, 150) if crisis else 0.0,
        crisis_lp_mult=_u(rng, 2, 6),
    )



def params_for(name: str, seed: int, n_steps: int, overrides: dict | None = None) -> MarketParams:
    if name == "random":
        p = random_environment(random.Random(seed * 7919 + 17), n_steps)
    else:
        if name not in SCENARIOS:
            raise ValueError(f"unknown scenario {name!r}; known: {sorted(SCENARIOS)} + 'random'")
        p = SCENARIOS[name](random.Random(seed * 7919 + 17), n_steps)
    if overrides:
        p = replace(p, **overrides)
    return p
