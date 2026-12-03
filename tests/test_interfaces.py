"""Tournament adapter, evaluation harness and report generation."""

import io
import json

from mm.adapters.stdio import serve
from mm.eval.runner import evaluate, expand_jobs, load_spec

LINE = {
    "step": 1,
    "book": {"bids": [[9998, 10]], "asks": [[10002, 10]]},
    "trades": [[10002, 3, "buy"]],
    "fills": [],
    "position": 0, "cash": 0,
    "open_orders": [[5, "buy", 9990, 5]],
}


def test_stdio_roundtrip_and_fail_safe():
    inp = io.StringIO(json.dumps(LINE) + "\n" + "{not json\n" + json.dumps({"step": 2}) + "\n")
    out = io.StringIO()
    assert serve(inp, out) == 3
    r1, r2, r3 = [json.loads(x) for x in out.getvalue().splitlines()]
    kinds = {a["type"] for a in r1["actions"]}
    assert "place" in kinds and {"type": "cancel", "order_id": 5} in r1["actions"]
    assert r2["actions"] == [{"type": "cancel_all"}] and "error" in r2
    assert r3["actions"] == [{"type": "cancel_all"}]


def test_stdio_rejects_float_prices():
    bad = dict(LINE, book={"bids": [[9998.5, 10]], "asks": [[10002, 10]]})
    out = io.StringIO()
    serve(io.StringIO(json.dumps(bad) + "\n"), out)
    assert json.loads(out.getvalue())["actions"] == [{"type": "cancel_all"}]


def test_spec_expansion(tmp_path):
    spec = {"n_steps": 300, "suites": [
        {"name": "a", "scenarios": ["calm", "toxic"], "seeds": [1, 2], "strategies": ["aegis", "naive"]},
        {"name": "h", "mode": "head_to_head", "scenarios": ["calm"], "seeds": [1, 1],
         "strategies": ["aegis", "naive"]},
    ]}
    p = tmp_path / "s.json"
    p.write_text(json.dumps(spec))
    jobs = expand_jobs(load_spec(p))
    assert len(jobs) == 2 * 2 * 2 + 1
    assert jobs[-1]["strategies"] == ["aegis", "naive"]


def test_evaluate_writes_reports(tmp_path):
    spec = {"n_steps": 300, "suites": [
        {"name": "out_of_sample", "scenarios": ["random"], "seeds": [1, 3],
         "strategies": ["aegis", "naive", "avellaneda"]},
        {"name": "head_to_head", "mode": "head_to_head", "scenarios": ["toxic"], "seeds": [1, 1],
         "strategies": ["aegis", "naive"]},
    ]}
    p = tmp_path / "s.json"
    p.write_text(json.dumps(spec))
    agg = evaluate(p, tmp_path / "out", workers=1)
    assert agg["total_violations"] == 0
    for f in ("results.json", "summary.md", "dashboard.html"):
        assert (tmp_path / "out" / f).stat().st_size > 0
    html = (tmp_path / "out" / "dashboard.html").read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>") and "<svg" in html
    assert "__pooled__" in json.dumps(agg["suites"]["out_of_sample"]["paired_vs_aegis"])
