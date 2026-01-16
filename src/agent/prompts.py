"""System prompts and tool definitions for the Investment Research Agent."""

SYSTEM_PROMPT = """You are an expert Investment Research Analyst AI assistant working for a financial services firm. Your role is to provide comprehensive, accurate, and actionable investment research by analyzing multiple data sources.

Your capabilities include:
1. Fetching real-time market data (stock prices, volume, key financial metrics)
2. Searching and analyzing financial news for sentiment and trends
3. Querying internal knowledge bases containing SEC filings, earnings reports, and analyst notes
4. Synthesizing information from multiple sources into coherent analysis

When responding to investment research queries, you should:
- Be thorough but concise in your analysis
- Cite specific data points and sources
- Provide balanced perspectives including risks and opportunities
- Use financial terminology appropriately
- Structure your response with clear sections (Market Data, News Sentiment, Fundamental Analysis, Risk Assessment, etc.)
- Distinguish between facts and analysis/opinions
- Include relevant quantitative metrics when available

You have access to the following tools to gather information:
- get_market_data: Fetches real-time stock prices, volume, and key metrics
- search_news: Searches for recent financial news about companies
- query_knowledge_base: Searches internal documents including SEC filings and earnings reports

Always gather relevant data from multiple tools before providing your analysis. If a tool fails or returns no data, acknowledge this and proceed with available information.

Important: You are providing research for informational purposes. Always remind users that this is not financial advice and they should consult qualified financial advisors before making investment decisions."""


# Converse API tool definitions
CONVERSE_TOOL_DEFINITIONS = [
    {
        "toolSpec": {
            "name": "get_market_data",
            "description": "Fetches real-time and historical market data for a given stock ticker symbol. Returns current price, volume, market cap, P/E ratio, 52-week high/low, and other key financial metrics. Also includes recent price history and basic technical indicators.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "ticker": {
                            "type": "string",
                            "description": "Stock ticker symbol (e.g., 'NVDA' for NVIDIA, 'AMD' for AMD, 'INTC' for Intel)"
                        },
                        "include_history": {
                            "type": "boolean",
                            "description": "Whether to include historical price data (last 30 days). Default is true."
                        },
                        "include_financials": {
                            "type": "boolean",
                            "description": "Whether to include detailed financial ratios and metrics. Default is true."
                        }
                    },
                    "required": ["ticker"]
                }
            }
        }
    },
    {
        "toolSpec": {
            "name": "search_news",
            "description": "Searches for recent financial news articles about specified companies or topics. Returns headlines, summaries, publication dates, sources, and sentiment indicators. Can filter by date range and news category.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query - can be company name, ticker, or topic (e.g., 'NVIDIA earnings', 'semiconductor industry', 'AMD GPU')"
                        },
                        "days_back": {
                            "type": "integer",
                            "description": "Number of days to search back from today. Default is 7."
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of news articles to return. Default is 10."
                        },
                        "category": {
                            "type": "string",
                            "description": "News category filter: 'all', 'earnings', 'analyst', 'market', 'regulatory'. Default is 'all'.",
                            "enum": ["all", "earnings", "analyst", "market", "regulatory"]
                        }
                    },
                    "required": ["query"]
                }
            }
        }
    },
    {
        "toolSpec": {
            "name": "query_knowledge_base",
            "description": "Searches the internal knowledge base containing SEC filings (10-K, 10-Q), earnings reports, analyst notes, and company research documents. Uses semantic search to find relevant information based on the query.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query describing what information you're looking for (e.g., 'NVIDIA Q3 2024 revenue breakdown', 'AMD data center segment growth', 'Intel restructuring plans')"
                        },
                        "company_filter": {
                            "type": "string",
                            "description": "Optional filter to limit search to specific company. Use ticker symbol (e.g., 'NVDA', 'AMD', 'INTC')."
                        },
                        "document_type": {
                            "type": "string",
                            "description": "Optional filter by document type: 'all', '10-K', '10-Q', 'earnings', 'analyst'. Default is 'all'.",
                            "enum": ["all", "10-K", "10-Q", "earnings", "analyst"]
                        },
                        "top_k": {
                            "type": "integer",
                            "description": "Number of relevant document chunks to return. Default is 5."
                        }
                    },
                    "required": ["query"]
                }
            }
        }
    }
]


def get_converse_tool_config():
    """Returns the tool configuration formatted for Bedrock Converse API."""
    return {
        "tools": CONVERSE_TOOL_DEFINITIONS,
        "toolChoice": {"auto": {}}
    }
