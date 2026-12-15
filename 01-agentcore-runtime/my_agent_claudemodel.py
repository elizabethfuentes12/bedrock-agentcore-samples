from bedrock_agentcore import BedrockAgentCoreApp
from bedrock_agentcore.identity.auth import requires_api_key
from strands import Agent
from strands.models.anthropic import AnthropicModel
import os

# Set by the AgentCore CLI for a credential named "anthropic-key" (agentcore add credentials api-key)
PROVIDER_NAME = os.getenv("CREDENTIAL_ANTHROPIC_KEY_NAME", "anthropic-key")


@requires_api_key(provider_name=PROVIDER_NAME)
def _fetch_api_key(api_key: str) -> str:
    """Fetch the Anthropic API key from AgentCore Identity."""
    return api_key


def get_api_key() -> str:
    """Use AgentCore Identity when deployed; agentcore dev (LOCAL_DEV=1) loads the key from agentcore/.env.local."""
    if os.getenv("LOCAL_DEV") == "1":
        return os.environ["AGENTCORE_CREDENTIAL_ANTHROPIC_KEY"]
    return _fetch_api_key()


def create_model():
    """Create the AnthropicModel model with the API key"""
    return  AnthropicModel(
        client_args={
            "api_key": get_api_key()
        },
        # **model_config
        max_tokens=4000,
        model_id="claude-haiku-5-5", #https://docs.claude.com/en/docs/about-claude/models/overview - https://docs.claude.com/en/api/rate-limits
    )

# Create an agent instance
agent = None

def create_agent():
    global agent
    if agent is None:
        agent = Agent(model=create_model()
                        )
    return agent


# Initialize the Bedrock Agent Core application
app = BedrockAgentCoreApp()

# Define the main entry point for the agent
@app.entrypoint
def invoke(payload):

    """Your AI agent function"""
    # Extract the user message from payload, with a default greeting if not provided
    user_message = payload.get("prompt", "Hello! How can I help you today?")


    # Process the user message through the agent
    agent = create_agent()
    result = agent(user_message)

    # Return the agent's response in the expected format
    return {"response": str(result).strip()}

# Execute the application when the script is run directly
if __name__ == "__main__":
    app.run()
