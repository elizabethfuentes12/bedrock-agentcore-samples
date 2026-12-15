# Amazon Bedrock AgentCore Memory Lab

Add intelligent memory capabilities to AI agents with Amazon Bedrock AgentCore Memory.

## What is AgentCore Memory?

Amazon Bedrock AgentCore Memory is a fully managed service that gives your AI agents the ability to remember past interactions, enabling them to provide more intelligent, context-aware, and personalized conversations.

### AgentCore Services

- **AgentCore Runtime** ⭐ - Serverless execution with auto-scaling and session management
- **AgentCore Identity** - Secure credential management for API keys and tokens  
- **AgentCore Memory** ⭐ - State persistence and conversation history
- **AgentCore Code Interpreter** - Secure code execution sandbox
- **AgentCore Browser** - Cloud browser automation
- **AgentCore Gateway** - Connects agent to tools and data
- **AgentCore Observability** - Monitoring, tracing, and debugging

## This Lab: AgentCore Memory

This project demonstrates **AgentCore Memory** with two types of memory:

### Short-term Memory
Captures turn-by-turn interactions within a single session. Agents maintain immediate context without requiring users to repeat information.

### Long-term Memory
Automatically extracts and stores key insights from conversations across multiple sessions, including user preferences, important facts, and session summaries.

## Prerequisites

- [AWS Account](https://aws.amazon.com/account/) with [appropriate permissions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-permissions.html) (the [BedrockAgentCoreFullAccess](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/BedrockAgentCoreFullAccess.html) managed policy, plus permission to deploy CloudFormation stacks with AWS CDK)
- Python 3.12+ installed
- [AWS CLI configured](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html) with temporary credentials (IAM Identity Center: `aws configure sso`)
- Node.js 20.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/) for the [AgentCore CLI](https://github.com/aws/agentcore-cli)
- Access to Anthropic Claude Haiku 5.5 in Amazon Bedrock (the agent uses `global.anthropic.claude-haiku-5-5`)
- Basic understanding of [AI agents](https://aws.amazon.com/what-is/ai-agents/) and [AWS services](https://aws.amazon.com/what-is-aws/)

## Step 1: Navigate to Lab Directory

```bash
cd 02-agentcore-memory
```

## Step 2: Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Install the AgentCore CLI. If you used the older starter toolkit, uninstall it first: both install an `agentcore` command.

```bash
pip uninstall -y bedrock-agentcore-starter-toolkit
npm install -g @aws/agentcore@1.7.0
agentcore --version
```

## Step 3: Configure the Agent

Create an AgentCore project, add a runtime and copy the agent code into it:

```bash
agentcore create --name MemoryLab --skip-git
cd MemoryLab
agentcore add runtime --name MemoryAgent --language python
cp ../my_agent_memory.py ../pyproject.toml app/MemoryAgent/
```

Add the memory with long-term extraction for user facts and preferences:

```bash
agentcore add memory --name LabMemory --strategies '[{"type":"SEMANTIC","name":"facts","namespaceTemplates":["/users/{actorId}/facts"]},{"type":"USER_PREFERENCE","name":"preferences","namespaceTemplates":["/users/{actorId}/preferences"]}]'
```

## Step 4: Deploy to Production

Deploy the memory and the agent:

```bash
agentcore deploy
agentcore status
```

The CLI zips the code with its dependencies (direct code deploy, no Docker), creates the memory, and gives the runtime role access to that memory only.

## Step 5: Test Memory Functionality

Use the `agentcore invoke` CLI command to test memory capabilities. `--session-id` picks the conversation (at least 33 characters), and `actorId` in the payload picks the user whose memory the agent reads and writes.

### Test Short-term Memory (within session)

Store information in a session:

```bash
agentcore invoke --runtime MemoryAgent --session-id session1-alice-memory-test-12345678 --payload '{"prompt": "My name is Alice and I love pizza", "actorId": "alice"}'
```

Recall information in the same session:

```bash
agentcore invoke --runtime MemoryAgent --session-id session1-alice-memory-test-12345678 --payload '{"prompt": "What is my name and what do I love?", "actorId": "alice"}'
```

### Test Long-term Memory (across sessions)

Store preferences in session 1:

```bash
agentcore invoke --runtime MemoryAgent --session-id session1-alice-memory-test-12345678 --payload '{"prompt": "I prefer vegetarian food and work as a teacher", "actorId": "alice"}'
```

Wait about a minute for long-term memory extraction, then test recall in different session:

```bash
agentcore invoke --runtime MemoryAgent --session-id session2-alice-memory-test-87654321 --payload '{"prompt": "What do you know about my food preferences and job?", "actorId": "alice"}'
```

Each command uses different session IDs to simulate different conversations, while the same `actorId` enables cross-session memory.

> **About `actorId`:** the caller chooses it, so anyone who can invoke this runtime can read or write any user's memory. That keeps the lab simple. In production, derive the actor from a verified identity instead, for example the `sub` claim of a [CUSTOM_JWT inbound authorizer](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-oauth.html) (`agentcore add runtime --authorizer-type CUSTOM_JWT`).

>The tests use the AWS SDK to call `bedrock-agentcore:InvokeAgentRuntime`, requiring your agent ARN and appropriate permissions.

## Step 6: Understanding Memory Configuration

The agent uses [AgentCore Memory SDK](https://github.com/aws/bedrock-agentcore-sdk-python/tree/main/src/bedrock_agentcore/memory) for integration with Strands Agents.

### Automatic Memory Setup

When you run `agentcore add memory --name LabMemory` and deploy, the AgentCore CLI creates the memory resource and passes its ID to the runtime in the `MEMORY_LABMEMORY_ID` environment variable (`MEMORY_<NAME>_ID`). Your agent code reads this variable automatically - no manual configuration needed. It also accepts `BEDROCK_AGENTCORE_MEMORY_ID` if you create the memory yourself.

### Basic Memory Setup
```python
from bedrock_agentcore.memory import MemoryClient
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig

# Create memory client
client = MemoryClient(region_name="us-west-2") #your region

# Create memory store
basic_memory = client.create_memory(
    name="BasicTestMemory",
    description="Basic memory for testing short-term functionality"
)

# Configure memory with retrieval settings
memory_config = AgentCoreMemoryConfig(
    memory_id=basic_memory.get('id'),
    session_id=session_id,
    actor_id=actor_id,
    retrieval_config={
        f"/users/{actor_id}/facts": RetrievalConfig(top_k=3, relevance_score=0.5),
        f"/users/{actor_id}/preferences": RetrievalConfig(top_k=3, relevance_score=0.5)
    }
)
```

### Memory Integration with Strands Agents
```python
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager

# Create agent with memory
agent = Agent(
    session_manager=AgentCoreMemorySessionManager(memory_config, REGION),
    system_prompt="You are a helpful assistant with memory. Remember user preferences and facts across conversations."
)
```

## Step 7: Understanding the Agent Code

The `invoke` function is the main entry point for your AgentCore agent. It:

- Receives user prompts and context from AgentCore Runtime
- Extracts session and actor IDs for memory management
- Creates or retrieves the agent instance with memory configuration (one per actor and session)
- Processes the user message and returns the response

```python
@app.entrypoint
def invoke(payload, context):
    """AgentCore Runtime entry point with lazy-loaded agent"""
    # Get session/actor info for memory
    actor_id = payload.get("actorId") or "user"
    session_id = context.session_id

    # Get agent with memory
    agent = get_or_create_agent(actor_id, session_id)

    # Process and return response
    result = agent(payload.get("prompt", "Hello!"))
    return {"response": str(result).strip()}
```

## Step 8: Test Memory with Python Applications (Optional)

For more comprehensive testing, you can use the provided test applications that demonstrate both short-term and long-term memory capabilities. Run them from the `02-agentcore-memory` folder with the virtual environment active.

### Test Short-term Memory

Use the `test_short_memory.py` application to test memory within the same session:

```bash
# Set your agent ARN (get from agentcore status)
export AGENT_ARN="YOUR-ARN"

# Run the short-term memory test
python test_short_memory.py
```

This script will test:
- Information storage within a session
- Memory recall in the same session
- Session-based context retention

### Test Long-term Memory

Use the `test_long_memory.py` application to test memory persistence across different sessions:

```bash
# Set your agent ARN (get from agentcore status)
export AGENT_ARN="YOUR-ARN"

# Run the long-term memory test
python test_long_memory.py
```

This script will test:
- Information storage in one session
- Memory extraction and persistence (it waits 60 seconds between sessions)
- Cross-session memory recall
- User-specific memory isolation

**Key Points for Memory Testing:**
- **Agent ARN**: Get this from `agentcore status` output
- **Session IDs**: Must be 33+ characters for proper session management
- **Actor IDs**: `actorId` in the payload selects whose memory is used (caller-supplied, not isolation; see the note above)
- **Wait Time**: Allow time between sessions for long-term memory extraction

## Step 9: Clean Up

From the `MemoryLab` folder:

```bash
agentcore remove all --yes
agentcore deploy --yes
```

This deletes the runtime, the memory and the IAM role the CLI created.

## Resources

### Documentation
- [What is Amazon Bedrock AgentCore?](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [AgentCore Memory SDK](https://github.com/aws/bedrock-agentcore-sdk-python/tree/main/src/bedrock_agentcore/memory)
- [AgentCore Memory Guide](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html)
- [Get started with the AgentCore CLI](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-get-started-cli.html)

### Code Examples
- [AWS Labs AgentCore Samples](https://github.com/awslabs/amazon-bedrock-agentcore-samples/)