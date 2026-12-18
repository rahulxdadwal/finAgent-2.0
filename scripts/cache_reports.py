"""Generate the public demo from a local FinAgent instance."""
import json
from datetime import datetime, timezone
from pathlib import Path
import httpx

SYMBOLS = ("AAPL", "NVDA", "MSFT", "TSLA", "AMZN", "GOOGL")
ROOT = Path(__file__).resolve().parents[1] / "src/api/static/demo"


def build(client):
    files = {}
    quotes = {}
    for symbol in SYMBOLS:
        print(symbol, flush=True)
        report = client.post("analyze", json={"ticker": symbol}).raise_for_status().json()
        assert report["ticker"] == symbol and report["final_verdict"]
        report["generated_at"] = datetime.now(timezone.utc).isoformat()
        files[symbol] = report
        quotes[symbol] = client.get(f"quotes/{symbol}").raise_for_status().json()
        for years in [1, 2, 5]:
            body = {"ticker": symbol, "period": f"{years}y"}
            result = client.post("backtest", json=body).raise_for_status().json()
            assert result["ticker"] == symbol and result["equity_curve"]
            files[f"{symbol}-{years}y"] = result
    files["quotes"] = quotes
    ROOT.mkdir(exist_ok=True)
    for name, payload in files.items():
        (ROOT / f"{name}.json").write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    import sys
    with httpx.Client(base_url=f"http://127.0.0.1:{int(sys.argv[1])}/api/", timeout=180) as client:
        build(client)
