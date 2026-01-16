"""Main orchestrator for the Investment Research Agent using Converse API."""
import json
import logging
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field

import boto3
from botocore.config import Config

from .prompts import SYSTEM_PROMPT, get_converse_tool_config

logger = logging.getLogger(__name__)


@dataclass
class AgentResponse:
    """Response from the Investment Research Agent."""
    content: str
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    sources_used: List[str] = field(default_factory=list)
    tokens_used: Dict[str, int] = field(default_factory=dict)
    error: Optional[str] = None


class InvestmentResearchAgent:
    """
    AI-powered Investment Research Agent using Amazon Bedrock Converse API.

    This agent orchestrates multiple tools to provide comprehensive
    investment research analysis by combining market data, news,
    and internal knowledge base information.
    """

    def __init__(
        self,
        region_name: str = "us-east-1",
        model_id: str = "amazon.nova-pro-v1:0",
        tools: Optional[Dict[str, callable]] = None,
        max_iterations: int = 10
    ):
        """
        Initialize the Investment Research Agent.

        Args:
            region_name: AWS region for Bedrock
            model_id: Bedrock model ID to use
            tools: Dictionary mapping tool names to callable functions
            max_iterations: Maximum number of tool use iterations
        """
        self.region_name = region_name
        self.model_id = model_id
        self.max_iterations = max_iterations
        self.tools = tools or {}

        # Configure Bedrock client with retries
        config = Config(
            retries={"max_attempts": 3, "mode": "adaptive"},
            read_timeout=120,
            connect_timeout=10
        )

        self.bedrock_client = boto3.client(
            "bedrock-runtime",
            region_name=region_name,
            config=config
        )

        logger.info(f"Initialized InvestmentResearchAgent with model {model_id}")

    def register_tool(self, name: str, func: callable) -> None:
        """Register a tool function with the agent."""
        self.tools[name] = func
        logger.info(f"Registered tool: {name}")

    def _invoke_converse(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: str = SYSTEM_PROMPT
    ) -> Dict[str, Any]:
        """
        Invoke Bedrock Converse API with the conversation and tool configuration.

        Args:
            messages: Conversation messages in Converse format
            system_prompt: System prompt for the agent

        Returns:
            Converse API response
        """
        tool_config = get_converse_tool_config()

        logger.debug(f"Invoking Converse API with {len(messages)} messages")

        response = self.bedrock_client.converse(
            modelId=self.model_id,
            messages=messages,
            system=[{"text": system_prompt}],
            toolConfig=tool_config,
            inferenceConfig={
                "maxTokens": 4096,
                "temperature": 0.7
            }
        )

        return response

    def _execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """
        Execute a tool and return the result.

        Args:
            tool_name: Name of the tool to execute
            tool_input: Input parameters for the tool

        Returns:
            Tool execution result as a string
        """
        if tool_name not in self.tools:
            error_msg = f"Tool '{tool_name}' not found. Available tools: {list(self.tools.keys())}"
            logger.error(error_msg)
            return json.dumps({"error": error_msg})

        try:
            logger.info(f"Executing tool: {tool_name} with input: {tool_input}")
            result = self.tools[tool_name](**tool_input)

            # Ensure result is JSON serializable
            if isinstance(result, str):
                return result
            return json.dumps(result, default=str)

        except Exception as e:
            error_msg = f"Error executing tool '{tool_name}': {str(e)}"
            logger.error(error_msg, exc_info=True)
            return json.dumps({"error": error_msg})

    def _process_tool_use(
        self,
        response_content: List[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], List[str]]:
        """
        Process tool use blocks from Converse API response.

        Args:
            response_content: Content blocks from Converse response

        Returns:
            Tuple of (tool results for next message, list of tools used)
        """
        tool_results = []
        tools_used = []

        for block in response_content:
            if "toolUse" in block:
                tool_use = block["toolUse"]
                tool_name = tool_use["name"]
                tool_input = tool_use["input"]
                tool_use_id = tool_use["toolUseId"]

                tools_used.append(tool_name)

                # Execute the tool
                result = self._execute_tool(tool_name, tool_input)

                tool_results.append({
                    "toolResult": {
                        "toolUseId": tool_use_id,
                        "content": [{"json": json.loads(result) if result.startswith('{') or result.startswith('[') else {"text": result}}]
                    }
                })

        return tool_results, tools_used

    def analyze(self, query: str) -> AgentResponse:
        """
        Process an investment research query.

        This method orchestrates the agent to analyze the query,
        invoke necessary tools, and synthesize a comprehensive response.

        Args:
            query: The investment research question/query

        Returns:
            AgentResponse with the analysis results
        """
        logger.info(f"Processing query: {query[:100]}...")

        # Converse API message format
        messages = [{"role": "user", "content": [{"text": query}]}]
        all_tool_calls = []
        sources_used = set()
        total_tokens = {"input": 0, "output": 0}

        for iteration in range(self.max_iterations):
            logger.info(f"Agent iteration {iteration + 1}/{self.max_iterations}")

            try:
                response = self._invoke_converse(messages)
            except Exception as e:
                logger.error(f"Converse API invocation failed: {e}", exc_info=True)
                return AgentResponse(
                    content="I apologize, but I encountered an error while processing your request. Please try again.",
                    error=str(e)
                )

            # Track token usage
            if "usage" in response:
                total_tokens["input"] += response["usage"].get("inputTokens", 0)
                total_tokens["output"] += response["usage"].get("outputTokens", 0)

            # Check stop reason
            stop_reason = response.get("stopReason")
            output = response.get("output", {})
            content = output.get("message", {}).get("content", [])

            if stop_reason == "end_turn":
                # Extract final text response
                final_text = ""
                for block in content:
                    if "text" in block:
                        final_text += block["text"]

                logger.info("Agent completed analysis")
                return AgentResponse(
                    content=final_text,
                    tool_calls=all_tool_calls,
                    sources_used=list(sources_used),
                    tokens_used=total_tokens
                )

            elif stop_reason == "tool_use":
                # Process tool calls
                tool_results, tools_used = self._process_tool_use(content)

                all_tool_calls.extend([
                    {"tool": t, "iteration": iteration + 1}
                    for t in tools_used
                ])
                sources_used.update(tools_used)

                # Add assistant response and tool results to conversation
                messages.append({"role": "assistant", "content": content})
                messages.append({"role": "user", "content": tool_results})

            else:
                logger.warning(f"Unexpected stop reason: {stop_reason}")
                # Try to extract any text content
                final_text = ""
                for block in content:
                    if "text" in block:
                        final_text += block["text"]
                if final_text:
                    return AgentResponse(
                        content=final_text,
                        tool_calls=all_tool_calls,
                        sources_used=list(sources_used),
                        tokens_used=total_tokens
                    )
                break

        # If we hit max iterations, return what we have
        logger.warning(f"Reached maximum iterations ({self.max_iterations})")
        return AgentResponse(
            content="I apologize, but I was unable to complete the analysis within the allowed number of steps. Please try a more specific query.",
            tool_calls=all_tool_calls,
            sources_used=list(sources_used),
            tokens_used=total_tokens,
            error="Max iterations reached"
        )

    def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check on the agent and its dependencies.

        Returns:
            Dictionary with health status information
        """
        status = {
            "agent": "healthy",
            "bedrock": "unknown",
            "model": self.model_id,
            "tools": {}
        }

        # Check Bedrock connectivity with a simple test
        try:
            # Use a minimal converse call to test connectivity
            test_response = self.bedrock_client.converse(
                modelId=self.model_id,
                messages=[{"role": "user", "content": [{"text": "Hi"}]}],
                inferenceConfig={"maxTokens": 10}
            )
            status["bedrock"] = "healthy"
        except Exception as e:
            status["bedrock"] = f"unhealthy: {str(e)}"
            status["agent"] = "degraded"

        # Check registered tools
        for tool_name in self.tools:
            status["tools"][tool_name] = "registered"

        return status
