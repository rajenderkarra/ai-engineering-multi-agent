"""Financial tool tests with no external requests."""

from unittest.mock import patch

import pandas as pd

from multi_agent.config.settings import Settings
from multi_agent.tools import financial_tools


def test_num_formats_numbers_and_missing_values() -> None:
    assert financial_tools._num(12.5, money=True) == "$12.50"
    assert financial_tools._num(0.125, pct=True) == "12.50%"
    assert financial_tools._num(None) == "N/A"
    assert financial_tools._num(True) == "N/A"
    assert financial_tools._num(float("nan")) == "N/A"


def test_stock_price_returns_metrics(monkeypatch) -> None:
    class Ticker:
        info = {
            "currentPrice": 123.45,
            "marketCap": 1_000,
            "sector": "Technology",
        }

    monkeypatch.setattr(financial_tools.yf, "Ticker", lambda symbol: Ticker())
    result = financial_tools.get_stock_price(symbol="aapl")
    assert "Stock: AAPL" in result
    assert "Current Price: $123.45" in result
    assert "P/E Ratio: N/A" in result


def test_stock_tools_validate_empty_symbols_and_hide_provider_errors(monkeypatch) -> None:
    assert "ticker symbol is required" in financial_tools.get_stock_price(symbol=" ")
    assert "ticker symbol is required" in financial_tools.get_stock_history(symbol="")
    assert "ticker symbol is required" in financial_tools.get_company_financials(symbol="")

    def fail(symbol):
        raise TimeoutError("provider details not for logs")

    monkeypatch.setattr(financial_tools.yf, "Ticker", fail)
    assert "(TimeoutError)" in financial_tools.get_stock_price(symbol="XYZ")
    assert "(TimeoutError)" in financial_tools.get_stock_history(symbol="XYZ")


def test_history_handles_empty_and_invalid_period(monkeypatch) -> None:
    class EmptyHistory:
        empty = True

    class Ticker:
        def history(self, period):
            return EmptyHistory()

    monkeypatch.setattr(financial_tools.yf, "Ticker", lambda symbol: Ticker())
    assert "No historical data" in financial_tools.get_stock_history(symbol="AAPL", period="1mo")
    assert "Unsupported history period" in financial_tools.get_stock_history(
        symbol="AAPL", period="bad"
    )


def test_history_with_zero_start_price_formats_change_as_unavailable(monkeypatch) -> None:
    history = pd.DataFrame(
        {
            "Close": [0.0, 12.0],
            "High": [1.0, 13.0],
            "Low": [0.0, 11.0],
            "Volume": [100, 200],
        }
    )

    class Ticker:
        def history(self, period):
            return history

    monkeypatch.setattr(financial_tools.yf, "Ticker", lambda symbol: Ticker())
    result = financial_tools.get_stock_history(symbol="XYZ")
    assert "Change: N/A" in result


def test_history_formats_real_rows(monkeypatch) -> None:
    history = pd.DataFrame(
        {
            "Close": [10.0, 12.0],
            "High": [11.0, 13.0],
            "Low": [9.0, 11.0],
            "Volume": [100, 200],
        }
    )

    class Ticker:
        def history(self, period):
            return history

    monkeypatch.setattr(financial_tools.yf, "Ticker", lambda symbol: Ticker())
    result = financial_tools.get_stock_history(symbol="XYZ")
    assert "Change: 20.00%" in result
    assert "Average Volume: 150" in result


def test_company_financials_handles_provider_failure(monkeypatch) -> None:
    def fail(symbol):
        raise TimeoutError("do not expose this provider error")

    monkeypatch.setattr(financial_tools.yf, "Ticker", fail)
    result = financial_tools.get_company_financials(symbol="XYZ")
    assert "Unable to fetch company financials for XYZ (TimeoutError)" in result
    assert "do not expose" not in result


def test_company_financials_formats_available_metrics(monkeypatch) -> None:
    class Ticker:
        info = {"totalRevenue": 2_000, "revenueGrowth": 0.1, "profitMargins": 0.2}

    monkeypatch.setattr(financial_tools.yf, "Ticker", lambda symbol: Ticker())
    result = financial_tools.get_company_financials(symbol="acme")
    assert "Revenue: $2,000.00" in result
    assert "Revenue Growth: 10.00%" in result
    assert "Profit Margin: 20.00%" in result


def test_alpha_vantage_is_optional_and_mockable() -> None:
    with patch(
        "multi_agent.tools.financial_tools.Settings.from_env",
        return_value=Settings.from_env({}),
    ):
        missing_key = financial_tools.get_alpha_vantage_quote(symbol="AAPL")
    assert "ALPHA_VANTAGE_API_KEY is not configured" in missing_key

    class FakeTimeSeries:
        def __init__(self, **kwargs) -> None:
            assert kwargs["key"] == "test-alpha"

        def get_quote_endpoint(self, symbol):
            return pd.DataFrame({"price": ["123.45"]}), {}

    with (
        patch(
            "multi_agent.tools.financial_tools.Settings.from_env",
            return_value=Settings.from_env({"ALPHA_VANTAGE_API_KEY": "test-alpha"}),
        ),
        patch("alpha_vantage.timeseries.TimeSeries", FakeTimeSeries),
    ):
        quote = financial_tools.get_alpha_vantage_quote(symbol="aapl")
    assert "123.45" in quote


def test_alpha_vantage_handles_empty_response_and_errors() -> None:
    class EmptyTimeSeries:
        def __init__(self, **kwargs) -> None:
            pass

        def get_quote_endpoint(self, symbol):
            return pd.DataFrame(), {}

    settings = Settings.from_env({"ALPHA_VANTAGE_API_KEY": "test-alpha"})
    with (
        patch("multi_agent.tools.financial_tools.Settings.from_env", return_value=settings),
        patch("alpha_vantage.timeseries.TimeSeries", EmptyTimeSeries),
    ):
        empty_result = financial_tools.get_alpha_vantage_quote(symbol="XYZ")
    assert "No Alpha Vantage quote" in empty_result

    class BrokenTimeSeries:
        def __init__(self, **kwargs) -> None:
            pass

        def get_quote_endpoint(self, symbol):
            raise TimeoutError("provider URL may contain credentials")

    with (
        patch("multi_agent.tools.financial_tools.Settings.from_env", return_value=settings),
        patch("alpha_vantage.timeseries.TimeSeries", BrokenTimeSeries),
    ):
        error_result = financial_tools.get_alpha_vantage_quote(symbol="XYZ")
    assert "Unable to fetch Alpha Vantage quote for XYZ (TimeoutError)" in error_result


def test_financial_toolset_exposes_all_four_notebook_tools() -> None:
    assert len(financial_tools.financial_toolset()) == 4
