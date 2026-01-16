#!/usr/bin/env python3
"""
Automated Test Suite for Investment Research Agent

This script automatically:
1. Loads environment variables
2. Initializes the knowledge base (if needed)
3. Starts the FastAPI server
4. Runs comprehensive tests on all endpoints
5. Generates a test report
6. Cleans up resources
"""

import os
import sys
import json
import time
import signal
import subprocess
from pathlib import Path
from datetime import datetime

import requests
from dotenv import load_dotenv

# Configuration
BASE_URL = "http://localhost:8000"
SERVER_STARTUP_TIMEOUT = 30  # seconds
REQUEST_TIMEOUT = 120  # seconds for API calls

# Test results storage
test_results = []
server_process = None


def log(message: str, level: str = "INFO"):
    """Print a formatted log message."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    colors = {
        "INFO": "\033[94m",
        "SUCCESS": "\033[92m",
        "WARNING": "\033[93m",
        "ERROR": "\033[91m",
        "RESET": "\033[0m"
    }
    color = colors.get(level, colors["INFO"])
    reset = colors["RESET"]
    print(f"{color}[{timestamp}] [{level}]{reset} {message}")


def record_result(test_name: str, passed: bool, details: dict = None):
    """Record a test result."""
    result = {
        "test": test_name,
        "passed": passed,
        "timestamp": datetime.now().isoformat(),
        "details": details or {}
    }
    test_results.append(result)
    status = "PASS" if passed else "FAIL"
    level = "SUCCESS" if passed else "ERROR"
    log(f"{test_name}: {status}", level)
    return passed


def setup_environment():
    """Load environment variables from .env file."""
    log("Loading environment variables...")
    env_path = Path(__file__).parent / ".env"

    if not env_path.exists():
        log(".env file not found! Please create one from .env.example", "ERROR")
        return False

    load_dotenv(env_path)

    # Verify required variables
    required_vars = ["AWS_REGION", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "BEDROCK_MODEL_ID"]
    missing = [var for var in required_vars if not os.environ.get(var)]

    if missing:
        log(f"Missing required environment variables: {missing}", "ERROR")
        return False

    log(f"Environment loaded. Model: {os.environ.get('BEDROCK_MODEL_ID')}", "SUCCESS")
    return True


def initialize_knowledge_base():
    """Initialize the knowledge base if not already done."""
    log("Checking knowledge base...")

    vector_store_path = Path(__file__).parent / "data" / "vector_store" / "documents.json"

    if vector_store_path.exists():
        log("Knowledge base already initialized", "SUCCESS")
        return True

    log("Initializing knowledge base...")
    try:
        # Create data directory
        (Path(__file__).parent / "data" / "vector_store").mkdir(parents=True, exist_ok=True)

        # Run the setup script
        result = subprocess.run(
            [sys.executable, "scripts/setup_knowledge_base.py"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode == 0:
            log("Knowledge base initialized successfully", "SUCCESS")
            return True
        else:
            log(f"Knowledge base initialization failed: {result.stderr}", "ERROR")
            return False

    except Exception as e:
        log(f"Error initializing knowledge base: {e}", "ERROR")
        return False


def start_server():
    """Start the FastAPI server as a subprocess."""
    global server_process

    log("Starting server...")

    try:
        # Start the server
        server_process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "src.lambda_handler:app",
             "--host", "0.0.0.0", "--port", "8000"],
            cwd=Path(__file__).parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env={**os.environ}
        )

        # Wait for server to be ready
        start_time = time.time()
        while time.time() - start_time < SERVER_STARTUP_TIMEOUT:
            try:
                response = requests.get(f"{BASE_URL}/health", timeout=2)
                if response.status_code == 200:
                    log(f"Server started successfully (PID: {server_process.pid})", "SUCCESS")
                    return True
            except requests.exceptions.ConnectionError:
                pass
            time.sleep(1)

        log("Server failed to start within timeout", "ERROR")
        return False

    except Exception as e:
        log(f"Error starting server: {e}", "ERROR")
        return False


def stop_server():
    """Stop the FastAPI server."""
    global server_process

    if server_process:
        log("Stopping server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_process.kill()
        log("Server stopped", "SUCCESS")


def test_health_endpoint():
    """Test the health check endpoint."""
    log("Testing health endpoint...")

    try:
        response = requests.get(f"{BASE_URL}/health", timeout=REQUEST_TIMEOUT)
        data = response.json()

        passed = (
            response.status_code == 200 and
            data.get("status") in ["healthy", "degraded"] and
            "components" in data
        )

        return record_result("Health Endpoint", passed, {
            "status_code": response.status_code,
            "response": data
        })

    except Exception as e:
        return record_result("Health Endpoint", False, {"error": str(e)})


def test_market_data_endpoint():
    """Test the market data tool endpoint."""
    log("Testing market data endpoint...")

    try:
        payload = {
            "ticker": "NVDA",
            "include_history": True,
            "include_financials": True
        }

        response = requests.post(
            f"{BASE_URL}/tools/market-data",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )
        data = response.json()

        passed = (
            response.status_code == 200 and
            data.get("status") == "success" and
            "quote" in data and
            data["quote"].get("current_price") is not None
        )

        details = {
            "status_code": response.status_code,
            "ticker": data.get("ticker"),
            "price": data.get("quote", {}).get("current_price"),
            "market_cap": data.get("quote", {}).get("market_cap")
        }

        return record_result("Market Data Endpoint", passed, details)

    except Exception as e:
        return record_result("Market Data Endpoint", False, {"error": str(e)})


def test_news_search_endpoint():
    """Test the news search tool endpoint."""
    log("Testing news search endpoint...")

    try:
        payload = {
            "query": "NVIDIA AI",
            "days_back": 7,
            "max_results": 5
        }

        response = requests.post(
            f"{BASE_URL}/tools/news-search",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )
        data = response.json()

        passed = (
            response.status_code == 200 and
            data.get("status") == "success" and
            "articles" in data
        )

        details = {
            "status_code": response.status_code,
            "total_results": data.get("total_results", 0),
            "sentiment": data.get("sentiment_summary", {}).get("overall_sentiment")
        }

        return record_result("News Search Endpoint", passed, details)

    except Exception as e:
        return record_result("News Search Endpoint", False, {"error": str(e)})


def test_document_search_endpoint():
    """Test the document search (knowledge base) endpoint."""
    log("Testing document search endpoint...")

    try:
        payload = {
            "query": "NVIDIA revenue growth data center",
            "company_filter": "NVDA",
            "top_k": 3
        }

        response = requests.post(
            f"{BASE_URL}/tools/document-search",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )
        data = response.json()

        passed = (
            response.status_code == 200 and
            data.get("status") == "success" and
            "results" in data and
            len(data["results"]) > 0
        )

        details = {
            "status_code": response.status_code,
            "total_results": data.get("total_results", 0),
            "top_result_source": data.get("results", [{}])[0].get("source") if data.get("results") else None
        }

        return record_result("Document Search Endpoint", passed, details)

    except Exception as e:
        return record_result("Document Search Endpoint", False, {"error": str(e)})


def test_analyze_endpoint_simple():
    """Test the analyze endpoint with a simple query."""
    log("Testing analyze endpoint (simple query)...")

    try:
        payload = {
            "query": "What is NVIDIA's current stock price?",
            "include_market_data": True,
            "include_news": False,
            "include_documents": False
        }

        response = requests.post(
            f"{BASE_URL}/analyze",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )
        data = response.json()

        passed = (
            response.status_code == 200 and
            len(data.get("analysis", "")) > 50 and
            len(data.get("sources_used", [])) > 0
        )

        details = {
            "status_code": response.status_code,
            "analysis_length": len(data.get("analysis", "")),
            "sources_used": data.get("sources_used", []),
            "tool_calls": len(data.get("tool_calls", [])),
            "tokens_used": data.get("tokens_used", {}),
            "processing_time": data.get("processing_time_seconds")
        }

        return record_result("Analyze Endpoint (Simple)", passed, details)

    except Exception as e:
        return record_result("Analyze Endpoint (Simple)", False, {"error": str(e)})


def test_analyze_endpoint_comprehensive():
    """Test the analyze endpoint with a comprehensive multi-tool query."""
    log("Testing analyze endpoint (comprehensive query - this may take a moment)...")

    try:
        payload = {
            "query": "Analyze NVIDIA's Q3 2024 performance. Include current stock price, recent news sentiment, and key financial metrics from their SEC filings.",
            "include_market_data": True,
            "include_news": True,
            "include_documents": True
        }

        response = requests.post(
            f"{BASE_URL}/analyze",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )
        data = response.json()

        # Check that multiple tools were used
        tools_used = set(data.get("sources_used", []))
        expected_tools = {"get_market_data", "search_news", "query_knowledge_base"}

        passed = (
            response.status_code == 200 and
            len(data.get("analysis", "")) > 200 and
            len(tools_used) >= 2  # At least 2 tools should be used
        )

        details = {
            "status_code": response.status_code,
            "analysis_length": len(data.get("analysis", "")),
            "sources_used": list(tools_used),
            "tool_calls": len(data.get("tool_calls", [])),
            "tokens_used": data.get("tokens_used", {}),
            "processing_time": data.get("processing_time_seconds")
        }

        return record_result("Analyze Endpoint (Comprehensive)", passed, details)

    except Exception as e:
        return record_result("Analyze Endpoint (Comprehensive)", False, {"error": str(e)})


def test_multiple_tickers():
    """Test market data for multiple tickers."""
    log("Testing multiple tickers...")

    tickers = ["NVDA", "AMD", "INTC"]
    results = {}
    all_passed = True

    for ticker in tickers:
        try:
            response = requests.post(
                f"{BASE_URL}/tools/market-data",
                json={"ticker": ticker, "include_history": False, "include_financials": False},
                timeout=REQUEST_TIMEOUT
            )
            data = response.json()

            if response.status_code == 200 and data.get("status") == "success":
                results[ticker] = {
                    "price": data.get("quote", {}).get("current_price"),
                    "change_pct": data.get("quote", {}).get("price_change_percent")
                }
            else:
                results[ticker] = {"error": "Failed to fetch"}
                all_passed = False

        except Exception as e:
            results[ticker] = {"error": str(e)}
            all_passed = False

    return record_result("Multiple Tickers Test", all_passed, results)


def generate_report():
    """Generate a test report."""
    log("\n" + "="*60)
    log("TEST REPORT")
    log("="*60)

    passed = sum(1 for r in test_results if r["passed"])
    failed = len(test_results) - passed

    print(f"\nTotal Tests: {len(test_results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {(passed/len(test_results)*100):.1f}%\n")

    print("-"*60)
    print("DETAILED RESULTS:")
    print("-"*60)

    for result in test_results:
        status = "\033[92mPASS\033[0m" if result["passed"] else "\033[91mFAIL\033[0m"
        print(f"\n{result['test']}: {status}")

        if result["details"]:
            for key, value in result["details"].items():
                if key != "response":  # Skip full response objects
                    print(f"  - {key}: {value}")

    # Save report to file
    report_path = Path(__file__).parent / "test_report.json"
    with open(report_path, "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total": len(test_results),
                "passed": passed,
                "failed": failed,
                "success_rate": passed/len(test_results)*100
            },
            "results": test_results
        }, f, indent=2)

    print(f"\n\nReport saved to: {report_path}")

    return failed == 0


def main():
    """Main test runner."""
    print("\n" + "="*60)
    print("INVESTMENT RESEARCH AGENT - AUTOMATED TEST SUITE")
    print("="*60 + "\n")

    success = True

    try:
        # Setup
        if not setup_environment():
            log("Environment setup failed!", "ERROR")
            return 1

        if not initialize_knowledge_base():
            log("Knowledge base initialization failed!", "ERROR")
            return 1

        if not start_server():
            log("Server startup failed!", "ERROR")
            return 1

        # Give server a moment to fully initialize
        time.sleep(2)

        # Run tests
        log("\n" + "-"*40)
        log("RUNNING TESTS")
        log("-"*40 + "\n")

        # Basic endpoint tests
        test_health_endpoint()
        test_market_data_endpoint()
        test_news_search_endpoint()
        test_document_search_endpoint()

        # Multiple tickers test
        test_multiple_tickers()

        # AI-powered analysis tests (these cost money, so run last)
        test_analyze_endpoint_simple()
        test_analyze_endpoint_comprehensive()

        # Generate report
        success = generate_report()

    except KeyboardInterrupt:
        log("\nTests interrupted by user", "WARNING")
        success = False

    finally:
        stop_server()

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
