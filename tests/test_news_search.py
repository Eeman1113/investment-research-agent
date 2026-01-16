"""Tests for News Search Tool."""
import pytest
from src.tools.news_search import search_news, NewsSearchTool, SentimentAnalyzer


class TestSentimentAnalyzer:
    """Tests for sentiment analysis."""

    def test_positive_sentiment(self):
        """Test positive sentiment detection."""
        text = "Stock surges after strong earnings beat expectations"
        sentiment = SentimentAnalyzer.analyze(text)
        assert sentiment == "positive"

    def test_negative_sentiment(self):
        """Test negative sentiment detection."""
        text = "Company faces lawsuit and investigation into fraud"
        sentiment = SentimentAnalyzer.analyze(text)
        assert sentiment == "negative"

    def test_neutral_sentiment(self):
        """Test neutral sentiment detection."""
        text = "Company reports quarterly results"
        sentiment = SentimentAnalyzer.analyze(text)
        assert sentiment == "neutral"

    def test_empty_text(self):
        """Test handling of empty text."""
        sentiment = SentimentAnalyzer.analyze("")
        assert sentiment == "neutral"


class TestNewsSearchTool:
    """Tests for NewsSearchTool class."""

    def test_search_google_news(self):
        """Test Google News search."""
        tool = NewsSearchTool()
        articles = tool.search_google_news("NVIDIA", max_results=5)

        # May return empty if rate limited, but should not error
        assert isinstance(articles, list)

    def test_search_rss_feeds(self):
        """Test RSS feed search."""
        tool = NewsSearchTool()
        articles = tool.search_rss_feeds("stock market", max_results=5)

        assert isinstance(articles, list)

    def test_aggregate_sentiment(self):
        """Test sentiment aggregation."""
        tool = NewsSearchTool()

        from src.tools.news_search import NewsArticle

        articles = [
            NewsArticle(
                title="Stock soars",
                description="Great earnings",
                source="Test",
                url="http://test.com",
                published_date="2024-01-01",
                sentiment="positive",
                relevance_score=0.8,
                category="earnings"
            ),
            NewsArticle(
                title="Stock drops",
                description="Bad news",
                source="Test",
                url="http://test2.com",
                published_date="2024-01-01",
                sentiment="negative",
                relevance_score=0.7,
                category="market"
            ),
        ]

        summary = tool.aggregate_sentiment(articles)

        assert "overall_sentiment" in summary
        assert "positive_count" in summary
        assert "negative_count" in summary
        assert summary["total_articles"] == 2


class TestSearchNews:
    """Tests for main search_news function."""

    def test_search_news_basic(self):
        """Test basic news search."""
        result = search_news("NVIDIA earnings", days_back=7, max_results=5)

        assert "status" in result
        assert "articles" in result
        assert "sentiment_summary" in result

    def test_search_news_with_filters(self):
        """Test news search with category filter."""
        result = search_news(
            query="technology stocks",
            days_back=14,
            max_results=10,
            category="all"
        )

        assert result["query"] == "technology stocks"
        assert isinstance(result["articles"], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
