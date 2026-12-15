# Amazon Bedrock AgentCore CDK Sample

Deploy production-ready AI agents using Amazon Bedrock AgentCore Runtime with AWS CDK.

![Architecture Diagram](./agent-mcp-cdk.drawio.svg)

## Overview

This project demonstrates how to deploy a complete AI agent infrastructure using AWS CDK, featuring:

- **AgentCore Runtime**: Strands agent deployed as a code package (CodeZip, no Docker) that keeps the conversation per runtime session
- **AgentCore Gateway**: MCP (Model Context Protocol) gateway for tool orchestration
- **Lambda Tools**: Serverless functions for AWS blog search and web content extraction
- **IAM Security**: Least-privilege roles from the stable AWS CDK L2 constructs (`aws_cdk.aws_bedrockagentcore`)


## Main Stack (`agentcore_cdk_stack.py`)

The core CDK stack deploy all components:

```python
class AgentcoreCdkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create Lambda functions for tools
        self.lambda_functions = Lambdas(self, "L")

        # Create MCP Gateway
        self.agent_core_gateway = AgentCoreGateway(
            self, "ACG", 
            AGENTCORE_GATEWAY_NAME, 
            GATEWAY_DESCRIPTION
        )

        # Register Lambda tools with the gateway
        self.agent_core_gateway.add_lambda_target(
            extract_target.get("name"),
            extract_target.get("description"),
            extract_target.get("input_schema"),
            self.lambda_functions.web_extract_tool,
        )
        self.agent_core_gateway.add_lambda_target(
            aws_blogs_search_target.get("name"),
            aws_blogs_search_target.get("description"),
            aws_blogs_search_target.get("input_schema"),
            self.lambda_functions.aws_blog_search,
        )

        # Create AgentCore Runtime from the CodeZip package
        self.agent_core_runtime = AgentCoreRuntime(self, "AgentCore")
        
        env_vars = dict(
            GATEWAY_URL=self.agent_core_gateway.gateway.gateway_url,
            MODEL_ID=MODEL_ID
        )
        
        self.agent_core_runtime.create_runtime(
            AGENT_RUNTIME_NAME, 
            AGENT_RUNTIME_DESCRIPTION, 
            AGENT_PACKAGE_DIR, 
            env_vars,
            MODEL_ID,
        )

        # The runtime role can call this gateway only
        self.agent_core_gateway.gateway.grant_invoke(self.agent_core_runtime.runtime)
```

**Key Features:**
- Integrates Lambda functions as MCP tools
- Passes gateway URL to runtime via environment variables
- MCP invocation is done using Runtime IAM Role (no need for JWT), signed with SigV4 by [`mcp-proxy-for-aws`](https://github.com/aws/mcp-proxy-for-aws)
- The runtime role can invoke only this gateway and the configured model; the gateway role can invoke only the two Lambda functions
- Outputs agent ARN for invocation

## Deployment Guide

### Prerequisites

- AWS CLI configured with credentials for your account (for example `aws configure sso`)
- Python 3.13+ and a bash shell (on Windows, use WSL)
- [uv](https://docs.astral.sh/uv/) (builds the ARM64 agent package and Lambda layer)
- Node.js 22+ and the AWS CDK CLI: `npm install -g aws-cdk@2.1150.0`
- Amazon Bedrock access to the model in `MODEL_ID`

No Docker is needed: the agent ships as a code package (CodeZip) and the Lambda layer is built from pinned wheels.

### Step 1: Environment Setup

```bash
# Clone the repository
git clone https://github.com/elizabethfuentes12/bedrock-agentcore-samples.git
cd bedrock-agentcore-samples/agentcore-cdk

# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
# .venv\Scripts\activate.bat  # On Windows

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Configure Parameters

Edit `agentcore_cdk_stack.py` to customize:

```python
# Model Configuration
MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"  # Change model here

# Gateway Configuration
AGENTCORE_GATEWAY_NAME = "aws-blogs-mcp"  # Your gateway name
GATEWAY_DESCRIPTION = "AWS Blogs search and page extraction"

# Runtime Configuration
AGENT_RUNTIME_NAME = "AWS_Researcher"  # Your agent name
AGENT_RUNTIME_DESCRIPTION = "Your AWS Researcher using curated Blogs"
AGENT_PACKAGE_DIR = "./build/agent_package"  # Built from agent_container/ by scripts/build_agent_zip.sh
```

### Step 3: Bootstrap CDK (First Time Only)

```bash
cdk bootstrap
```

### Step 4: Deploy

```bash
# Deploy stack
cdk deploy
```

Every `cdk synth` or `cdk deploy` runs `scripts/build_agent_zip.sh` first. It installs `agent_container/requirements.txt` as ARM64 wheels into `build/agent_package/` together with the agent code, and `layers/requirements.txt` into `build/layer/`. CDK zips both folders and uploads them, so a deploy always ships your latest code.

To see AgentCore Observability traces, enable [CloudWatch Transaction Search](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Enable-TransactionSearch.html) once per account. The agent already runs with `opentelemetry-instrument`.

### Step 5: Get Agent ARN

After deployment, note the output:

```
Outputs:
AgentcoreCdkStack.AgentArn = arn:aws:bedrock-agentcore:us-east-1:<account-id>:runtime/AWS_Researcher-xxxxx
```

### Step 6: Test Your Agent

Use the provided Jupyter notebook `test.deployed.agent.ipynb`:

```python
import boto3
import json
from uuid import uuid4

agent_core_client = boto3.client('bedrock-agentcore')
agent_arn = 'YOUR_AGENT_ARN_FROM_OUTPUT'

# Invoke agent
session_id=str(uuid4())
payload = json.dumps({"prompt": "search about deploying gen ai agents to production"}).encode()
invoke_agent_core(agent_arn, payload, session_id)
```

Look at the latest invocation sample at [test.deployed.agent.ipynb](test.deployed.agent.ipynb). Reuse the same `session_id` to continue the conversation.

### How do I run the unit tests?

```bash
pip install -r requirements-dev.txt
python -m pytest tests
```

The tests synthesize the stack without AWS credentials and check that the runtime is a CodeZip artifact and that no IAM statement uses a wildcard action.

### How do I delete everything?

```bash
cdk destroy
```

The Lambda log groups (`/aws/lambda/*`) are kept after `cdk destroy`. Delete them in the CloudWatch console if you don't need them.

## Customization Guide

### Adding New Tools

1. **Create Lambda function** in `lambdas/code/your_tool/`
2. **Add to project_lambdas.py**:
```python
self.your_tool = aws_lambda.Function(
    self, "YourTool",
    code=aws_lambda.Code.from_asset("./lambdas/code/your_tool/"),
    handler="lambda_function.lambda_handler",
    **BASE_LAMBDA_CONFIG,
)
```

3. **Define schema** in `target_definitions.py`:
```python
your_tool_target = dict(
    description="Your tool description",
    input_schema={
        "properties": {"param": {"type": "string"}},
        "required": ["param"],
        "type": "object",
    },
    name="your_tool",
)
```

4. **Register in stack**:
```python
self.agent_core_gateway.add_lambda_target(
    your_tool_target.get("name"),
    your_tool_target.get("description"),
    your_tool_target.get("input_schema"),
    self.lambda_functions.your_tool,
)
```

### Changing the Model

Edit `MODEL_ID` in `agentcore_cdk_stack.py`. Use a `global.` inference profile ID (for example `global.anthropic.claude-haiku-4-5-20251001-v1:0`); the runtime role is granted `bedrock:InvokeModel` on that profile and its foundation model only.


### Modifying Agent Logic

Edit files in `agent_container/`:
- `agent_class.py`: Agent reasoning logic
- `runtime_agent.py`: HTTP server and invocation handling
- `requirements.txt`: Python dependencies (pinned, installed as ARM64 wheels)

Then run `cdk deploy`; the package is rebuilt automatically.


## License

This project is licensed under the MIT-0 License.
