"""Validate the deployable snapshot without contacting market data services."""
import json

from scripts.build_demo import build


def test_static_demo(tmp_path):
    build(tmp_path)
    assert (tmp_path / "theme.js").is_file()
    for page in ("index", "architecture", "backtest", "debate", "filings"):
        html = (tmp_path / f"{page}.html").read_text()
        assert html.index('src="./theme.js"') < html.index('href="./style.css"')
        assert 'src="./api.js"' in html
        assert '"/static/' not in html
    demo = tmp_path / "demo"
    quotes = json.loads((demo / "quotes.json").read_text())
    assert set(quotes) == {"MSFT", "AAPL", "TSLA", "NVDA", "AMZN", "GOOGL"}
    for symbol, quote in quotes.items():
        assert quote["as_of"] and len(quote["closes"]) >= 2
        report = json.loads((demo / f"{symbol}.json").read_text())
        assert report["ticker"] == symbol and report["generated_at"]
        assert report["horizon"] == "12m" and report["risk_profile"] == "Moderate"
        assert report["final_verdict"]
        assert len(report["risk_metrics"]["monte_carlo"]["simulated_paths"]) == 1000
        for period in ("1y", "2y", "5y"):
            result = json.loads((demo / f"{symbol}-{period}.json").read_text())
            assert result["ticker"] == symbol and result["period"] == period
            assert result["equity_curve"]
            last = result["equity_curve"][-1]
            assert last["strategy_equity"] == result["final_equity"]
            for key, field in [("strategy", "total_return_pct"), ("benchmark", "benchmark_return_pct")]:
                change = (last[key + "_equity"] / result["initial_cash"] - 1) * 100
                assert abs(change - result[field]) < 0.006
        fundamentals = report["fundamentals"]
        assert fundamentals["accession"] and fundamentals["cik"]
        assert all(m["citation"]["fiscal_period"] == fundamentals["fiscal_year"]
                   for m in fundamentals.values() if isinstance(m, dict) and "citation" in m)
