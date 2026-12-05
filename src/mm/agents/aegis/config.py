"""Aegis configuration.

Every parameter is *structural* (a risk preference, a half-life, a safety
bound). Nothing here is fitted to a particular scenario: market state
(volatility, order-arrival intensity, decay of fill probability with depth,
toxicity, adverse selection) is estimated online from the data the agent sees.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AegisConfig:
    # --- sizing / hard limits ---------------------------------------------------
    base_size: int = 5                  # lots per quote in benign conditions
    min_size: int = 1
    max_order_size: int = 20
    max_position: int = 100             # hard |inventory| ceiling (lots)

    # --- GLFT optimal-quote model -----------------------------------------------
    gamma: float = 0.05                 # risk aversion (per lot-tick)
    min_half_spread: float = 1.0        # ticks
    max_half_spread: float = 60.0       # ticks
    max_skew_ticks: float = 40.0        # cap on inventory skew of reservation price

    # --- online estimators ------------------------------------------------------
    vol_halflife: float = 30.0          # steps
    vol_floor: float = 0.25             # ticks / sqrt(step)
    intensity_halflife: float = 200.0   # steps
    k_min: float = 0.05
    k_max: float = 5.0
    a_min: float = 0.05
    a_max: float = 50.0
    flow_halflife: float = 8.0
    ofi_halflife: float = 8.0

    # --- fair value (microprice + short-term alpha) ---------------------------
    alpha_flow: float = 1.5             # sigmas per unit of signed-flow imbalance
    alpha_ofi: float = 0.5              # sigmas per unit of normalised OFI
    alpha_cap_sigmas: float = 3.0

    # --- adverse-selection defences -----------------------------------------------
    markout_horizon: int = 10           # steps after a fill to measure markout
    markout_halflife: float = 30.0      # in fills
    markout_coef: float = 1.0           # ticks of widening per tick of adverse markout
    markout_cap: float = 25.0
    vpin_buckets: int = 20
    vpin_bucket_min: int = 10           # lots
    vpin_baseline: float = 0.35
    vpin_coef: float = 3.0              # sigmas of widening per unit VPIN excess
    vpin_longrun_halflife: float = 1000.0  # steps; adaptive toxicity baseline
    jump_z: float = 4.0
    jump_min_ticks: float = 3.0
    jump_cooldown: int = 12             # steps of defensive mode after a jump
    jump_widen_sigmas: float = 1.5
    toxic_size_floor: float = 0.3       # min fraction of base size under toxicity

    join_touch: bool = True             # move up to the street touch when edge allows
    # Spread gate: when the street spread (own orders excluded) is narrower than
    # this many ticks, only inventory-reducing quotes are kept. At 1-2 tick
    # spreads the spread captured is below the expected adverse move
    # (measured on real Binance data; 2 -> 3 confirmed on two untouched days,
    # see docs/RESEARCH.md). 0 = off.
    min_street_spread: int = 3

    # --- execution hygiene ----------------------------------------------------------
    reprice_hysteresis: int = 1         # keep a resting quote up to N ticks *more passive*
    max_actions_per_step: int = 8
    price_band_ticks: int = 250         # fat-finger band around mid
    assume_cancel_latency: bool = True  # count cancels as live until the venue drops them
    stale_book_limit: int = 3

    # --- capital protection (kill switch) ---------------------------------------
    max_drawdown: int = 60_000          # tick-lots from peak mark-to-market
    max_loss: int = 60_000              # tick-lots absolute

    def __post_init__(self) -> None:
        if self.gamma <= 0:
            raise ValueError("gamma must be > 0")
        if not (0 < self.min_size <= self.base_size <= self.max_order_size):
            raise ValueError("require 0 < min_size <= base_size <= max_order_size")
        if self.max_position < self.base_size:
            raise ValueError("max_position must be >= base_size")
        if self.min_half_spread <= 0 or self.max_half_spread < self.min_half_spread:
            raise ValueError("bad half-spread bounds")
        if self.min_street_spread < 0:
            raise ValueError("min_street_spread must be >= 0")
        if self.markout_horizon < 1:
            raise ValueError("markout_horizon must be >= 1")
