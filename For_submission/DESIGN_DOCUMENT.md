# Investment Research Agent - Design Document

## Executive Summary

I built an AI-powered Investment Research Agent that reduces company analysis time from days to under 5 minutes. The system uses Amazon Bedrock with Amazon Nova Pro to orchestrate multiple data sources including real-time market data, financial news, and SEC filings.

---

## Design Choices

### 1. Amazon Bedrock with Converse API

I selected Amazon Bedrock as the AI backbone for several reasons:

- **Native AWS Integration**: Simplifies architecture by staying within the AWS ecosystem
- **Converse API**: Provides a unified interface for tool orchestration without framework dependencies
- **Model Flexibility**: Easy to switch between models (Nova Pro, Claude, etc.) without code changes
- **No Framework Overhead**: Direct API calls reduce latency compared to LangChain or similar frameworks

I chose Amazon Nova Pro over Claude because it requires no additional approval process and offers cost-effective pricing for the capability level.

### 2. Serverless Architecture

I implemented a fully serverless architecture using Lambda and API Gateway:

- **Cost Efficiency**: Pay only for actual usage with no idle infrastructure costs
- **Auto-scaling**: Handles traffic spikes automatically without manual intervention
- **Reduced Operations**: No servers to manage, patch, or monitor
- **Fast Deployment**: Infrastructure as Code enables reproducible deployments

### 3. FAISS Vector Store

I chose FAISS over Amazon OpenSearch Serverless for the knowledge base:

- **Zero Additional Cost**: Runs within Lambda without separate infrastructure
- **Sufficient Scale**: Handles 5-10 company documents efficiently
- **Fast Retrieval**: Sub-second search with pre-computed embeddings
- **Simple Operations**: No cluster management required

### 4. Multi-Source News Aggregation

I implemented redundant news sources (Google News RSS, NewsAPI, financial RSS feeds):

- **Reliability**: If one source fails, others provide coverage
- **Cost Control**: Free tier availability reduces operational costs
- **Broad Coverage**: Multiple perspectives on financial news

---

## Challenges Faced

### 1. Bedrock Model Access

**Challenge**: Claude models required Anthropic use case approval, blocking initial development.

**Solution**: I switched to Amazon Nova Pro, which is automatically available in all AWS commercial regions. This required updating the API format from invoke_model to the Converse API.

### 2. Tool Orchestration Complexity

**Challenge**: Managing multi-step tool calls with proper error handling and iteration limits.

**Solution**: I implemented a robust orchestration loop with:
- Maximum iteration limits (10 calls per query)
- Per-tool error handling that allows graceful degradation
- Clear result formatting for the AI to process

### 3. Lambda Package Size

**Challenge**: Dependencies (FAISS, pandas, numpy) exceeded Lambda's 250MB limit.

**Solution**: I created a Lambda Layer for dependencies and optimized imports. The layer approach also improves cold start times by caching dependencies.

### 4. Document Chunking Strategy

**Challenge**: Balancing chunk size for sufficient context while maintaining search relevance.

**Solution**: I used 1000-character chunks with 200-character overlap, preserving paragraph boundaries to maintain semantic coherence.

---

## Production Improvements

### Security Enhancements

- Implement AWS WAF for API protection against common attacks
- Use AWS Secrets Manager instead of environment variables for API keys
- Add request rate limiting to prevent abuse
- Enable AWS Shield for DDoS protection

### Performance Optimization

- Enable provisioned concurrency for Lambda to eliminate cold starts
- Implement response caching with ElastiCache for repeated queries
- Use ARM-based Lambda (Graviton) for better price-performance ratio
- Add connection pooling for external API calls

### Scalability

- Migrate to Amazon OpenSearch Serverless for larger document sets (100+ companies)
- Implement queue-based processing with SQS for batch analysis
- Add read replicas for vector store across regions
- Consider ECS/EKS for compute-intensive workloads

### Data Quality

- Integrate premium financial data APIs (Bloomberg, Refinitiv) with SLAs
- Add real-time streaming data via Kinesis for live market updates
- Implement ML-based sentiment analysis instead of rule-based approach
- Add data validation pipelines for incoming documents

### Monitoring and Compliance

- Implement distributed tracing with AWS X-Ray
- Add custom CloudWatch metrics for business KPIs (queries per company, response times)
- Create audit trails for all queries (compliance requirement for financial services)
- Set up alerting via PagerDuty or OpsGenie for production issues

---

## Cost Analysis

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

The serverless architecture ensures costs scale linearly with usage, making it economical for both low and high volume scenarios.

---

## Conclusion

I designed this solution to balance simplicity, cost-effectiveness, and production readiness. The modular architecture allows easy extension of data sources and models. The serverless approach minimizes operational overhead while providing automatic scaling. With the recommended production improvements, this system can scale to enterprise-level deployment while maintaining the sub-5-minute response time requirement.
