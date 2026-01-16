# Investment Research Agent - Architecture Documentation

## System Overview

The Investment Research Agent is an AI-powered system that I built to provide comprehensive investment research by orchestrating multiple data sources through Amazon Bedrock. The system uses Amazon Nova Pro for intelligent query analysis and tool orchestration, combined with real-time market data, financial news aggregation, and a vector-based knowledge base containing SEC filings.

## Architecture Diagram

```
                                INVESTMENT RESEARCH AGENT ARCHITECTURE

    +------------------+
    |                  |
    |   Web Frontend   |
    |   (Static S3)    |
    |                  |
    +--------+---------+
             |
             | HTTPS
             v
    +------------------+         +-------------------+
    |                  |         |                   |
    |   API Gateway    +-------->+   CloudWatch      |
    |   (REST API)     |         |   Logs/Metrics    |
    |                  |         |                   |
    +--------+---------+         +-------------------+
             |
             | Lambda Proxy
             v
    +------------------+
    |                  |
    |  Lambda Function |
    |  (Python 3.11)   |
    |                  |
    +--------+---------+
             |
             | FastAPI + Mangum
             v
    +------------------+
    |                  |
    |  Agent           |
    |  Orchestrator    |
    |  (Converse API)  |
    +--------+---------+
             |
     +-------+-------+-------+
     |       |       |       |
     v       v       v       v
+--------+ +-----+ +------+ +--------+
|Bedrock | |Tool:| |Tool: | |Tool:   |
|Nova    | |Mkt  | |News  | |Doc     |
|Pro     | |Data | |Search| |Search  |
+--------+ +--+--+ +--+---+ +---+----+
              |       |         |
              v       v         v
         +--------+ +-----+ +--------+
         |Yahoo   | |RSS/ | |FAISS   |
         |Finance | |News | |Vector  |
         |API     | |APIs | |Store   |
         +--------+ +-----+ +---+----+
                                |
                                v
                         +------------+
                         |    S3      |
                         | Documents  |
                         +------------+


    DATA FLOW:

    1. User Query --> API Gateway --> Lambda
    2. Lambda --> Bedrock Nova Pro (Agent Orchestration via Converse API)
    3. Nova Pro analyzes query, decides which tools to invoke
    4. Tools fetch data: Market (Yahoo Finance), News (RSS/APIs), Documents (FAISS)
    5. Nova Pro synthesizes results into comprehensive analysis
    6. Response returned to user through API Gateway

```

## Component Details

### 1. API Gateway
- Type: REST API with Lambda Proxy Integration
- Purpose: Expose the agent via HTTP endpoints
- Endpoints:
  - POST /analyze - Main research query endpoint
  - GET /health - Health check
  - POST /tools/market-data - Direct market data access
  - POST /tools/news-search - Direct news search
  - POST /tools/document-search - Direct knowledge base search
  - POST /admin/initialize-kb - Initialize knowledge base

### 2. Lambda Function
- Runtime: Python 3.11
- Memory: 1024 MB
- Timeout: 300 seconds (5 minutes)
- Framework: FastAPI with Mangum adapter
- Layers: Dependencies packaged separately

### 3. Agent Orchestrator
- Model: Amazon Nova Pro via Amazon Bedrock Converse API
- Capability: Native tool use with automatic orchestration
- Max Iterations: 10 tool calls per query
- Response Format: Structured analysis with source citations

### 4. Market Data Tool
- Data Source: Yahoo Finance (yfinance library)
- Features:
  - Real-time stock quotes
  - Historical price data (configurable periods)
  - Financial metrics (P/E, EPS, margins, ratios)
  - Analyst recommendations

### 5. News Search Tool
- Data Sources:
  - Google News RSS (primary, always available)
  - NewsAPI (optional, requires API key)
  - Financial RSS feeds (Yahoo Finance, CNBC, MarketWatch)
- Features:
  - Keyword-based search
  - Rule-based sentiment analysis
  - Date filtering
  - Source deduplication

### 6. Document Knowledge Base
- Vector Store: FAISS (CPU version)
- Embeddings: Amazon Titan Embeddings via Bedrock
- Document Processing:
  - Paragraph-aware chunking with overlap
  - Metadata extraction (company, document type, period)
  - Filtering by company or document type
- Storage: S3 for source documents, Lambda /tmp for index

### 7. S3 Bucket
- Purpose: Store SEC filings, earnings reports, and Lambda deployment artifacts
- Encryption: AES-256 server-side encryption
- Versioning: Enabled for document tracking
- Access: Private (Lambda IAM role only)

### 8. CloudWatch
- Log Groups: Lambda and API Gateway access logs
- Dashboard: Custom metrics visualization
- Alarms: Error rate and duration threshold alerts
- Retention: 30 days

## Security Considerations

1. IAM Roles: Least privilege principle for Lambda execution role
2. Encryption: Data encrypted at rest (S3) and in transit (HTTPS)
3. No Public Access: S3 bucket blocked from public access
4. Secrets Management: Environment variables for API keys (Secrets Manager recommended for production)
5. CORS: Configurable via environment variable

## Scalability

1. Lambda Concurrency: Auto-scaling based on request volume
2. API Gateway: Automatic scaling with burst limits
3. Vector Store: Pre-computed embeddings for sub-second retrieval
4. Cold Start Mitigation: Lazy initialization, provisioned concurrency available

## Cost Optimization

1. Lambda: Pay-per-invocation pricing model
2. Bedrock: Token-based pricing (Nova Pro is cost-effective)
3. S3: Standard storage class with lifecycle policies
4. CloudWatch: Minimal retention period (30 days)
5. No idle costs: Serverless architecture eliminates baseline infrastructure costs
