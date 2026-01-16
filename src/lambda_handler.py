"""FastAPI Application for Investment Research Agent."""
import logging
import os
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from mangum import Mangum

from .agent.orchestrator import InvestmentResearchAgent
from .tools.market_data import get_market_data
from .tools.news_search import search_news
from .tools.document_search import query_knowledge_base, initialize_knowledge_base

# Configure logging
log_level = os.environ.get('LOG_LEVEL', 'INFO')
logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Request/Response Models
class ResearchRequest(BaseModel):
    """Request model for research queries."""
    query: str = Field(..., min_length=10, description="Investment research query")
    include_market_data: bool = Field(True, description="Include real-time market data")
    include_news: bool = Field(True, description="Include news analysis")
    include_documents: bool = Field(True, description="Include knowledge base search")

    model_config = {
        "json_schema_extra": {
            "example": {
                "query": "Analyze NVIDIA's Q3 earnings report and compare revenue growth with AMD.",
                "include_market_data": True,
                "include_news": True,
                "include_documents": True
            }
        }
    }


class ResearchResponse(BaseModel):
    """Response model for research results."""
    request_id: str
    query: str
    analysis: str
    sources_used: list
    tool_calls: list
    tokens_used: dict
    processing_time_seconds: float
    timestamp: str
    disclaimer: str = (
        "This analysis is for informational purposes only and does not constitute "
        "financial advice. Please consult a qualified financial advisor before "
        "making investment decisions."
    )


class MarketDataRequest(BaseModel):
    """Request model for market data."""
    ticker: str = Field(..., description="Stock ticker symbol")
    include_history: bool = Field(True, description="Include price history")
    include_financials: bool = Field(True, description="Include financial metrics")


class NewsSearchRequest(BaseModel):
    """Request model for news search."""
    query: str = Field(..., description="News search query")
    days_back: int = Field(7, ge=1, le=30, description="Days to search back")
    max_results: int = Field(10, ge=1, le=50, description="Max results")


class DocumentSearchRequest(BaseModel):
    """Request model for document search."""
    query: str = Field(..., description="Search query")
    company_filter: Optional[str] = Field(None, description="Company ticker filter")
    document_type: str = Field("all", description="Document type filter")
    top_k: int = Field(5, ge=1, le=20, description="Number of results")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    version: str
    components: dict


# Initialize FastAPI app
app = FastAPI(
    title="Investment Research Agent API",
    description="AI-powered investment research assistant using Amazon Bedrock",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
cors_origins = os.environ.get('CORS_ORIGINS', '*').split(',')
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global agent instance (lazy initialization)
_agent: Optional[InvestmentResearchAgent] = None


def get_agent() -> InvestmentResearchAgent:
    """Get or create the agent instance."""
    global _agent
    if _agent is None:
        region = os.environ.get('AWS_REGION', 'us-east-1')
        model_id = os.environ.get('BEDROCK_MODEL_ID', 'amazon.nova-pro-v1:0')

        _agent = InvestmentResearchAgent(region_name=region, model_id=model_id)

        # Register tools
        _agent.register_tool('get_market_data', get_market_data)
        _agent.register_tool('search_news', search_news)
        _agent.register_tool('query_knowledge_base', query_knowledge_base)

        logger.info("Agent initialized with all tools")

    return _agent


# API Endpoints
@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check API and component health."""
    try:
        agent = get_agent()
        health = agent.health_check()
    except Exception as e:
        health = {"agent": "error", "error": str(e)}

    return HealthResponse(
        status="healthy" if health.get("agent") == "healthy" else "degraded",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        components=health
    )


@app.post("/analyze", response_model=ResearchResponse, tags=["Research"])
async def analyze_investment(request: ResearchRequest):
    """
    Process an investment research query.

    This endpoint orchestrates the AI agent to analyze the query
    using multiple data sources and provide comprehensive research.
    """
    start_time = datetime.now()
    request_id = f"req_{start_time.strftime('%Y%m%d%H%M%S%f')}"

    logger.info(f"Processing research request {request_id}: {request.query[:100]}...")

    try:
        agent = get_agent()
        response = agent.analyze(request.query)
        processing_time = (datetime.now() - start_time).total_seconds()

        if response.error:
            logger.warning(f"Request {request_id} completed with error: {response.error}")

        return ResearchResponse(
            request_id=request_id,
            query=request.query,
            analysis=response.content,
            sources_used=response.sources_used,
            tool_calls=response.tool_calls,
            tokens_used=response.tokens_used,
            processing_time_seconds=round(processing_time, 2),
            timestamp=datetime.now().isoformat()
        )

    except Exception as e:
        logger.error(f"Error processing request {request_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@app.post("/tools/market-data", tags=["Tools"])
async def get_market_data_endpoint(request: MarketDataRequest):
    """Get real-time market data for a stock."""
    try:
        result = get_market_data(
            ticker=request.ticker,
            include_history=request.include_history,
            include_financials=request.include_financials
        )
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Error fetching market data: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/news-search", tags=["Tools"])
async def search_news_endpoint(request: NewsSearchRequest):
    """Search for financial news."""
    try:
        result = search_news(
            query=request.query,
            days_back=request.days_back,
            max_results=request.max_results
        )
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Error searching news: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/document-search", tags=["Tools"])
async def search_documents_endpoint(request: DocumentSearchRequest):
    """Search the knowledge base."""
    try:
        result = query_knowledge_base(
            query=request.query,
            company_filter=request.company_filter,
            document_type=request.document_type,
            top_k=request.top_k
        )
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Error searching documents: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/initialize-kb", tags=["Admin"])
async def initialize_knowledge_base_endpoint(documents_dir: str = "./sample_documents"):
    """Initialize the knowledge base from documents."""
    try:
        result = initialize_knowledge_base(documents_dir)
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Error initializing knowledge base: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/admin/kb-stats", tags=["Admin"])
async def get_knowledge_base_stats():
    """Get statistics about the knowledge base."""
    try:
        from .tools.document_search import _get_document_tool
        tool = _get_document_tool()
        return JSONResponse(content=tool.get_available_documents())
    except Exception as e:
        logger.error(f"Error getting KB stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# Lambda handler for AWS deployment
handler = Mangum(app, lifespan="off")


def lambda_handler(event, context):
    """AWS Lambda entry point."""
    logger.info(f"Lambda invoked: {event.get('httpMethod', 'unknown')}")
    return handler(event, context)


# Local development
if __name__ == "__main__":
    import uvicorn
    from dotenv import load_dotenv

    load_dotenv()
    uvicorn.run("src.lambda_handler:app", host="0.0.0.0", port=8000, reload=True)
