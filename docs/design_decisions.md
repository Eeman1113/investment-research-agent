# Design Decisions and Trade-offs

## Overview

This document explains the key architectural decisions I made while building the Investment Research Agent, the challenges I faced during development, and potential improvements for a production deployment.

## Design Decisions

### 1. Agent Framework: Amazon Bedrock Converse API

**Decision**: I chose to use Amazon Bedrock's native Converse API with tool use capability instead of frameworks like LangChain or AutoGPT.

**Rationale**:
- Direct integration with AWS services reduces complexity
- Lower latency due to no framework overhead
- Better cost control through direct API calls
- Simpler deployment and maintenance
- Native support for tool orchestration without additional dependencies

**Trade-off**: Less abstraction means more code to handle tool orchestration manually, but this provides greater control and transparency over the agent behavior.

### 2. Model Selection: Amazon Nova Pro

**Decision**: I selected Amazon Nova Pro as the primary model instead of Claude or other alternatives.

**Rationale**:
- No additional approval process required (unlike Anthropic models)
- Cost-effective pricing for the capability level
- Native AWS service with consistent availability
- Full support for tool use via Converse API
- Good balance of speed and intelligence for research tasks

**Trade-off**: Nova Pro may have slightly different reasoning patterns than Claude. For production, I would recommend testing with multiple models to find the best fit.

### 3. Vector Store: FAISS with Lambda

**Decision**: I implemented FAISS (Facebook AI Similarity Search) packaged with Lambda instead of Amazon OpenSearch Serverless or Bedrock Knowledge Base.

**Rationale**:
- Zero additional infrastructure cost
- Faster cold starts compared to OpenSearch
- Sufficient capacity for 5-10 company documents
- No cluster management required
- Works well with Lambda's /tmp storage for index persistence

**Trade-off**: Limited to approximately 512MB index size in Lambda. For larger deployments, I would migrate to EFS mount or OpenSearch.

### 4. Market Data: Yahoo Finance

**Decision**: I integrated the yfinance library for market data instead of paid APIs like Bloomberg or Refinitiv.

**Rationale**:
- Free and no API key required
- Comprehensive data coverage (quotes, history, financials, analyst ratings)
- Well-maintained Python library with good documentation
- Sufficient for demonstration and development purposes

**Trade-off**: Rate limits and occasional reliability issues exist. A production system should use paid financial data providers with SLAs.

### 5. News Sources: Multi-Source Aggregation

**Decision**: I aggregated news from Google News RSS, NewsAPI, and financial RSS feeds rather than relying on a single source.

**Rationale**:
- Redundancy ensures news availability even if one source fails
- Free tier availability reduces operational costs
- Broad coverage of financial news topics
- Built-in sentiment analysis provides additional value

**Trade-off**: Less accurate than premium news APIs like Dow Jones or Refinitiv. RSS feeds may have delays of several minutes.

### 6. Embeddings: Amazon Titan

**Decision**: I used Amazon Titan Embeddings for document vectorization.

**Rationale**:
- Native AWS integration simplifies architecture
- Good quality embeddings for financial text
- No external API dependencies
- Consistent with Bedrock ecosystem

**Trade-off**: May not be as specialized as financial-specific embedding models. For production, I would evaluate fine-tuned alternatives.

### 7. API Framework: FastAPI with Mangum

**Decision**: I built the API layer using FastAPI with Mangum for Lambda adaptation.

**Rationale**:
- Automatic OpenAPI documentation generation
- Type validation with Pydantic models
- Async support for concurrent operations
- Seamless Lambda integration via Mangum
- Full local development capability

**Trade-off**: Slight cold start overhead compared to plain Lambda handlers. For latency-critical applications, I would consider direct handlers.

### 8. Infrastructure: Terraform

**Decision**: I chose Terraform for Infrastructure as Code instead of CDK or SAM.

**Rationale**:
- Provider-agnostic approach (not locked to AWS)
- Large community and extensive documentation
- Mature state management capabilities
- Clear, declarative resource definitions
- Easy to review and audit

**Trade-off**: More verbose than CDK for complex logic. Requires separate Terraform knowledge.

## Challenges Faced

### 1. Lambda Package Size

**Challenge**: Including all dependencies (FAISS, pandas, numpy) exceeded Lambda's 250MB deployment limit.

**Solution**: I created a Lambda Layer for dependencies and stripped unnecessary files. The layer approach also improves cold start times by caching dependencies.

### 2. Cold Start Latency

**Challenge**: Initial requests took 10-15 seconds due to model loading and library imports.

**Solution**: I implemented lazy initialization of components and optimized import statements. For production, I would enable provisioned concurrency.

### 3. Tool Orchestration Complexity

**Challenge**: Managing multi-step tool calls and handling failures gracefully required careful design.

**Solution**: I implemented iteration limits, per-tool error handling, and clear result formatting. The agent can recover from individual tool failures.

### 4. Document Chunking Strategy

**Challenge**: Balancing chunk size for sufficient context while maintaining search relevance.

**Solution**: I used 1000-character chunks with 200-character overlap, preserving paragraph boundaries. This maintains context across chunk boundaries.

### 5. News Sentiment Accuracy

**Challenge**: Rule-based sentiment analysis has limited accuracy for nuanced financial text.

**Solution**: I implemented multi-keyword matching with financial-specific terms. Production deployments should use ML-based sentiment models.

## Production Improvements

### 1. High Availability

- Deploy across multiple AWS regions
- Use Route 53 for DNS failover
- Implement read replicas for vector store

### 2. Enhanced Security

- Implement AWS WAF for API protection
- Add request rate limiting
- Enable AWS Shield for DDoS protection
- Use AWS Secrets Manager for API keys

### 3. Performance Optimization

- Enable provisioned concurrency for Lambda
- Implement response caching with ElastiCache
- Use S3 Select for document filtering
- Consider ARM-based Lambda (Graviton) for cost savings

### 4. Data Quality

- Integrate premium financial data APIs (Bloomberg, Refinitiv)
- Add real-time streaming data via Kinesis
- Implement data validation pipelines
- Add audit logging for compliance

### 5. Monitoring and Observability

- Implement distributed tracing with X-Ray
- Add custom metrics for business KPIs
- Set up alerting via PagerDuty or OpsGenie
- Create operational runbooks

### 6. Scalability

- Migrate to OpenSearch for larger document sets
- Implement queue-based processing with SQS
- Add batch processing capability for bulk analysis
- Consider ECS or EKS for compute-intensive workloads

### 7. User Experience

- Add user authentication with Cognito
- Implement conversation history and context
- Add export capabilities (PDF reports)
- Create mobile-responsive frontend

### 8. Compliance

- Implement data retention policies
- Add GDPR/CCPA compliance features
- Create audit trails for all queries
- Document data lineage

## Cost Estimation

For a typical deployment handling 1000 queries per month:

| Component | Monthly Cost (USD) |
|-----------|-------------------|
| Lambda | 5-10 |
| API Gateway | 3-5 |
| Bedrock (Nova Pro) | 30-60 |
| Bedrock (Titan Embeddings) | 5-10 |
| S3 | 1 |
| CloudWatch | 2-5 |
| **Total** | **46-91** |

Note: Costs scale primarily with Bedrock usage. Production deployments with higher volume should negotiate enterprise pricing.

## Conclusion

I designed this architecture to prioritize simplicity, cost-effectiveness, and demonstration capability while providing a clear path to production readiness. The serverless approach minimizes operational overhead and scales automatically with demand. The modular tool design allows for easy extension and replacement of data sources as requirements evolve.
