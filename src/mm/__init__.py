"""Aegis: an adversarially-robust market-making agent with a deterministic
exchange simulator, adversarial order-flow generators and an evaluation harness.

All prices are integer ticks and all quantities are integer lots, so every
cash/position computation in the system is exact (no floating-point drift in
the ledger). Floats are only used for *estimates* (volatility, toxicity, fair
value), never for accounting.
"""

__version__ = "1.0.0"
