from bedrock_agentcore.runtime import BedrockAgentCoreApp # type: ignore
import logging
import os
from agent_class import AgentService


app = BedrockAgentCoreApp()
app.logger.setLevel(logging.ERROR)

GATEWAY_URL = os.environ.get("GATEWAY_URL")
MODEL_ID = os.environ.get("MODEL_ID", "global.anthropic.claude-haiku-4-5-20251001-v1:0")

# One agent per runtime session keeps the conversation history between invocations.
agents = {}


@app.entrypoint
async def strands_agent_bedrock_streaming(payload, context):
    """
    Invoke the agent with streaming capabilities
    This function demonstrates how to implement streaming responses
    with AgentCore Runtime using async generators
    """
    user_input = payload.get("prompt")

    if context.session_id not in agents:
        agents[context.session_id] = AgentService(gatewayURL=GATEWAY_URL, model_id=MODEL_ID)
    agent = agents[context.session_id]

    try:
        async for chunk in agent.invoke_async([{"text": user_input}]):
            yield chunk

    except Exception as e:
        # Handle errors gracefully in streaming context
        error_response = {"error": str(e), "type": "stream_error"}
        print(f"Streaming error: {error_response}")
        yield error_response

if __name__ == "__main__":
    app.run()
