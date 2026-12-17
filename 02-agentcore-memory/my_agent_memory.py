"""
Production-Ready AI Agent with Memory
Remembers conversations and user preferences across sessions
"""
import os
from functools import lru_cache
from strands import Agent
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager

app = BedrockAgentCoreApp()

# The AgentCore CLI sets MEMORY_<NAME>_ID for a memory added with `agentcore add memory --name LabMemory`
MEMORY_ID = os.getenv("MEMORY_LABMEMORY_ID") or os.getenv("BEDROCK_AGENTCORE_MEMORY_ID")
REGION = os.getenv("AWS_REGION", "us-west-2")
MODEL_ID = os.getenv("MODEL_ID", "global.anthropic.claude-haiku-5-5")


@lru_cache(maxsize=128)
def get_or_create_agent(actor_id: str, session_id: str) -> Agent:
    """
    Get existing agent or create new one with memory configuration, one per (actor, session).
    """
    # Configure memory with retrieval for user facts and preferences
    memory_config = AgentCoreMemoryConfig(
        memory_id=MEMORY_ID,
        session_id=session_id,
        actor_id=actor_id,
        retrieval_config={
            f"/users/{actor_id}/facts": RetrievalConfig(top_k=3, relevance_score=0.5),
            f"/users/{actor_id}/preferences": RetrievalConfig(top_k=3, relevance_score=0.5)
        }
    )

    # Create agent with memory session manager
    return Agent(
        model=MODEL_ID,
        session_manager=AgentCoreMemorySessionManager(memory_config, REGION),
        system_prompt="You are a helpful assistant with memory. Remember user preferences and facts across conversations.",
    )

@app.entrypoint
def invoke(payload, context):
    """AgentCore Runtime entry point with lazy-loaded agent"""
    if not MEMORY_ID:
        return {"error": "Memory not configured. Run `agentcore add memory --name LabMemory` and deploy again."}

    # actorId comes from the caller. Fine for a lab; in production take it from a verified
    # identity (for example the `sub` claim of a CUSTOM_JWT inbound authorizer).
    actor_id = payload.get("actorId") or "user"
    session_id = context.session_id or 'default_session'

    # Get or create agent (lazy loading)
    agent = get_or_create_agent(actor_id, session_id)

    prompt = payload.get("prompt", "Hello!")
    result = agent(prompt)

    return {
        "response": str(result).strip()
    }

if __name__ == "__main__":
    app.run()
