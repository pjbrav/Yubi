# Aegis adversarial market-making agent - reproducible evaluation container.
#
# Reproducibility:
#   * base image pinned to an exact patch release (CPython 3.11.9, Debian bookworm)
#   * zero runtime dependencies (pure standard library)
#   * test-only deps installed from a hash-locked closure (--require-hashes):
#     any tampered / substituted artefact fails the build
#   * PYTHONHASHSEED fixed, Hypothesis derandomised -> bit-identical runs
FROM python:3.11.9-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    PYTHONPATH=/app/src \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HYPOTHESIS_PROFILE=ci

WORKDIR /app

# dependency layer first -> cached across source edits
COPY requirements-dev.lock ./
RUN pip install --require-hashes --no-deps -r requirements-dev.lock

COPY pyproject.toml README.md ./
COPY src ./src
COPY tests ./tests
COPY data ./data
COPY scripts ./scripts

# least privilege: the evaluation never needs root
RUN useradd --create-home --uid 10001 runner \
 && mkdir -p /app/reports \
 && chown -R runner:runner /app
USER runner

# default: full end-to-end run (tests -> evaluation -> benchmarks)
# other entry points:  docker run --rm -i aegis-mm python -m mm serve-stdio
#                      docker run --rm aegis-mm python -m mm run --scenario toxic --strategies aegis naive --h2h
CMD ["sh", "scripts/run_all.sh"]
