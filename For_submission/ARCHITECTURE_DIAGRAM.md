# Investment Research Agent - Architecture Diagram

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Client Layer"]
        UI[Web Frontend / Postman]
    end

    subgraph AWS["AWS Cloud"]
        subgraph API["API Layer"]
            APIGW[API Gateway<br/>REST API]
            CW[CloudWatch<br/>Logs & Metrics]
        end

        subgraph Compute["Compute Layer"]
            Lambda[Lambda Function<br/>Python 3.11<br/>FastAPI + Mangum]
        end

        subgraph AI["AI Layer - Amazon Bedrock"]
            Nova[Amazon Nova Pro<br/>Converse API<br/>Tool Orchestration]
            Titan[Amazon Titan<br/>Embeddings]
        end

        subgraph Storage["Storage Layer"]
            S3[S3 Bucket<br/>SEC Filings<br/>Earnings Reports]
            FAISS[FAISS Index<br/>Vector Store<br/>Lambda /tmp]
        end
    end

    subgraph External["External Data Sources"]
        YF[Yahoo Finance<br/>Market Data API]
        GN[Google News<br/>RSS Feed]
        NAPI[NewsAPI<br/>News Search]
        RSS[Financial RSS<br/>CNBC, MarketWatch]
    end

    UI -->|HTTPS| APIGW
    APIGW -->|Invoke| Lambda
    APIGW -->|Access Logs| CW
    Lambda -->|Logs| CW
    Lambda -->|Converse API| Nova
    Lambda -->|Embed Text| Titan
    Lambda -->|Read Documents| S3
    Lambda -->|Search| FAISS
    Titan -->|Generate| FAISS

    Lambda -->|get_market_data| YF
    Lambda -->|search_news| GN
    Lambda -->|search_news| NAPI
    Lambda -->|search_news| RSS
```

## Data Flow Diagram

```mermaid
sequenceDiagram
    participant U as User
    participant AG as API Gateway
    participant L as Lambda
    participant B as Bedrock Nova Pro
    participant T1 as Market Data Tool
    participant T2 as News Search Tool
    participant T3 as Document Search Tool
    participant YF as Yahoo Finance
    participant GN as Google News
    participant VS as FAISS Vector Store

    U->>AG: POST /analyze
    AG->>L: Invoke Lambda
    L->>B: Converse API (Query + Tools)

    Note over B: Analyze query and decide tools

    B->>L: Tool Use: get_market_data
    L->>T1: Execute tool
    T1->>YF: Fetch stock data
    YF-->>T1: Market data
    T1-->>L: Tool result
    L->>B: Tool result

    B->>L: Tool Use: search_news
    L->>T2: Execute tool
    T2->>GN: Search news
    GN-->>T2: Articles
    T2-->>L: Tool result
    L->>B: Tool result

    B->>L: Tool Use: query_knowledge_base
    L->>T3: Execute tool
    T3->>VS: Semantic search
    VS-->>T3: Relevant chunks
    T3-->>L: Tool result
    L->>B: Tool result

    Note over B: Synthesize analysis

    B-->>L: Final response
    L-->>AG: JSON response
    AG-->>U: Research analysis
```

## Component Architecture

```mermaid
flowchart LR
    subgraph Agent["Agent Orchestrator"]
        direction TB
        O[Orchestrator<br/>orchestrator.py]
        P[Prompts & Tools<br/>prompts.py]
    end

    subgraph Tools["Tool Layer"]
        direction TB
        MD[Market Data Tool<br/>market_data.py]
        NS[News Search Tool<br/>news_search.py]
        DS[Document Search Tool<br/>document_search.py]
    end

    subgraph KB["Knowledge Base"]
        direction TB
        EMB[Embeddings<br/>embeddings.py]
        VS[Vector Store<br/>vector_store.py]
    end

    subgraph API["API Layer"]
        direction TB
        LH[Lambda Handler<br/>lambda_handler.py]
    end

    LH --> O
    O --> P
    O --> MD
    O --> NS
    O --> DS
    DS --> EMB
    DS --> VS
    EMB --> VS
```

## Infrastructure Components

```mermaid
flowchart TB
    subgraph Terraform["Infrastructure as Code - Terraform"]
        direction LR
        TF[main.tf]
        VAR[variables.tf]
        OUT[outputs.tf]
    end

    subgraph Resources["AWS Resources Created"]
        direction TB

        subgraph Network["Network"]
            APIGW2[API Gateway]
            STAGE[Stage: dev/prod]
        end

        subgraph Compute2["Compute"]
            LF[Lambda Function]
            LAYER[Lambda Layer<br/>Dependencies]
        end

        subgraph Storage2["Storage"]
            S3B[S3 Bucket<br/>Encrypted]
        end

        subgraph Security["Security"]
            IAM[IAM Role]
            POLICY[IAM Policy<br/>Least Privilege]
        end

        subgraph Monitoring["Monitoring"]
            LOGS[CloudWatch Logs]
            DASH[CloudWatch Dashboard]
            ALARM[CloudWatch Alarms]
        end
    end

    TF --> Resources
    VAR --> TF
    TF --> OUT
```

## Tool Execution Flow

```mermaid
stateDiagram-v2
    [*] --> ReceiveQuery
    ReceiveQuery --> AnalyzeIntent: Bedrock Converse API

    AnalyzeIntent --> SelectTools: Determine required tools

    SelectTools --> ExecuteMarketData: Need market data
    SelectTools --> ExecuteNews: Need news
    SelectTools --> ExecuteDocSearch: Need documents

    ExecuteMarketData --> CollectResults
    ExecuteNews --> CollectResults
    ExecuteDocSearch --> CollectResults

    CollectResults --> MoreToolsNeeded

    MoreToolsNeeded --> SelectTools: Yes (max 10 iterations)
    MoreToolsNeeded --> SynthesizeResponse: No

    SynthesizeResponse --> ReturnAnalysis
    ReturnAnalysis --> [*]
```

## Security Architecture

```mermaid
flowchart TB
    subgraph Internet
        USER[User Request]
    end

    subgraph AWS_Security["AWS Security Layer"]
        HTTPS[HTTPS/TLS 1.2+]
        CORS[CORS Policy]
    end

    subgraph IAM_Security["IAM Security"]
        ROLE[Lambda Execution Role]
        POLICY2[Least Privilege Policy]
    end

    subgraph Data_Security["Data Security"]
        S3_ENC[S3 Encryption<br/>AES-256]
        S3_BLOCK[S3 Public Access<br/>Blocked]
        ENV[Environment Variables<br/>Sensitive Config]
    end

    subgraph Bedrock_Security["Bedrock Security"]
        BR_IAM[Bedrock IAM Policy]
        BR_LOG[Request Logging]
    end

    USER -->|HTTPS| HTTPS
    HTTPS --> CORS
    CORS --> ROLE
    ROLE --> POLICY2
    POLICY2 --> S3_ENC
    POLICY2 --> BR_IAM
    S3_ENC --> S3_BLOCK
    BR_IAM --> BR_LOG
```

---

## Diagram Legend

| Symbol | Meaning |
|--------|---------|
| Rectangle | AWS Service or Component |
| Cylinder | Database or Storage |
| Arrow | Data Flow Direction |
| Dashed Arrow | Response Flow |
| Subgraph | Logical Grouping |

## Key AWS Services Used

| Service | Purpose |
|---------|---------|
| API Gateway | REST API endpoint, request routing |
| Lambda | Serverless compute, application logic |
| S3 | Document storage, deployment artifacts |
| Bedrock | AI model inference (Nova Pro, Titan) |
| CloudWatch | Logging, metrics, dashboards, alarms |
| IAM | Access control, least privilege |
