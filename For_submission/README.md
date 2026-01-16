# Investment Research Agent

An AI-powered investment research assistant that I built using Amazon Bedrock to automate company analysis. The system reduces research time from days to under 5 minutes by orchestrating multiple data sources including real-time market data, financial news, and SEC filings.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Setup Instructions](#setup-instructions)
3. [Running the Application](#running-the-application)
4. [Running Tests](#running-tests)
5. [API Usage](#api-usage)
6. [Demo Queries](#demo-queries)
7. [AWS Deployment](#aws-deployment)
8. [Project Structure](#project-structure)
9. [Documentation](#documentation)

---

## Prerequisites

Before setting up the project, ensure you have the following:

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | 3.11+ | Required for all dependencies |
| AWS Account | - | With Bedrock access enabled |
| AWS CLI | 2.x | Configured with credentials |
| Git | - | For cloning the repository |

### AWS Permissions Required

Your AWS IAM user/role needs the following permissions:
- `bedrock:InvokeModel`
- `bedrock:Converse`
- `s3:GetObject`, `s3:PutObject`, `s3:ListBucket`
- `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents`

---

## Setup Instructions

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd investment-research-agent
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
```

Edit the `.env` file with your AWS credentials:

```env
# AWS Configuration (Required)
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here

# Bedrock Configuration (Optional - defaults shown)
BEDROCK_MODEL_ID=amazon.nova-pro-v1:0
BEDROCK_EMBEDDING_MODEL_ID=amazon.titan-embed-text-v1

# News API (Optional - enhances news search)
NEWS_API_KEY=your_newsapi_key_here

# Local Development
LOCAL_MODE=true
VECTOR_STORE_PATH=./data/vector_store
LOG_LEVEL=INFO
```

### Step 5: Initialize Knowledge Base

```bash
# Create data directory and initialize vector store with SEC filings
python scripts/setup_knowledge_base.py
```

Expected output:
```
Initializing knowledge base...
Processing nvda_10q_q3_2024.txt...
Processing amd_10q_q3_2024.txt...
Processing intc_10q_q3_2024.txt...
Processing msft_10q_q1_fy2025.txt...
Processing tsla_10q_q3_2024.txt...
Knowledge base initialized with 89 chunks from 5 documents
```

### Step 6: Verify Setup

```bash
# Run automated tests to verify everything works
python test.py
```

Expected output:
```
Total Tests: 7
Passed: 7
Failed: 0
Success Rate: 100.0%
```

---

## Running the Application

### Option 1: Using the Run Script

```bash
./scripts/run_local.sh
```

### Option 2: Direct Command

```bash
source venv/bin/activate
python -m uvicorn src.lambda_handler:app --host 0.0.0.0 --port 8000
```

### Option 3: With Auto-reload (Development)

```bash
python -m uvicorn src.lambda_handler:app --host 0.0.0.0 --port 8000 --reload
```

Once running, access:
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

---

## Running Tests

### Automated Test Suite

The test suite automatically starts the server, runs all tests, and generates a report:

```bash
python test.py
```

### Manual Testing with curl

```bash
# Health check
curl http://localhost:8000/health

# Market data
curl -X POST http://localhost:8000/tools/market-data \
  -H "Content-Type: application/json" \
  -d '{"ticker": "NVDA", "include_history": true, "include_financials": true}'

# News search
curl -X POST http://localhost:8000/tools/news-search \
  -H "Content-Type: application/json" \
  -d '{"query": "NVIDIA earnings", "days_back": 7, "max_results": 5}'

# Document search
curl -X POST http://localhost:8000/tools/document-search \
  -H "Content-Type: application/json" \
  -d '{"query": "NVIDIA revenue data center", "company_filter": "NVDA", "top_k": 3}'

# Full analysis
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"query": "What is NVIDIA current stock price and Q3 2024 revenue?", "include_market_data": true, "include_news": false, "include_documents": true}'
```

### Testing with Postman

Import the Postman collection from `postman/investment_research_agent.json`

---

## API Usage

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Health check |
| POST | /analyze | Main research endpoint |
| POST | /tools/market-data | Get stock market data |
| POST | /tools/news-search | Search financial news |
| POST | /tools/document-search | Search knowledge base |

### Request/Response Examples

#### POST /analyze

Request:
```json
{
  "query": "Analyze NVIDIA's Q3 earnings and compare with AMD",
  "include_market_data": true,
  "include_news": true,
  "include_documents": true
}
```

Response:
```json
{
  "request_id": "req_20240116143000123456",
  "query": "Analyze NVIDIA's Q3 earnings and compare with AMD",
  "analysis": "Based on my analysis...",
  "sources_used": ["get_market_data", "search_news", "query_knowledge_base"],
  "tool_calls": [...],
  "tokens_used": {"input": 8000, "output": 900},
  "processing_time_seconds": 15.5,
  "timestamp": "2024-01-16T14:30:00",
  "disclaimer": "This analysis is for informational purposes only..."
}
```

---

## Demo Queries

The following queries demonstrate the system capabilities:

### Query 1: Earnings Analysis
```
Analyze NVIDIA's Q3 earnings report. Compare revenue growth with AMD and Intel.
```

### Query 2: Competitive Analysis
```
What are the competitive threats to NVIDIA in the AI accelerator market?
```

### Query 3: Cross-Company Analysis
```
Compare AI infrastructure investments by Microsoft and Tesla. How much are they spending on NVIDIA GPUs?
```

---

## AWS Deployment

### Using Terraform

```bash
# Navigate to terraform directory
cd infrastructure/terraform

# Initialize Terraform
terraform init

# Review the plan
terraform plan

# Deploy
terraform apply
```

### Environment Variables for Production

Set these in Lambda environment configuration:
- `AWS_REGION`
- `BEDROCK_MODEL_ID`
- `BEDROCK_EMBEDDING_MODEL_ID`
- `NEWS_API_KEY` (optional)
- `LOG_LEVEL`
- `LOCAL_MODE=false`

---

## Project Structure

```
investment-research-agent/
├── src/
│   ├── agent/
│   │   ├── orchestrator.py      # AI agent with Bedrock Converse API
│   │   └── prompts.py           # System prompts and tool definitions
│   ├── tools/
│   │   ├── market_data.py       # Yahoo Finance integration
│   │   ├── news_search.py       # News aggregation with sentiment
│   │   └── document_search.py   # FAISS vector search
│   ├── knowledge_base/
│   │   ├── embeddings.py        # Bedrock Titan embeddings
│   │   └── vector_store.py      # FAISS vector store
│   └── lambda_handler.py        # FastAPI application
├── infrastructure/
│   └── terraform/               # IaC templates
├── sample_documents/            # SEC filings (5 companies)
├── postman/                     # API collection
├── scripts/
│   ├── setup_knowledge_base.py  # Initialize vector store
│   ├── run_local.sh             # Run locally
│   ├── build_lambda.sh          # Build Lambda package
│   ├── build_layer.sh           # Build Lambda layer
│   └── deploy.sh                # Deploy to AWS
├── For_submission/
│   ├── README.md                # This file
│   ├── DESIGN_DOCUMENT.md       # Design choices and trade-offs
│   └── ARCHITECTURE_DIAGRAM.md  # Mermaid architecture diagrams
├── test.py                      # Automated test suite
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
└── README.md                    # Project README
```

---

## Documentation

| Document | Description |
|----------|-------------|
| [DESIGN_DOCUMENT.md](DESIGN_DOCUMENT.md) | Design choices, challenges, production improvements |
| [ARCHITECTURE_DIAGRAM.md](ARCHITECTURE_DIAGRAM.md) | Mermaid diagrams of AWS architecture |
| [../docs/architecture.md](../docs/architecture.md) | Detailed architecture documentation |
| [../docs/design_decisions.md](../docs/design_decisions.md) | Extended design decisions |

---

## Troubleshooting

### Common Issues

**1. Bedrock Access Denied**
```
Error: AccessDeniedException
```
Solution: Verify your AWS credentials have `bedrock:InvokeModel` and `bedrock:Converse` permissions.

**2. Knowledge Base Empty**
```
Error: No results found
```
Solution: Run `python scripts/setup_knowledge_base.py` to initialize the vector store.

**3. Module Not Found**
```
Error: ModuleNotFoundError
```
Solution: Ensure virtual environment is activated and run `pip install -r requirements.txt`.

**4. Port Already in Use**
```
Error: Address already in use
```
Solution: Kill existing process or use a different port: `--port 8001`

---

## Contact

For questions or issues, please refer to the project documentation or raise an issue in the repository.
