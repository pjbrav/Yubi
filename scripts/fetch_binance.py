"""Build the real-market replay samples in ``data/real/`` from Binance public data.

Source: https://data.binance.vision (USD-M perpetual futures, daily files)
  * ``bookTicker``: every best-bid/offer change (price + size on each side)
  * ``aggTrades``:  every trade print with its aggressor side

Every downloaded zip is verified against Binance's published SHA-256
``.CHECKSUM`` file before use. The output is a small, deterministic gzip
file per (symbol, window):

    # {"symbol": ..., "tick_size": "0.010", "qty_step": "1", ...}   <- JSON header
    B,<t_ms>,<bid_ticks>,<bid_qty_steps>,<ask_ticks>,<ask_qty_steps>
    T,<t_ms>,<price_ticks>,<qty_steps>,<aggressor: 1 buy / -1 sell>

Book updates are thinned to the last state per ``--bucket-ms`` (default
100 ms); trades are kept in full. Tick size and quantity step are *inferred
from the data* (GCD of all observed values), not typed in by hand.

Usage (stdlib only, no third-party packages):
    python scripts/fetch_binance.py --date 2024-03-05 \
        --symbols SOLUSDT LINKUSDT LTCUSDT --windows 06:00/60 15:00/60
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

BASE = "https://data.binance.vision/data/futures/um/daily"


def _retry(fn, tries: int = 20):
    for i in range(tries):
        try:
            return fn()
        except OSError:   # resets and TLS EOFs are common on throttled links
            if i == tries - 1:
                raise
            time.sleep(2)


def fetch(kind: str, symbol: str, date: str, cache: Path) -> tuple[Path, str, str]:
    name = f"{symbol}-{kind}-{date}.zip"
    url = f"{BASE}/{kind}/{symbol}/{name}"
    path = cache / name
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        print(f"downloading {url}")
        _retry(lambda: urllib.request.urlretrieve(url, path))
    sumfile = cache / f"{name}.CHECKSUM"
    if sumfile.exists():
        expected = sumfile.read_text().split()[0]
    else:
        expected = _retry(lambda: urllib.request.urlopen(url + ".CHECKSUM", timeout=60).read().decode().split()[0])
        sumfile.write_text(f"{expected}  {name}\n", newline="\n")
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() != expected:
        raise SystemExit(f"checksum mismatch for {name}: {h.hexdigest()} != {expected}")
    return path, url, expected


def csv_rows(zip_path: Path):
    with zipfile.ZipFile(zip_path) as zf:
        member = next(n for n in zf.namelist() if n.endswith(".csv"))
        with zf.open(member) as raw:
            for row in csv.reader(io.TextIOWrapper(raw, encoding="ascii", newline="")):
                if row and row[0][:1].isdigit():   # skip the header if present
                    yield row


def step_of(values: list[str]) -> Decimal:
    """Smallest increment that every observed value is an integer multiple of."""
    decs = [Decimal(v).normalize() for v in values]
    exp = min(min(d.as_tuple().exponent for d in decs), 0)
    scale = Decimal(10) ** exp
    g = 0
    for d in decs:
        g = math.gcd(g, int(d / scale))
    return scale * g


def to_units(value: str, step: Decimal) -> int:
    q = Decimal(value) / step
    if q != q.to_integral_value():
        raise ValueError(f"{value} is not a multiple of {step}")
    return int(q)


def build(symbol: str, date: str, start: str, minutes: int, bucket_ms: int,
          cache: Path, out_dir: Path) -> Path:
    day0 = datetime.strptime(f"{date} {start}", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    t0 = int(day0.timestamp() * 1000)
    t1 = t0 + minutes * 60_000

    bt_path, bt_url, bt_sha = fetch("bookTicker", symbol, date, cache)
    tr_path, tr_url, tr_sha = fetch("aggTrades", symbol, date, cache)

    # bookTicker: update_id,bid_px,bid_qty,ask_px,ask_qty,transaction_time,event_time
    buckets: dict[int, tuple[int, list[str]]] = {}
    for r in csv_rows(bt_path):
        t = int(r[5])
        if t0 <= t < t1:
            b = (t - t0) // bucket_ms
            prev = buckets.get(b)
            if prev is None or t >= prev[0]:   # file is in update order: last state wins
                buckets[b] = (t, r)
    # aggTrades: id,price,qty,first_id,last_id,transaction_time,is_buyer_maker
    trades = [r for r in csv_rows(tr_path) if t0 <= int(r[5]) < t1]
    if not buckets or not trades:
        raise SystemExit(f"no data for {symbol} {date} {start}")

    prices = [r[1] for _, r in buckets.values()] + [r[3] for _, r in buckets.values()]
    prices += [r[1] for r in trades]
    qtys = [r[2] for _, r in buckets.values()] + [r[4] for _, r in buckets.values()]
    qtys += [r[2] for r in trades]
    tick, qstep = step_of(prices), step_of([q for q in qtys if Decimal(q) > 0])

    events: list[tuple[int, int, str]] = []
    last = None
    for b in sorted(buckets):
        t, r = buckets[b]
        state = (to_units(r[1], tick), to_units(r[2], qstep), to_units(r[3], tick), to_units(r[4], qstep))
        if state != last:
            events.append((t - t0, 1, "B,%d,%d,%d,%d,%d" % ((t - t0,) + state)))
            last = state
    for r in trades:
        t = int(r[5])
        aggressor = -1 if r[6].strip().lower() == "true" else 1   # buyer is maker -> seller aggressed
        events.append((t - t0, 0, "T,%d,%d,%d,%d" % (t - t0, to_units(r[1], tick), to_units(r[2], qstep), aggressor)))
    events.sort(key=lambda e: (e[0], e[1]))

    header = {
        "symbol": symbol, "date": date, "start_utc": start, "minutes": minutes,
        "tick_size": str(tick), "qty_step": str(qstep), "bucket_ms": bucket_ms,
        "n_book": sum(1 for e in events if e[1] == 1), "n_trades": len(trades),
        "sources": [{"url": bt_url, "sha256": bt_sha}, {"url": tr_url, "sha256": tr_sha}],
        "license_note": "Binance public market data (data.binance.vision); small excerpt for research replay.",
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{symbol}_{date}_{start.replace(':', '')}_{minutes}m.csv.gz"
    body = "# " + json.dumps(header, sort_keys=True) + "\n" + "\n".join(e[2] for e in events) + "\n"
    with open(out, "wb") as fh:   # mtime=0 -> byte-identical rebuilds
        with gzip.GzipFile(fileobj=fh, mode="wb", mtime=0, compresslevel=9) as gz:
            gz.write(body.encode("ascii"))
    print(f"wrote {out} ({out.stat().st_size // 1024} KiB, {header['n_book']} book, {len(trades)} trades, "
          f"tick {tick}, qty step {qstep})")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", required=True)
    ap.add_argument("--symbols", nargs="+", required=True)
    ap.add_argument("--windows", nargs="+", required=True, help="HH:MM/minutes, UTC")
    ap.add_argument("--bucket-ms", type=int, default=100)
    ap.add_argument("--cache", default=".cache/binance")
    ap.add_argument("--out", default="data/real")
    a = ap.parse_args()
    for sym in a.symbols:
        for w in a.windows:
            start, minutes = w.split("/")
            build(sym, a.date, start, int(minutes), a.bucket_ms, Path(a.cache), Path(a.out))


if __name__ == "__main__":
    main()
