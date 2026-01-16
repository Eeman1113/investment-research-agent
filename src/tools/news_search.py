"""News Search Tool using NewsAPI and RSS feeds."""
import logging
import os
import re
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus

import feedparser
import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


@dataclass
class NewsArticle:
    """Represents a single news article."""
    title: str
    description: str
    source: str
    url: str
    published_date: str
    sentiment: str
    relevance_score: float
    category: str


class SentimentAnalyzer:
    """Simple rule-based sentiment analyzer for financial news."""

    POSITIVE_WORDS = {
        'surge', 'jump', 'gain', 'rise', 'soar', 'rally', 'growth', 'profit',
        'beat', 'exceed', 'strong', 'bullish', 'upgrade', 'outperform', 'buy',
        'positive', 'optimistic', 'success', 'record', 'high', 'boost', 'advance',
        'expand', 'improve', 'innovation', 'breakthrough', 'momentum', 'winner'
    }

    NEGATIVE_WORDS = {
        'drop', 'fall', 'decline', 'plunge', 'crash', 'loss', 'miss', 'weak',
        'bearish', 'downgrade', 'underperform', 'sell', 'negative', 'concern',
        'risk', 'fear', 'warning', 'cut', 'layoff', 'lawsuit', 'investigation',
        'probe', 'fraud', 'scandal', 'default', 'bankruptcy', 'recession', 'crisis'
    }

    @classmethod
    def analyze(cls, text: str) -> str:
        """Analyze sentiment of text. Returns 'positive', 'negative', or 'neutral'."""
        if not text:
            return 'neutral'

        text_lower = text.lower()
        words = set(re.findall(r'\b\w+\b', text_lower))

        positive_count = len(words & cls.POSITIVE_WORDS)
        negative_count = len(words & cls.NEGATIVE_WORDS)

        if positive_count > negative_count + 1:
            return 'positive'
        elif negative_count > positive_count + 1:
            return 'negative'
        return 'neutral'


class NewsSearchTool:
    """Tool for searching financial news from multiple sources."""

    RSS_FEEDS = {
        'yahoo_finance': 'https://finance.yahoo.com/rss/',
        'cnbc': 'https://www.cnbc.com/id/100003114/device/rss/rss.html',
        'marketwatch': 'https://feeds.marketwatch.com/marketwatch/topstories/',
    }

    GOOGLE_NEWS_RSS = "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"

    def __init__(self, news_api_key: Optional[str] = None):
        """Initialize the News Search Tool."""
        self.news_api_key = news_api_key or os.environ.get('NEWS_API_KEY')

    @staticmethod
    def _clean_html(html_text: str) -> str:
        """Remove HTML tags from text."""
        if not html_text:
            return ""
        soup = BeautifulSoup(html_text, 'html.parser')
        return soup.get_text(separator=' ', strip=True)

    @staticmethod
    def _parse_date(date_str: str) -> str:
        """Parse various date formats to ISO format."""
        if not date_str:
            return datetime.now().isoformat()

        formats = [
            '%a, %d %b %Y %H:%M:%S %z',
            '%a, %d %b %Y %H:%M:%S GMT',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%dT%H:%M:%S%z',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d'
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).isoformat()
            except ValueError:
                continue
        return date_str

    @staticmethod
    def _calculate_relevance(text: str, query: str) -> float:
        """Calculate relevance score based on query term matches."""
        if not text or not query:
            return 0.0

        text_lower = text.lower()
        query_terms = query.lower().split()
        matches = sum(1 for term in query_terms if term in text_lower)
        return min(matches / len(query_terms), 1.0) if query_terms else 0.0

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    def _fetch_feed(self, url: str) -> feedparser.FeedParserDict:
        """Fetch and parse an RSS feed with retry logic."""
        return feedparser.parse(url)

    def search_google_news(self, query: str, max_results: int = 10) -> List[NewsArticle]:
        """Search Google News RSS for articles."""
        logger.info(f"Searching Google News for: {query}")

        encoded_query = quote_plus(f"{query} stock OR finance OR earnings")
        url = self.GOOGLE_NEWS_RSS.format(query=encoded_query)

        try:
            feed = self._fetch_feed(url)
            articles = []

            for entry in feed.entries[:max_results]:
                title = self._clean_html(entry.get('title', ''))
                description = self._clean_html(entry.get('summary', entry.get('description', '')))

                source = 'Google News'
                if ' - ' in title:
                    parts = title.rsplit(' - ', 1)
                    title = parts[0]
                    source = parts[1] if len(parts) > 1 else source

                combined_text = f"{title} {description}"

                articles.append(NewsArticle(
                    title=title,
                    description=description[:500] if description else '',
                    source=source,
                    url=entry.get('link', ''),
                    published_date=self._parse_date(entry.get('published', '')),
                    sentiment=SentimentAnalyzer.analyze(combined_text),
                    relevance_score=self._calculate_relevance(combined_text, query),
                    category='general'
                ))

            return articles

        except Exception as e:
            logger.error(f"Error fetching Google News: {e}")
            return []

    def search_newsapi(self, query: str, days_back: int = 7, max_results: int = 10) -> List[NewsArticle]:
        """Search NewsAPI for articles."""
        if not self.news_api_key:
            logger.debug("NewsAPI key not configured, skipping")
            return []

        logger.info(f"Searching NewsAPI for: {query}")

        from_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')

        try:
            response = requests.get(
                "https://newsapi.org/v2/everything",
                params={
                    'q': f"{query} AND (stock OR earnings OR revenue OR market)",
                    'from': from_date,
                    'sortBy': 'relevancy',
                    'pageSize': max_results,
                    'language': 'en',
                    'apiKey': self.news_api_key
                },
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            articles = []
            for item in data.get('articles', []):
                title = item.get('title', '')
                description = item.get('description', '')
                combined_text = f"{title} {description}"

                articles.append(NewsArticle(
                    title=title,
                    description=description[:500] if description else '',
                    source=item.get('source', {}).get('name', 'Unknown'),
                    url=item.get('url', ''),
                    published_date=self._parse_date(item.get('publishedAt', '')),
                    sentiment=SentimentAnalyzer.analyze(combined_text),
                    relevance_score=self._calculate_relevance(combined_text, query),
                    category='general'
                ))

            return articles

        except Exception as e:
            logger.error(f"Error fetching from NewsAPI: {e}")
            return []

    def search_rss_feeds(self, query: str, max_results: int = 10) -> List[NewsArticle]:
        """Search multiple RSS feeds for relevant articles."""
        logger.info(f"Searching RSS feeds for: {query}")

        query_terms = set(query.lower().split())
        all_articles = []

        for feed_name, feed_url in self.RSS_FEEDS.items():
            try:
                feed = self._fetch_feed(feed_url)

                for entry in feed.entries[:30]:
                    title = self._clean_html(entry.get('title', ''))
                    description = self._clean_html(entry.get('summary', entry.get('description', '')))
                    combined = f"{title} {description}".lower()

                    if any(term in combined for term in query_terms):
                        articles_text = f"{title} {description}"
                        all_articles.append(NewsArticle(
                            title=title,
                            description=description[:500] if description else '',
                            source=feed_name.replace('_', ' ').title(),
                            url=entry.get('link', ''),
                            published_date=self._parse_date(entry.get('published', '')),
                            sentiment=SentimentAnalyzer.analyze(articles_text),
                            relevance_score=self._calculate_relevance(articles_text, query),
                            category='general'
                        ))

            except Exception as e:
                logger.warning(f"Error fetching {feed_name}: {e}")

        all_articles.sort(key=lambda x: x.relevance_score, reverse=True)
        return all_articles[:max_results]

    @staticmethod
    def aggregate_sentiment(articles: List[NewsArticle]) -> Dict[str, Any]:
        """Calculate aggregate sentiment from a list of articles."""
        if not articles:
            return {
                "overall_sentiment": "neutral",
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "sentiment_score": 0.0,
                "total_articles": 0
            }

        positive = sum(1 for a in articles if a.sentiment == 'positive')
        negative = sum(1 for a in articles if a.sentiment == 'negative')
        neutral = sum(1 for a in articles if a.sentiment == 'neutral')
        total = len(articles)

        score = (positive - negative) / total if total > 0 else 0

        if score > 0.2:
            overall = 'positive'
        elif score < -0.2:
            overall = 'negative'
        else:
            overall = 'neutral'

        return {
            "overall_sentiment": overall,
            "positive_count": positive,
            "negative_count": negative,
            "neutral_count": neutral,
            "sentiment_score": round(score, 3),
            "total_articles": total
        }


# Global tool instance
_news_tool = NewsSearchTool()


def search_news(
    query: str,
    days_back: int = 7,
    max_results: int = 10,
    category: str = "all"
) -> Dict[str, Any]:
    """
    Search for financial news.

    Args:
        query: Search query (company name, ticker, or topic)
        days_back: Days to search back
        max_results: Maximum number of articles
        category: News category filter (reserved for future use)

    Returns:
        Dictionary with news articles and sentiment analysis
    """
    logger.info(f"search_news called for: {query}")

    try:
        all_articles = []

        # Search multiple sources
        all_articles.extend(_news_tool.search_google_news(query, max_results))
        all_articles.extend(_news_tool.search_newsapi(query, days_back, max_results))
        all_articles.extend(_news_tool.search_rss_feeds(query, max_results))

        # Deduplicate by URL and title
        seen = set()
        unique_articles = []
        for article in all_articles:
            key = (article.url, article.title[:50])
            if key not in seen:
                seen.add(key)
                unique_articles.append(article)

        # Sort by relevance and limit
        unique_articles.sort(key=lambda x: x.relevance_score, reverse=True)
        final_articles = unique_articles[:max_results]

        return {
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "status": "success",
            "total_results": len(final_articles),
            "sentiment_summary": NewsSearchTool.aggregate_sentiment(final_articles),
            "articles": [asdict(a) for a in final_articles]
        }

    except Exception as e:
        logger.error(f"Error in search_news for {query}: {e}", exc_info=True)
        return {
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "error": str(e),
            "articles": []
        }
