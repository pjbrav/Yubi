"""Language-agnostic tournament adapter: JSON-lines over stdin/stdout.

The live tournament harness's wire format is not public, so Aegis exposes the
narrowest possible contract that any harness can bridge to: one JSON object
per line in, one JSON object per line out.

Input (one line per decision point)::

    {"step": 12,
     "book": {"bids": [[px, qty], ...], "asks": [[px, qty], ...]},
     "trades": [[px, qty, "buy"|"sell"], ...],        # aggressor side
     "fills": [[fill_id, order_id, "buy"|"sell", px, qty], ...],
     "position": 0, "cash": 0,
     "open_orders": [[order_id, "buy"|"sell", px, qty], ...]}

Output::

    {"actions": [{"type": "cancel", "order_id": 7},
                 {"type": "place", "side": "buy", "price": 9998, "qty": 5,
                  "post_only": true}]}

A malformed line yields ``{"actions": [{"type": "cancel_all"}], "error": ...}``
- fail safe, never fail open.
"""

from __future__ import annotations

import json
import sys
from typing import IO

from mm.agents.aegis import AegisAgent
from mm.agents.base import Strategy
from mm.core.types import (
    BookSnapshot,
    CancelOrder,
    Observation,
    OpenOrder,
    OwnFill,
    PlaceOrder,
    Side,
    Trade,
)

_SIDE = {"buy": Side.BUY, "sell": Side.SELL, "b": Side.BUY, "s": Side.SELL}


def _side(x) -> Side:
    s = _SIDE.get(str(x).lower())
    if s is None:
        raise ValueError(f"bad side {x!r}")
    return s


def _int(x) -> int:
    if isinstance(x, bool) or not isinstance(x, int):
        raise ValueError(f"expected integer, got {x!r}")
    return x


def parse_observation(d: dict) -> Observation:
    book = d["book"]
    bids = tuple((_int(p), _int(q)) for p, q in book.get("bids", []))
    asks = tuple((_int(p), _int(q)) for p, q in book.get("asks", []))
    return Observation(
        step=_int(d["step"]),
        book=BookSnapshot(bids, asks),
        trades=tuple(Trade(_int(p), _int(q), _side(s)) for p, q, s in d.get("trades", [])),
        fills=tuple(OwnFill(_int(f), _int(o), _side(s), _int(p), _int(q))
                    for f, o, s, p, q in d.get("fills", [])),
        position=_int(d.get("position", 0)),
        cash=_int(d.get("cash", 0)),
        open_orders=tuple(OpenOrder(_int(o), _side(s), _int(p), _int(q))
                          for o, s, p, q in d.get("open_orders", [])),
    )


def encode_actions(actions) -> dict:
    out = []
    for a in actions:
        if isinstance(a, CancelOrder):
            out.append({"type": "cancel", "order_id": a.order_id})
        elif isinstance(a, PlaceOrder):
            out.append({"type": "place", "side": "buy" if a.side is Side.BUY else "sell",
                        "price": a.price, "qty": a.qty, "post_only": a.post_only})
    return {"actions": out}


def serve(inp: IO[str] = sys.stdin, out: IO[str] = sys.stdout, strategy: Strategy | None = None) -> int:
    strat = strategy or AegisAgent()
    n = 0
    for line in inp:
        line = line.strip()
        if not line:
            continue
        try:
            obs = parse_observation(json.loads(line))
            resp = encode_actions(strat.on_observation(obs))
        except Exception as e:  # fail safe
            resp = {"actions": [{"type": "cancel_all"}], "error": f"{type(e).__name__}: {e}"}
        out.write(json.dumps(resp) + "\n")
        out.flush()
        n += 1
    return n
