"""Investment Research Tools Module."""
from .market_data import get_market_data, MarketDataTool
from .news_search import search_news, NewsSearchTool
from .document_search import query_knowledge_base, DocumentSearchTool

__all__ = [
    "get_market_data",
    "MarketDataTool",
    "search_news",
    "NewsSearchTool",
    "query_knowledge_base",
    "DocumentSearchTool"
]
