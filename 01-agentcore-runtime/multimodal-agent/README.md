# Multimodal Agent for AgentCore Runtime

Multimodal agent that can process images, documents, and videos using Strands Agents, based on the [multi-understanding.ipynb](https://github.com/strands-agents/strands-agent-samples/blob/main/notebook/multi-understanding.ipynb) example.

## Features

- **Image Processing**: PNG, JPEG, GIF, WebP
- **Document Processing**: PDF, CSV, DOCX, XLS, XLSX  
- **Video Processing**: MP4, MOV, MKV, WebM (native video understanding with Amazon Nova 2 Lite)
- **Session Management**: Maintains conversation context
- **Streaming**: Real-time responses

## Files

- `multimodal_agent.py` - Main agent with AgentCore integration
- `video_reader.py` - Video analysis tool (Amazon Nova 2 Lite through the Converse API)
- `pyproject.toml` - Dependencies and entrypoint for the AgentCore CLI
- `data-sample/` - Sample image, PDFs and video the agent can read
- `test_multimodal_agent.py` - Complete test suite
- `README.md` - This documentation

## Local Usage

1. **Install dependencies** (Python 3.12+):
```bash
cd 01-agentcore-runtime/multimodal-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. **Test locally**:
```bash
python multimodal_agent.py
```

3. **In another terminal, test with curl**:
```bash
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Describe the image diagram.jpg"}'
```

The agent can only open files in its `data-sample` folder: a hook cancels any `read` or `video_reader` call for a path outside it, so a prompt can't make it read other files on the runtime. Put your own files in `data-sample/` before you deploy.

## AgentCore Deployment

Install the [AgentCore CLI](https://github.com/aws/agentcore-cli) (`npm install -g @aws/agentcore@1.7.0`, needs Node.js 20.12+ and [uv](https://docs.astral.sh/uv/)), as in [Step 2 of the Runtime lab](../README.md#step-2-set-up-project-and-install-dependencies). No Docker needed: the CLI zips the code, the sample files and the dependencies (direct code deploy).

1. **Create the project and copy the agent** (from the `multimodal-agent` folder):
```bash
agentcore create --name MultimodalLab --skip-git
cd MultimodalLab
agentcore add runtime --name MultimodalAgent --language python
cp -r ../multimodal_agent.py ../video_reader.py ../pyproject.toml ../data-sample app/MultimodalAgent/
```

2. **Deploy to production**:
```bash
agentcore deploy
agentcore status
```

3. **Try it from the CLI**:
```bash
agentcore invoke --runtime MultimodalAgent --payload '{"prompt": "Summarize the document Welcome-Strands-Agents-SDK.pdf"}'
```

## Testing

Run the test script from the `multimodal-agent` folder with the runtime ARN from `agentcore status`. It sends the file name, and the deployed agent reads the copy in its own `data-sample` folder.

### Multimodal Tests (With Image)
```bash
python test_multimodal_agent.py "AGENT_ARN" "data-sample/diagram.jpg"
```

### Document and Video Tests
```bash
python test_multimodal_agent.py "AGENT_ARN" "data-sample/Prompt-Engineering.pdf"
python test_multimodal_agent.py "AGENT_ARN" "data-sample/moderation-video.mp4"
```

### Complete Example
```bash
python test_multimodal_agent.py \
  "arn:aws:bedrock-agentcore:us-west-2:<account-id>:runtime/<runtime-id>" \
  "data-sample/diagram.jpg"
```

## Agent Capabilities

### Image Analysis
- Detailed visual content description
- Object and element identification
- Diagram and architecture analysis

### Document Processing
- PDF text extraction
- Spreadsheet analysis
- Content summarization

### Video Analysis
- Scene and action description
- Visual element identification
- Temporal content analysis

## Model Configuration

The agent uses by default:
- **Model**: `global.anthropic.claude-haiku-5-5` for images and documents (override with the `MODEL_ID` environment variable)
- **Video model**: `global.amazon.nova-2-lite-v1:0`, which takes the video bytes directly (no frame extraction, no S3 upload)
- **Region**: the Region you deploy to (`AWS_REGION`)
- **Tools**: the Strands vended `read` tool (images and documents) and `video_reader`

## Session Management

AgentCore Runtime provides automatic session management:
- **Maximum duration**: 8 hours
- **Idle timeout**: 15 minutes
- **Isolation**: Each session in dedicated microVM

## Response Structure

```json
{
  "result": {
    "role": "assistant",
    "content": [
      {
        "text": "Agent response..."
      }
    ]
  }
}
```

## Error Handling

The test suite handles:
- `ValidationException`: Invalid parameters
- `ResourceNotFoundException`: Agent not found
- `AccessDeniedException`: Insufficient permissions
- `ThrottlingException`: Rate limits

## Limits

- **Maximum payload**: 100 MB
- **Supported formats**: See features list
- **Video size**: up to 18 MB per video (Converse accepts inline video up to 25 MB base64-encoded)
- **Images and documents**: up to 10 MB per file in the `read` tool; the model provider can set lower limits
- **Code package**: under 250 MB, sample files included

## Cleanup

To remove the deployed agent, from the `MultimodalLab` folder:
```bash
agentcore remove all --yes
agentcore deploy --yes
```
