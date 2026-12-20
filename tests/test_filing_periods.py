"""Regression checks for mixed annual, quarterly and obsolete SEC concepts."""
import pytest

from src.data_pipeline.sec_edgar import SECFilingFetcher


def test_matching_annual_periods(tmp_path, monkeypatch):
    fetcher = SECFilingFetcher(cache_dir=tmp_path)
    def fact(value, start="2025-01-01", end="2025-12-31"):
        return dict(val=value, start=start, end=end, form="10-K", fy=int(end[:4]))

    def usd(*records):
        return {"units": {"USD": records}}

    facts = {
        "Revenues": usd(fact(20, "2018-01-01", "2018-12-31")),
        "RevenueFromContractWithCustomerExcludingAssessedTax": usd(
            fact(100), fact(25, "2025-10-01"), fact(100, "2024-01-01", "2024-12-31")),
        "OperatingIncomeLoss": usd(fact(10)),
        "DepreciationAndAmortization": usd(fact(12, "2018-01-01", "2018-12-31")),
        "DepreciationDepletionAndAmortization": usd(fact(5)),
        "StockholdersEquity": usd(fact(10, None)),
        "LongTermDebt": usd(fact(0, None)),
        "NetCashProvidedByUsedInOperatingActivities": usd(fact(12e9)),
        "PaymentsToAcquireProductiveAssets": usd(fact(3e9)),
    }
    monkeypatch.setattr(fetcher, "fetch_company_facts", lambda _: {"facts": {"us-gaap": facts}})
    report = fetcher.extract_fundamental_metrics("TEST")
    assert report.fiscal_year == "FY2025"
    assert report.revenue_growth.value == 0
    assert report.debt_to_equity.value == 0
    assert report.ebitda_margin.value == 15
    assert report.free_cash_flow.value == 9
    del facts["OperatingIncomeLoss"], facts["LongTermDebt"]
    partial = fetcher.extract_fundamental_metrics("TEST")
    assert partial.ebitda_margin is None and partial.debt_to_equity is None
    assert partial.revenue_growth.value == 0
    assert len(fetcher.generate_filing_chunks("TEST")) == 2
    del facts["PaymentsToAcquireProductiveAssets"]
    with pytest.raises(ValueError, match="No matching"):
        fetcher.extract_fundamental_metrics("TEST")


def test_unknown_issuer_does_not_use_apple(tmp_path, monkeypatch):
    monkeypatch.setattr("src.data_pipeline.sec_edgar.httpx.get", lambda *a, **kw: None)
    with pytest.raises(ValueError, match="No SEC issuer"):
        SECFilingFetcher(cache_dir=tmp_path).get_cik("UNKNOWN")
