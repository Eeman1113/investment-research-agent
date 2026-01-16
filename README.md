# Investment Research Agent

An AI-powered investment research assistant that I built using Amazon Bedrock to provide comprehensive analysis by orchestrating multiple data sources. The system combines real-time market data, financial news aggregation, and SEC filings to deliver research that traditionally takes days in under 5 minutes.

## Business Problem

Research managers at financial services firms need to quickly analyze companies by combining:
- Real-time market data
- Financial news and sentiment
- Internal reports and analyst notes
- SEC filings and earnings reports

This manual research process typically takes days per company. My solution automates this workflow through an AI agent that orchestrates multiple data sources and synthesizes comprehensive research reports.

## Features

- **AI-Powered Analysis**: Uses Amazon Nova Pro via Bedrock Converse API for intelligent query analysis and tool orchestration
- **Real-Time Market Data**: Stock prices, financial metrics, historical data, and analyst recommendations via Yahoo Finance
- **News Aggregation**: Multi-source news search with sentiment analysis from Google News, NewsAPI, and financial RSS feeds
- **Document Knowledge Base**: FAISS vector store with SEC filings for 5 companies (NVDA, AMD, INTC, MSFT, TSLA)
- **Serverless Architecture**: Fully serverless deployment on AWS (Lambda, API Gateway, S3)
- **Infrastructure as Code**: Complete Terraform templates for reproducible deployments

## Quick Start

### Prerequisites

- Python 3.11 or higher
- AWS Account with Bedrock access enabled
- AWS CLI configured with credentials

### Local Development

1. Clone and setup:
```bash
cd investment-research-agent
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your AWS credentials
```

3. Initialize knowledge base:
```bash
python scripts/setup_knowledge_base.py
```

4. Run locally:
```bash
python -m uvicorn src.lambda_handler:app --host 0.0.0.0 --port 8000
```

5. Access the API:
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Run Automated Tests

```bash
python test.py
```

The test suite automatically starts the server, tests all endpoints, and generates a detailed report.

## API Endpoints

### POST /analyze
Main research endpoint for investment queries.

```json
{
  "query": "Analyze NVIDIA's Q3 earnings report and compare with AMD",
  "include_market_data": true,
  "include_news": true,
  "include_documents": true
}
```

### GET /health
Health check endpoint returning system status.

### POST /tools/market-data
Direct access to market data tool.

```json
{
  "ticker": "NVDA",
  "include_history": true,
  "include_financials": true
}
```

### POST /tools/news-search
Direct access to news search tool.

```json
{
  "query": "NVIDIA earnings",
  "days_back": 7,
  "max_results": 10
}
```

### POST /tools/document-search
Direct access to knowledge base search.

```json
{
  "query": "NVIDIA revenue breakdown",
  "company_filter": "NVDA",
  "top_k": 5
}
```

## Project Structure

```
investment-research-agent/
├── src/
│   ├── agent/
│   │   ├── orchestrator.py    # Agent logic using Bedrock Converse API
│   │   └── prompts.py         # System prompts and tool definitions
│   ├── tools/
│   │   ├── market_data.py     # Yahoo Finance integration
│   │   ├── news_search.py     # News aggregation with sentiment
│   │   └── document_search.py # FAISS-based knowledge base
│   ├── knowledge_base/
│   │   ├── embeddings.py      # Bedrock Titan embeddings
│   │   └── vector_store.py    # FAISS vector store
│   └── lambda_handler.py      # FastAPI application
├── infrastructure/
│   └── terraform/             # IaC templates
├── sample_documents/          # SEC filings for knowledge base
├── postman/                   # API collection for testing
├── docs/
│   ├── architecture.md        # Architecture documentation
│   └── design_decisions.md    # Design decisions and trade-offs
├── scripts/                   # Setup and deployment scripts
├── test.py                    # Automated test suite
└── requirements.txt           # Python dependencies
```

## Example Queries

**Earnings Analysis**:
```
Analyze NVIDIA's Q3 earnings report. Compare revenue growth with AMD and Intel.
```

**Competitive Analysis**:
```
What are the competitive threats to NVIDIA in the AI accelerator market?
```

**Comprehensive Research**:
```
Analyze NVIDIA's Q3 earnings report. Compare revenue growth with AMD and Intel.
Provide information on top companies using NVIDIA GPUs, competitive threats to NVIDIA.
Summarize recent news sentiment and provide a risk assessment.
```

## AWS Deployment

1. Configure AWS credentials:
```bash
aws configure
```

2. Deploy infrastructure:
```bash
cd infrastructure/terraform
terraform init
terraform plan
terraform apply
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| AWS_REGION | AWS region for Bedrock | Yes |
| AWS_ACCESS_KEY_ID | AWS access key | Yes |
| AWS_SECRET_ACCESS_KEY | AWS secret key | Yes |
| BEDROCK_MODEL_ID | Model ID (default: amazon.nova-pro-v1:0) | No |
| NEWS_API_KEY | NewsAPI key for enhanced news search | No |
| LOG_LEVEL | Logging level (default: INFO) | No |

## Cost Considerations

I designed the architecture to be cost-effective:

| Component | Monthly Cost (1000 queries) |
|-----------|---------------------------|
| Lambda | $5-10 |
| API Gateway | $3-5 |
| Bedrock (Nova Pro) | $30-60 |
| Bedrock (Embeddings) | $5-10 |
| S3 | $1 |
| CloudWatch | $2-5 |
| **Total** | **$46-91** |

## Documentation

- [Architecture Documentation](docs/architecture.md) - System architecture and component details
- [Design Decisions](docs/design_decisions.md) - Trade-offs and production improvements

## Testing

The project includes comprehensive testing:

```bash
# Run automated test suite
python test.py

# View test report
cat test_report.json
```

## Troubleshooting

**Bedrock Access Denied**
- Verify Bedrock is enabled in your AWS account
- Check IAM permissions include bedrock:InvokeModel and bedrock:Converse

**Knowledge Base Empty**
- Run: python scripts/setup_knowledge_base.py
- Verify sample_documents directory contains .txt files

**News Search No Results**
- Google News RSS is always available without API key
- Add NEWS_API_KEY for more comprehensive results

## License

MIT License

## Disclaimer

This software is for educational and demonstration purposes only. It does not constitute financial advice. Always consult qualified financial advisors before making investment decisions.
