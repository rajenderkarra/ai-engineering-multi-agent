"""Yahoo Finance and optional Alpha Vantage tools."""

from __future__ import annotations

import math
from numbers import Real
from typing import Any

import yfinance as yf
from strands import tool

from multi_agent.config.settings import Settings

_VALID_PERIODS = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}


def _num(value: Any, *, money: bool = False, pct: bool = False) -> str:
    """Format missing or invalid finance values without raising."""
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        return "N/A"
    if pct:
        return f"{value * 100:.2f}%"
    return f"${value:,.2f}" if money else f"{value:,.2f}"


def _failure(label: str, symbol: str, exc: Exception) -> str:
    return f"Unable to fetch {label} for {symbol} ({type(exc).__name__})."


@tool
def get_stock_price(symbol: str) -> str:
    """Get the current stock price and key metrics using Yahoo Finance.

    Args:
        symbol: Stock ticker symbol, for example AAPL, TSLA or MSFT.
    """
    ticker_symbol = symbol.strip().upper()
    if not ticker_symbol:
        return "A stock ticker symbol is required."
    try:
        info = yf.Ticker(ticker_symbol).info or {}
        current_price = _num(
            info.get("currentPrice") or info.get("regularMarketPrice"),
            money=True,
        )
        return (
            f"Stock: {ticker_symbol}\n"
            f"Current Price: {current_price}\n"
            f"Market Cap: {_num(info.get('marketCap'), money=True)}\n"
            f"P/E Ratio: {_num(info.get('trailingPE'))}\n"
            f"52 Week High: {_num(info.get('fiftyTwoWeekHigh'), money=True)}\n"
            f"52 Week Low: {_num(info.get('fiftyTwoWeekLow'), money=True)}\n"
            f"Average Volume: {_num(info.get('averageVolume'))}\n"
            f"Sector: {info.get('sector') or 'N/A'}\n"
            f"Industry: {info.get('industry') or 'N/A'}"
        )
    except Exception as exc:
        return _failure("stock data", ticker_symbol, exc)


@tool
def get_stock_history(symbol: str, period: str = "1mo") -> str:
    """Get historical stock prices for a supported Yahoo Finance period.

    Args:
        symbol: Stock ticker symbol, for example AAPL, TSLA or MSFT.
        period: One of 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd or max.
    """
    ticker_symbol = symbol.strip().upper()
    if not ticker_symbol:
        return "A stock ticker symbol is required."
    if period not in _VALID_PERIODS:
        return f"Unsupported history period: {period}."
    try:
        history = yf.Ticker(ticker_symbol).history(period=period)
        if history.empty:
            return f"No historical data is available for {ticker_symbol} ({period})."
        start_price = history["Close"].iloc[0]
        end_price = history["Close"].iloc[-1]
        if not start_price:
            change_pct = float("nan")
        else:
            change_pct = (end_price - start_price) / start_price * 100
        recent = history[["Close", "Volume"]].tail().to_string()
        return (
            f"Historical Data for {ticker_symbol} ({period}):\n"
            f"Starting Price: {_num(start_price, money=True)}\n"
            f"Ending Price: {_num(end_price, money=True)}\n"
            f"Change: {_num(change_pct / 100, pct=True)}\n"
            f"Highest: {_num(history['High'].max(), money=True)}\n"
            f"Lowest: {_num(history['Low'].min(), money=True)}\n"
            f"Average Volume: {_num(history['Volume'].mean())}\n\n"
            f"Recent price history:\n{recent}"
        )
    except Exception as exc:
        return _failure("historical data", ticker_symbol, exc)


@tool
def get_company_financials(symbol: str) -> str:
    """Get company financial metrics including revenue, margins and growth.

    Args:
        symbol: Stock ticker symbol, for example AAPL, TSLA or MSFT.
    """
    ticker_symbol = symbol.strip().upper()
    if not ticker_symbol:
        return "A stock ticker symbol is required."
    try:
        info = yf.Ticker(ticker_symbol).info or {}
        return (
            f"Financial Metrics for {ticker_symbol}:\n"
            f"Revenue: {_num(info.get('totalRevenue'), money=True)}\n"
            f"Revenue Growth: {_num(info.get('revenueGrowth'), pct=True)}\n"
            f"Gross Profit: {_num(info.get('grossProfits'), money=True)}\n"
            f"Profit Margin: {_num(info.get('profitMargins'), pct=True)}\n"
            f"Operating Margin: {_num(info.get('operatingMargins'), pct=True)}\n"
            f"EBITDA: {_num(info.get('ebitda'), money=True)}\n"
            f"Earnings Growth: {_num(info.get('earningsGrowth'), pct=True)}\n"
            f"Return on Equity: {_num(info.get('returnOnEquity'), pct=True)}\n"
            f"Debt to Equity: {_num(info.get('debtToEquity'))}\n"
            f"Free Cash Flow: {_num(info.get('freeCashflow'), money=True)}"
        )
    except Exception as exc:
        return _failure("company financials", ticker_symbol, exc)


@tool
def get_alpha_vantage_quote(symbol: str) -> str:
    """Get the latest stock quote from Alpha Vantage when configured.

    Args:
        symbol: Stock ticker symbol, for example AAPL.
    """
    ticker_symbol = symbol.strip().upper()
    if not ticker_symbol:
        return "A stock ticker symbol is required."
    settings = Settings.from_env()
    if not settings.alpha_vantage_api_key:
        return "ALPHA_VANTAGE_API_KEY is not configured; use Yahoo Finance instead."
    try:
        from alpha_vantage.timeseries import TimeSeries

        service = TimeSeries(key=settings.alpha_vantage_api_key, output_format="pandas")
        data, _ = service.get_quote_endpoint(symbol=ticker_symbol)
        if data.empty:
            return f"No Alpha Vantage quote is available for {ticker_symbol}."
        return data.to_string()
    except Exception as exc:
        return _failure("Alpha Vantage quote", ticker_symbol, exc)


def financial_toolset() -> list[Any]:
    """Return all financial tools, including the optional-key Alpha Vantage tool."""
    return [
        get_stock_price,
        get_stock_history,
        get_company_financials,
        get_alpha_vantage_quote,
    ]
