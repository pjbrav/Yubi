"""Real-market tapes: loading and slicing the files built by
``scripts/fetch_binance.py``.

A tape is the exogenous market: top-of-book states and trade prints, in
integer ticks and integer exchange quantity steps, with times in ms from the
window start. Strategies replayed against it cannot move it (see engine.py).
"""

from __future__ import annotations

import gzip
import json
import statistics
from dataclasses import dataclass
from pathlib import Path

BOOK, TRADE = 0, 1


@dataclass(frozen=True, slots=True)
class Tape:
    meta: dict
    # (t_ms, BOOK, bid, bid_qty, ask, ask_qty) | (t_ms, TRADE, price, qty, aggressor)
    events: tuple[tuple[int, ...], ...]
    t_start: int
    t_end: int

    @property
    def label(self) -> str:
        m = self.meta
        return f"{m['symbol']} {m['date']} {m['start_utc']}+{self.t_start // 60000}m"


def load(path: str | Path) -> Tape:
    with gzip.open(path, "rt", encoding="ascii") as fh:
        first = fh.readline()
        if not first.startswith("# "):
            raise ValueError(f"{path}: missing JSON header")
        meta = json.loads(first[2:])
        events: list[tuple[int, ...]] = []
        last_t = -1
        for line in fh:
            parts = line.rstrip("\n").split(",")
            if not parts or parts == [""]:
                continue
            kind = parts[0]
            vals = tuple(int(x) for x in parts[1:])
            if kind == "B":
                t, bid, bq, ask, aq = vals
                if not (0 < bid < ask) or bq < 0 or aq < 0:
                    continue  # crossed/locked or empty snapshots are dropped, never repaired
                events.append((t, BOOK, bid, bq, ask, aq))
            elif kind == "T":
                t, px, q, agg = vals
                if px <= 0 or q <= 0 or agg not in (1, -1):
                    raise ValueError(f"{path}: bad trade row {line!r}")
                events.append((t, TRADE, px, q, agg))
            else:
                raise ValueError(f"{path}: unknown row kind {kind!r}")
            if t < last_t:
                raise ValueError(f"{path}: events out of time order")
            last_t = t
    return Tape(meta, tuple(events), 0, meta["minutes"] * 60_000)


def segments(tape: Tape, minutes: int) -> list[Tape]:
    """Disjoint consecutive slices. Each slice starts with the last book state
    before it, so a fresh strategy never starts on an empty book."""
    span = minutes * 60_000
    out: list[Tape] = []
    i = 0
    last_book: tuple[int, ...] | None = None
    ev = tape.events
    for s in range(tape.t_start, tape.t_end, span):
        e = min(s + span, tape.t_end)
        chunk: list[tuple[int, ...]] = []
        if last_book is not None:
            chunk.append((s,) + last_book[1:])
        while i < len(ev) and ev[i][0] < e:
            if ev[i][0] >= s:
                chunk.append(ev[i])
            if ev[i][1] == BOOK:
                last_book = ev[i]
            i += 1
        if e - s == span:   # drop a trailing partial slice
            out.append(Tape(tape.meta, tuple(chunk), s, e))
    return out


def lot_steps(tape: Tape, divisor: int = 100) -> int:
    """Exchange quantity steps per agent lot, derived from the data: one lot
    is 1/``divisor`` of the median displayed touch size, so a 5-lot quote is
    a small fraction of the visible queue (our orders are virtual and do not
    displace real liquidity, so they must stay small for the replay to be
    credible)."""
    sizes = [min(e[3], e[5]) for e in tape.events if e[1] == BOOK]
    med = statistics.median(sizes) if sizes else divisor
    return max(1, int(med // divisor))
