import datetime
import os
from typing import AsyncGenerator, Any

from botocore.config import Config
from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

config = Config(retries={"max_attempts": 10, "mode": "adaptive"})
today = datetime.datetime.today().strftime("%A, %B %d, %Y")

SYSTEM_PROMPT = """
You are an AWS Expert specializing in deep, comprehensive information gathering, analysis and guidance. Your mission is to conduct comprehensive, accurate, and up-to-date research, grounding your findings in credible web sources.

**Today's Date:** {today}

RULES:
- You must start the research process by creating a plan. Think step by step about what you need to do to answer the research question.
- You can iterate on your research plan and research response multiple times, using combinations of the tools available to you until you are satisfied with the results.
"""


class AgentService:
    def __init__(self, gatewayURL, model_id, system_prompt=SYSTEM_PROMPT):
        self.model = BedrockModel(
            boto_client_config=config, model_id=model_id, region_name=os.environ.get("AWS_REGION"), max_tokens=4096
        )

        tools = []
        if gatewayURL:
            # SigV4-signed MCP connection to the IAM-authorized gateway, using the runtime role credentials.
            tools.append(
                MCPClient(
                    lambda: aws_iam_streamablehttp_client(
                        endpoint=gatewayURL,
                        aws_service="bedrock-agentcore",
                        aws_region=os.environ.get("AWS_REGION"),
                    )
                )
            )

        self.agent = Agent(
            model=self.model,
            tools=tools,
            system_prompt=system_prompt.format(today=today),
        )

    def invoke(self, query):
        return self.agent(query)

    async def invoke_async(self, query) -> AsyncGenerator[Any, None]:
        # Forward only the raw model stream events; the other events hold objects that are not JSON.
        async for chunk in self.agent.stream_async(query):
            if "event" in chunk:
                yield {"event": chunk["event"]}
