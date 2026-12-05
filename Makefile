IMAGE ?= aegis-mm:1.0.0
REPORTS := $(CURDIR)/reports

.PHONY: run run-docker run-local build docker-run test eval eval-full bench replay replay-confirm fetch-data local-install clean

## One command: tests + full evaluation + benchmarks.
## Uses the pinned container when Docker is reachable, otherwise the
## hash-locked local virtualenv (same scripts/run_all.sh either way).
run:
	sh scripts/run.sh

run-docker:
	MM_MODE=docker sh scripts/run.sh

run-local:
	MM_MODE=local sh scripts/run.sh

build:
	docker build -t $(IMAGE) .

docker-run:
	mkdir -p "$(REPORTS)" && chmod a+rwx "$(REPORTS)"
	docker run --rm -v "$(REPORTS):/app/reports" $(IMAGE)

## Local (no Docker) workflow - Python 3.11, hash-locked dev deps
local-install:
	python3.11 -m venv .venv
	.venv/bin/pip install --require-hashes --no-deps -r requirements-dev.lock

test:
	PYTHONPATH=src python -m pytest

eval:
	PYTHONPATH=src python -m mm eval --out reports

eval-full:
	PYTHONPATH=src python -m mm eval --spec data/eval_spec_full.json --out reports/full

bench:
	PYTHONPATH=src python -m mm bench --out reports

## Real-market replay on the committed Binance excerpt (data/real)
replay:
	PYTHONPATH=src python -m mm replay --out reports

## Confirmation days (2024-03-26/28) that chose spread-gate 3 over 2; not in `make run`
replay-confirm:
	PYTHONPATH=src python -m mm replay --data data/real_confirm --out reports/confirm

## Rebuild data/real from Binance public data (network; checksums verified)
fetch-data:
	python scripts/fetch_binance.py --date 2024-03-05 --symbols TRXUSDT AAVEUSDT NEARUSDT --windows 11:00/60 16:00/60 19:00/60
	for d in 2024-03-12 2024-03-20; do python scripts/fetch_binance.py --date $$d --symbols TRXUSDT AAVEUSDT NEARUSDT --windows 11:00/60 16:00/60 19:00/60 --out data/real_holdout || exit 1; done
	for d in 2024-03-26 2024-03-28; do python scripts/fetch_binance.py --date $$d --symbols TRXUSDT AAVEUSDT NEARUSDT --windows 11:00/60 16:00/60 19:00/60 --out data/real_confirm || exit 1; done

clean:
	rm -rf .pytest_cache .hypothesis **/__pycache__
