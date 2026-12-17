# Building a Calculator Agent with Amazon Bedrock AgentCore

Deploy production-ready AI agents in minutes with Amazon Bedrock AgentCore Runtime.

## What is AgentCore?

Amazon Bedrock AgentCore is a suite of services that simplifies deploying AI agents to production. Instead of weeks configuring infrastructure, you get production-ready agents with just 2 commands.

### AgentCore Services

- **AgentCore Runtime** ⭐ - Serverless execution with auto-scaling and session management
- **AgentCore Identity** - Secure credential management for API keys and tokens  
- **AgentCore Memory** - State persistence and conversation history
- **AgentCore Code Interpreter** - Secure code execution sandbox
- **AgentCore Browser** - Cloud browser automation
- **AgentCore Gateway** - API management and tool discovery
- **AgentCore Observability** - Monitoring, tracing, and debugging

## Calculator Agent with AgentCore Runtime

This project demonstrates **AgentCore Runtime** by building a calculator agent that handles mathematical computations using the Strands Agents framework with automatic scaling and session isolation.

## Key Benefits

- **10 minutes** from code to production endpoint
- **Serverless** - no infrastructure management
- **Auto-scaling** - handles traffic spikes automatically
- **Session-aware** - maintains conversation context across invocations
- **Built-in security** - AWS security best practices included


## Core Components

1. **Amazon Bedrock AgentCore Runtime**: Provides a secure serverless runtime for deploying and scaling dynamic agents using any framework with any model provider.

2. **Strands Agents**: An agent framework that build production-ready, multi-agent AI systems in a few lines of code. 

3. **AgentCore CLI** (`@aws/agentcore`): Creates, tests, deploys and invokes AgentCore projects from your terminal. It packages your Python code as a zip (direct code deploy), so you don't need Docker, a container registry or a Dockerfile.

## Prerequisites

Before you begin, verify that you have:

- **AWS Account** with appropriate permissions
- **Python 3.12+** environment
- **Node.js 20.12+** (for the AgentCore CLI) and [uv](https://docs.astral.sh/uv/getting-started/installation/) (the CLI uses it to package Python agents)
- **AWS CLI v2** signed in with temporary credentials (see Step 1)
- **AWS Permissions**: Attach the [BedrockAgentCoreFullAccess](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/BedrockAgentCoreFullAccess.html) AWS managed policy. `agentcore deploy` also runs AWS CDK, so your identity needs to deploy CloudFormation stacks and use (or create, once per account and Region) the CDK bootstrap stack
- **Model Access**: Anthropic Claude Haiku 5.5 (or the model of your preference) [available in Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html). The agent uses the global inference profile `global.anthropic.claude-haiku-5-5`

> **New AWS customers receive up to $200 in credits**  
> Get started at no cost with the [AWS Free Tier](https://aws.amazon.com/free/).

## Step 1: AWS Account Setup

### Sign in with temporary credentials

Use [IAM Identity Center](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html) instead of an IAM user with long-term access keys. Ask your administrator for a permission set with the [BedrockAgentCoreFullAccess](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/BedrockAgentCoreFullAccess.html) policy (if you're using admin access, you can skip this), then run:

```bash
aws configure sso
```

Follow the prompts (SSO start URL, SSO Region, account, role, default Region and a profile name), then use that profile in this terminal:

```bash
export AWS_PROFILE=<your-profile>
export AWS_REGION=us-west-2   # or another Region where AgentCore Runtime is available
aws sts get-caller-identity
```

## Step 2: Set Up Project and Install Dependencies

Set up your Python environment and install the required packages:

```bash
cd 01-agentcore-runtime
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

Install the necessary dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Required packages** (pinned in [requirements.txt](requirements.txt)):
- `bedrock-agentcore` - Amazon Bedrock AgentCore SDK
- `strands-agents` - Strands Agents SDK (the `anthropic` extra is for the optional Step 10)
- `boto3` - AWS SDK for Python, used by [invoke_agent.py](invoke_agent.py)

Install the AgentCore CLI. If you used the older starter toolkit, uninstall it first: both install an `agentcore` command.

```bash
pip uninstall -y bedrock-agentcore-starter-toolkit
npm install -g @aws/agentcore@1.7.0
```

Verify installation:
```bash
agentcore --version
agentcore --help
```

## Step 3: Create Your Agent

The agent is in [my_agent.py](my_agent.py). The calculator is a plain Strands `@tool` that evaluates the math expression safely (no `eval`). This is an excerpt; see the file for the imports, `_evaluate` and `create_agent`:

```python
from bedrock_agentcore import BedrockAgentCoreApp
from strands import Agent, tool

MODEL_ID = os.getenv("MODEL_ID", "global.anthropic.claude-haiku-5-5")

@tool
def calculator(expression: str) -> str:
    """Evaluate a math expression such as "25 * 4", "sqrt(144)" or "(15 * 8 + 7) / 3"."""
    return str(_evaluate(ast.parse(expression, mode="eval").body))

app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload):
    """AgentCore Runtime entry point"""
    agent = create_agent(calculator)
    result = agent(payload.get("prompt", "Hello!"))
    return {"response": str(result).strip()}

if __name__ == "__main__":
    app.run()
```

Dependencies for the deployed agent are in [pyproject.toml](pyproject.toml). The AgentCore CLI reads dependencies only from `pyproject.toml` (not `requirements.txt`), and `[tool.agentcore] entrypoint = "my_agent.py"` tells it which file to run. `requires-python = ">=3.12,<3.14"` makes the CLI deploy on Python 3.13.

## Step 4: Understanding the Calculator Agent Code

The agent implements several key components:

### AgentCore Runtime Entry Point

The `@app.entrypoint` decorator makes your agent deployable to AgentCore Runtime. This is the only difference between a local script and a cloud-deployed agent.

### Agent Initialization with Lazy Loading

The agent is initialized once per session to preserve state and avoid performance costs. Amazon Bedrock AgentCore Runtime runs each session in a dedicated microVM with up to 8 hours lifetime or 15 minutes of inactivity timeout.

### Calculator Tool

The `calculator` tool is defined in the same file with the Strands `@tool` decorator. It parses the expression with Python's `ast` module and only allows numbers, arithmetic operators and a few `math` functions. The `strands-agents-tools` package used in earlier versions of this lab is deprecated and its tools no longer import.

## Step 5: Test Locally 

Start the local development server:

```bash
python my_agent.py
```

The server will start on `http://localhost:8080` and display startup logs. Keep this terminal open - the server needs to stay running for testing.

**Test the calculator agent** (open a new terminal):

```bash
# In another terminal, test with curl
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "What is 25 * 4?"
  }'
```

**Test with another calculation:**
```bash
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Calculate 15 + 27"
  }'
```

**To stop the server:** Press `Ctrl+C` in the terminal running the agent. Stop it before Step 6: `agentcore dev` uses the same port.

## Step 6: Configure and Deploy to AgentCore Runtime

The AgentCore CLI keeps your agent in a small project: `agentcore/agentcore.json` describes the resources and `app/<RuntimeName>/` holds the code. On deploy it generates an AWS CDK app, creates an IAM execution role scoped to what the runtime needs (Bedrock model invocation, its CloudWatch log group, X-Ray and metrics), zips your code with its dependencies and deploys it. No Docker, no Amazon ECR.

### Create the AgentCore project

From the `01-agentcore-runtime` folder:

```bash
agentcore create --name CalculatorLab --skip-git
cd CalculatorLab
agentcore add runtime --name CalculatorAgent --language python
cp ../my_agent.py ../pyproject.toml app/CalculatorAgent/
```

`agentcore add runtime` registers a direct code (CodeZip) runtime and creates `app/CalculatorAgent/` with a README about what the folder needs. The `cp` adds your agent and its dependencies.

### Test with the CLI dev server (optional)

```bash
agentcore dev
```

In another terminal (inside `CalculatorLab`):

```bash
agentcore invoke --runtime CalculatorAgent --local --payload '{"prompt": "What is 25 * 4?"}'
```

### Deploy the Agent

```bash
agentcore deploy
```

This command:
- Bootstraps AWS CDK in your account and Region the first time
- Installs your dependencies for ARM64 Linux with uv and zips them with your code (the zip must stay under 250 MB)
- Creates an IAM execution role with least-privilege permissions
- Deploys your agent to Amazon Bedrock AgentCore Runtime in a CloudFormation stack named `AgentCore-CalculatorLab`
- Configures CloudWatch logging

### Check Deployment Status

```bash
agentcore status
```

Note the runtime ARN - you'll need it for programmatic invocation. The CLI also records it as `runtimeArn` in `agentcore/.cli/deployed-state.json`.

### Find Your Resources

After deployment, view your resources in the AWS Console:

| Resource | Location |
|----------|----------|
| Agent Logs | CloudWatch → Log groups → `/aws/bedrock-agentcore/runtimes/{agent-id}-DEFAULT` (or run `agentcore logs runtime`) |
| Stack | CloudFormation → Stacks → `AgentCore-CalculatorLab` |
| Code package | S3 → the CDK assets bucket (`cdk-*-assets-*`) |
| IAM Role | IAM → Roles → search for "CalculatorLab" |

## Step 7: Test Your Deployed Agent

### Simple Invocation

Test your deployed agent with the simplest possible command:

```bash
agentcore invoke --runtime CalculatorAgent --payload '{"prompt": "What is 50 plus 30?"}'
```

### Test Conversation Memory

Requests with the same session ID go to the same session. Session IDs must be at least 33 characters:

```bash
agentcore invoke --runtime CalculatorAgent --session-id calculator-session-0001-abcdefghijklmnop --payload '{"prompt": "What is 50 plus 30?"}'
agentcore invoke --runtime CalculatorAgent --session-id calculator-session-0001-abcdefghijklmnop --payload '{"prompt": "Now multiply that result by 2"}'
```

> AgentCore Runtime automatically provides session isolation: each session runs in its own microVM.

## Step 8: Invoke from Production Applications

For production applications, use the [InvokeAgentRuntime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-invoke-agent.html) operation from [AWS SDK](https://aws.amazon.com/what-is/sdk/). 

```python
    # Invoke the agent
    response = client.invoke_agent_runtime(
        agentRuntimeArn=agent_arn,
        runtimeSessionId=session_id, #Must be 33+ characters
        payload=payload,
        qualifier="DEFAULT"
    )
```

Use [invoke_agent.py](invoke_agent.py) application to test the agent, or the [test_agentcore.ipynb](test_agentcore.ipynb) notebook.

Run the script to test both calculation capabilities and memory (from the `01-agentcore-runtime` folder, with the virtual environment active):

```bash
# Set your agent ARN (get from agentcore status)
export AGENT_ARN="YOUR-ARN"

# Run the test script
python invoke_agent.py
```

The script will test:
- Basic calculations
- Memory persistence within a session
- Mathematical operations
- Conversation context retention

**Key Points for Production Use:**
- **Agent ARN**: Get this from `agentcore status` output
- **Session IDs**: Must be 33+ characters for session persistence
- **Authentication**: Uses your AWS credentials (IAM Identity Center, IAM roles)


For more troubleshooting information, see [Troubleshoot Amazon Bedrock AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/troubleshoot-runtime.html).

## Step 9: Programmatic Deployment (Optional)

For automation scenarios like CI/CD pipelines, run the same CLI commands non-interactively. Every command accepts `--json` for machine-readable output, and `agentcore deploy --target <name>` deploys to an entry of `agentcore/aws-targets.json` (a named account and Region):

```bash
cd CalculatorLab
agentcore deploy --json
```

The CLI generates a regular AWS CDK app in `agentcore/cdk/`. If you need to customize the infrastructure, you can work on that app directly.

## Step 10: Using Claude Anthropic Model (optional)

[my_agent_claudemodel.py](my_agent_claudemodel.py) calls Claude through the Anthropic API with the [Strands Anthropic provider](https://strandsagents.com/docs/user-guide/sdk/model-providers/anthropic/). The API key is never stored in an environment variable or in your code: AgentCore Identity keeps it, and the agent fetches it at runtime with the `@requires_api_key` decorator.

From the `CalculatorLab` folder, store the key in AgentCore Identity (`-` reads it from standard input so it doesn't end up in your shell history):

```bash
agentcore add credentials api-key --name anthropic-key --api-key -
```

Paste your key and press `Ctrl+D`. The CLI keeps it encrypted in `agentcore/.env.local` (gitignored) for `agentcore dev`, creates the credential provider on deploy, and passes its name to the runtime as `CREDENTIAL_ANTHROPIC_KEY_NAME`.

Switch the runtime to the Claude agent and deploy:

```bash
cp ../my_agent_claudemodel.py app/CalculatorAgent/
sed -i.bak 's/entrypoint = "my_agent.py"/entrypoint = "my_agent_claudemodel.py"/' app/CalculatorAgent/pyproject.toml && rm app/CalculatorAgent/pyproject.toml.bak
agentcore deploy
agentcore invoke --runtime CalculatorAgent --payload '{"prompt": "Hello, what can you do?"}'
```

Learn more about API key credential providers in the [AgentCore Identity documentation](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity-outbound-credential-provider.html).

To learn how to deploy with other model providers using Strands Agents, check out the [Strands Agents documentation](https://strandsagents.com/docs/user-guide/sdk/deploy/deploy_to_bedrock_agentcore/python/).

## Step 11: Clean Up

When you're done experimenting, clean up all resources. From the `CalculatorLab` folder:

```bash
agentcore remove all --yes
agentcore deploy --yes
```

`remove all` empties the project, and `deploy --yes` then removes the deployed `AgentCore-CalculatorLab` stack. This removes:
- AgentCore Runtime deployment
- Auto-created IAM roles

If you did Step 10, check in the AgentCore Identity console that the `anthropic-key` provider is gone. CloudWatch log groups can stay after the stack is deleted; remove them in the CloudWatch console. The CDK bootstrap stack (`CDKToolkit`) is shared by every CDK app in the account and Region, so it isn't removed.
