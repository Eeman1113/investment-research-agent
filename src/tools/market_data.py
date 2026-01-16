"""Market Data Tool using Yahoo Finance API."""
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, Optional

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


@dataclass
class StockQuote:
    """Current stock quote data."""
    ticker: str
    company_name: str
    current_price: float
    previous_close: float
    open_price: float
    day_high: float
    day_low: float
    volume: int
    avg_volume: int
    market_cap: float
    pe_ratio: Optional[float]
    forward_pe: Optional[float]
    eps: Optional[float]
    dividend_yield: Optional[float]
    fifty_two_week_high: float
    fifty_two_week_low: float
    fifty_day_avg: float
    two_hundred_day_avg: float
    beta: Optional[float]
    price_change: float
    price_change_percent: float
    timestamp: str


@dataclass
class FinancialMetrics:
    """Detailed financial metrics."""
    revenue_ttm: Optional[float]
    gross_profit: Optional[float]
    operating_income: Optional[float]
    net_income: Optional[float]
    total_cash: Optional[float]
    total_debt: Optional[float]
    free_cash_flow: Optional[float]
    operating_cash_flow: Optional[float]
    revenue_growth: Optional[float]
    earnings_growth: Optional[float]
    profit_margin: Optional[float]
    operating_margin: Optional[float]
    return_on_equity: Optional[float]
    return_on_assets: Optional[float]
    debt_to_equity: Optional[float]
    current_ratio: Optional[float]
    quick_ratio: Optional[float]
    book_value: Optional[float]
    price_to_book: Optional[float]
    price_to_sales: Optional[float]
    enterprise_value: Optional[float]
    ev_to_revenue: Optional[float]
    ev_to_ebitda: Optional[float]


class MarketDataTool:
    """Tool for fetching market data using Yahoo Finance."""

    @staticmethod
    def _safe_get(info: Dict, key: str, default: Any = None) -> Any:
        """Safely get a value from info dictionary, handling NaN values."""
        value = info.get(key, default)
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return default
        return value

    def get_quote(self, ticker: str) -> StockQuote:
        """Get current stock quote for a ticker."""
        logger.info(f"Fetching quote for {ticker}")

        stock = yf.Ticker(ticker)
        info = stock.info

        current_price = self._safe_get(info, 'currentPrice') or self._safe_get(info, 'regularMarketPrice', 0)
        previous_close = self._safe_get(info, 'previousClose', 0) or self._safe_get(info, 'regularMarketPreviousClose', 0)

        price_change = current_price - previous_close if current_price and previous_close else 0
        price_change_pct = (price_change / previous_close * 100) if previous_close else 0

        return StockQuote(
            ticker=ticker.upper(),
            company_name=self._safe_get(info, 'longName', ticker),
            current_price=current_price,
            previous_close=previous_close,
            open_price=self._safe_get(info, 'open', 0) or self._safe_get(info, 'regularMarketOpen', 0),
            day_high=self._safe_get(info, 'dayHigh', 0) or self._safe_get(info, 'regularMarketDayHigh', 0),
            day_low=self._safe_get(info, 'dayLow', 0) or self._safe_get(info, 'regularMarketDayLow', 0),
            volume=int(self._safe_get(info, 'volume', 0) or self._safe_get(info, 'regularMarketVolume', 0)),
            avg_volume=int(self._safe_get(info, 'averageVolume', 0)),
            market_cap=self._safe_get(info, 'marketCap', 0),
            pe_ratio=self._safe_get(info, 'trailingPE'),
            forward_pe=self._safe_get(info, 'forwardPE'),
            eps=self._safe_get(info, 'trailingEps'),
            dividend_yield=self._safe_get(info, 'dividendYield'),
            fifty_two_week_high=self._safe_get(info, 'fiftyTwoWeekHigh', 0),
            fifty_two_week_low=self._safe_get(info, 'fiftyTwoWeekLow', 0),
            fifty_day_avg=self._safe_get(info, 'fiftyDayAverage', 0),
            two_hundred_day_avg=self._safe_get(info, 'twoHundredDayAverage', 0),
            beta=self._safe_get(info, 'beta'),
            price_change=round(price_change, 2),
            price_change_percent=round(price_change_pct, 2),
            timestamp=datetime.now().isoformat()
        )

    def get_financial_metrics(self, ticker: str) -> FinancialMetrics:
        """Get detailed financial metrics for a ticker."""
        logger.info(f"Fetching financial metrics for {ticker}")

        stock = yf.Ticker(ticker)
        info = stock.info

        return FinancialMetrics(
            revenue_ttm=self._safe_get(info, 'totalRevenue'),
            gross_profit=self._safe_get(info, 'grossProfits'),
            operating_income=self._safe_get(info, 'operatingIncome'),
            net_income=self._safe_get(info, 'netIncomeToCommon'),
            total_cash=self._safe_get(info, 'totalCash'),
            total_debt=self._safe_get(info, 'totalDebt'),
            free_cash_flow=self._safe_get(info, 'freeCashflow'),
            operating_cash_flow=self._safe_get(info, 'operatingCashflow'),
            revenue_growth=self._safe_get(info, 'revenueGrowth'),
            earnings_growth=self._safe_get(info, 'earningsGrowth'),
            profit_margin=self._safe_get(info, 'profitMargins'),
            operating_margin=self._safe_get(info, 'operatingMargins'),
            return_on_equity=self._safe_get(info, 'returnOnEquity'),
            return_on_assets=self._safe_get(info, 'returnOnAssets'),
            debt_to_equity=self._safe_get(info, 'debtToEquity'),
            current_ratio=self._safe_get(info, 'currentRatio'),
            quick_ratio=self._safe_get(info, 'quickRatio'),
            book_value=self._safe_get(info, 'bookValue'),
            price_to_book=self._safe_get(info, 'priceToBook'),
            price_to_sales=self._safe_get(info, 'priceToSalesTrailing12Months'),
            enterprise_value=self._safe_get(info, 'enterpriseValue'),
            ev_to_revenue=self._safe_get(info, 'enterpriseToRevenue'),
            ev_to_ebitda=self._safe_get(info, 'enterpriseToEbitda')
        )

    def get_price_history(self, ticker: str, period: str = "1mo") -> Dict[str, Any]:
        """Get historical price data."""
        logger.info(f"Fetching price history for {ticker} ({period})")

        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)

        if hist.empty:
            return {"error": f"No historical data available for {ticker}"}

        prices = hist['Close'].tolist()
        returns = hist['Close'].pct_change().dropna().tolist()

        return {
            "ticker": ticker.upper(),
            "period": period,
            "data_points": len(hist),
            "start_date": hist.index[0].strftime("%Y-%m-%d"),
            "end_date": hist.index[-1].strftime("%Y-%m-%d"),
            "start_price": round(prices[0], 2),
            "end_price": round(prices[-1], 2),
            "high": round(max(prices), 2),
            "low": round(min(prices), 2),
            "avg_price": round(sum(prices) / len(prices), 2),
            "total_return_pct": round((prices[-1] / prices[0] - 1) * 100, 2) if prices[0] > 0 else 0,
            "volatility": round(pd.Series(returns).std() * 100, 2) if returns else 0,
            "avg_daily_volume": int(hist['Volume'].mean()),
            "recent_prices": [
                {
                    "date": idx.strftime("%Y-%m-%d"),
                    "open": round(row['Open'], 2),
                    "high": round(row['High'], 2),
                    "low": round(row['Low'], 2),
                    "close": round(row['Close'], 2),
                    "volume": int(row['Volume'])
                }
                for idx, row in hist.tail(10).iterrows()
            ]
        }

    def get_analyst_recommendations(self, ticker: str) -> Dict[str, Any]:
        """Get analyst recommendations for a ticker."""
        logger.info(f"Fetching analyst recommendations for {ticker}")

        stock = yf.Ticker(ticker)

        try:
            recommendations = stock.recommendations
            if recommendations is None or recommendations.empty:
                return {"ticker": ticker, "recommendations": [], "message": "No recommendations available"}

            recent = recommendations.tail(10)
            rec_list = []

            for idx, row in recent.iterrows():
                rec_list.append({
                    "date": idx.strftime("%Y-%m-%d") if hasattr(idx, 'strftime') else str(idx),
                    "firm": row.get('Firm', 'Unknown'),
                    "to_grade": row.get('To Grade', row.get('toGrade', 'N/A')),
                    "from_grade": row.get('From Grade', row.get('fromGrade', 'N/A')),
                    "action": row.get('Action', row.get('action', 'N/A'))
                })

            return {
                "ticker": ticker.upper(),
                "total_recommendations": len(recommendations),
                "recent_recommendations": rec_list
            }

        except Exception as e:
            logger.warning(f"Error fetching recommendations for {ticker}: {e}")
            return {"ticker": ticker, "recommendations": [], "error": str(e)}


# Global tool instance
_market_data_tool = MarketDataTool()


def get_market_data(
    ticker: str,
    include_history: bool = True,
    include_financials: bool = True
) -> Dict[str, Any]:
    """
    Get comprehensive market data for a stock.

    Args:
        ticker: Stock ticker symbol
        include_history: Whether to include price history
        include_financials: Whether to include financial metrics

    Returns:
        Dictionary with comprehensive market data
    """
    logger.info(f"get_market_data called for {ticker}")

    try:
        result = {
            "ticker": ticker.upper(),
            "timestamp": datetime.now().isoformat(),
            "status": "success"
        }

        # Always get basic quote
        quote = _market_data_tool.get_quote(ticker)
        result["quote"] = asdict(quote)

        if include_financials:
            financials = _market_data_tool.get_financial_metrics(ticker)
            result["financials"] = asdict(financials)

        if include_history:
            result["price_history"] = _market_data_tool.get_price_history(ticker)

        result["analyst_recommendations"] = _market_data_tool.get_analyst_recommendations(ticker)

        return result

    except Exception as e:
        logger.error(f"Error in get_market_data for {ticker}: {e}", exc_info=True)
        return {
            "ticker": ticker.upper(),
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "error": str(e)
        }
