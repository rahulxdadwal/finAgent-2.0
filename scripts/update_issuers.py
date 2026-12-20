"""Refresh the searchable SEC listing directory without downloading any reports."""
import json
from pathlib import Path
import re
import sys

import httpx

URL = "https://www.sec.gov/files/company_tickers_exchange.json"
OUTPUT = Path(__file__).resolve().parents[1] / "src/api/static/issuers.json"


def build(source):
    rows = {}
    for values in source["data"]:
        item = dict(zip(source["fields"], values))
        ticker = item["ticker"]
        if item["exchange"] and re.fullmatch(r"[A-Z][A-Z0-9.-]{0,9}", ticker or ""):
            rows[ticker] = [item["name"], str(item["cik"]).zfill(10), item["exchange"]]
    if not {"AAPL", "IBM", "AMD", "META"} <= rows.keys():
        raise ValueError("Incomplete SEC directory")
    OUTPUT.write_text(json.dumps(rows, separators=(",", ":")).replace('],"', '],\n"') + "\n")
    print(len(rows), "symbols")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        build(json.loads(Path(sys.argv[1]).read_text()))
    else:
        from config.settings import settings
        build(httpx.get(URL, headers={"User-Agent": settings.SEC_USER_AGENT},
                        timeout=20).raise_for_status().json())
