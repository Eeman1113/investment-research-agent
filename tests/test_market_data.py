"""Tests for Market Data Tool."""
import pytest
from src.tools.market_data import get_market_data, MarketDataTool


class TestMarketDataTool:
    """Tests for MarketDataTool class."""

    def test_get_market_data_nvidia(self):
        """Test fetching market data for NVIDIA."""
        result = get_market_data("NVDA", include_history=True, include_financials=True)

        assert result["status"] == "success"
        assert result["ticker"] == "NVDA"
        assert "quote" in result
        assert "financials" in result
        assert "price_history" in result

        # Verify quote fields
        quote = result["quote"]
        assert "current_price" in quote
        assert "market_cap" in quote
        assert quote["ticker"] == "NVDA"

    def test_get_market_data_multiple_tickers(self):
        """Test fetching market data for multiple tickers."""
        tickers = ["AMD", "INTC", "MSFT"]

        for ticker in tickers:
            result = get_market_data(ticker, include_history=False, include_financials=False)
            assert result["status"] == "success"
            assert result["ticker"] == ticker

    def test_get_market_data_invalid_ticker(self):
        """Test handling of invalid ticker symbol."""
        result = get_market_data("INVALID123XYZ")

        # Should return error status or empty data
        assert "ticker" in result

    def test_market_data_tool_quote(self):
        """Test getting stock quote directly."""
        tool = MarketDataTool()
        quote = tool.get_quote("AAPL")

        assert quote.ticker == "AAPL"
        assert quote.current_price > 0
        assert quote.market_cap > 0

    def test_market_data_tool_history(self):
        """Test getting price history."""
        tool = MarketDataTool()
        history = tool.get_price_history("GOOG", period="1mo")

        assert "ticker" in history
        assert "data_points" in history
        assert history["data_points"] > 0


class TestFinancialMetrics:
    """Tests for financial metrics retrieval."""

    def test_get_financial_metrics(self):
        """Test getting financial metrics."""
        tool = MarketDataTool()
        metrics = tool.get_financial_metrics("NVDA")

        assert metrics.revenue_ttm is not None or metrics.revenue_ttm == 0
        assert hasattr(metrics, "profit_margin")
        assert hasattr(metrics, "return_on_equity")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
