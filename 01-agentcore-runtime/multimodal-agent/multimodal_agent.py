from bedrock_agentcore import BedrockAgentCoreApp
from strands.models import BedrockModel
from strands import Agent
from strands.hooks import BeforeToolCallEvent
from strands.vended_tools import read
from video_reader import video_reader
from pathlib import Path
import os

app = BedrockAgentCoreApp()

MODEL_ID = os.getenv("MODEL_ID", "global.anthropic.claude-haiku-5-5")
DATA_DIR = Path(__file__).resolve().parent / "data-sample"

# Multimodal system prompt
MULTIMODAL_SYSTEM_PROMPT = f"""You are a helpful assistant that can process documents, images, and videos. 
Analyze their contents and provide relevant information.
Sample files are in {DATA_DIR}. Tools need absolute paths, so resolve file names against that folder.

You can:
1. For PNG, JPEG/JPG, GIF, or WebP formats use read to process file
2. For PDF, csv, docx, xls or xlsx formats use read to process file  
3. For MP4, MOV, MKV, WebM formats use video_reader to process file

When displaying responses:
- Format answers in a human-readable way
- Highlight important information
- Handle errors appropriately
- Convert technical terms to user-friendly language
- Always reply in the original user language
"""


def only_sample_files(event: BeforeToolCallEvent) -> None:
    """Keep file tools inside DATA_DIR so a prompt can't read other files on the runtime."""
    tool_input = event.tool_use["input"]
    path = tool_input.get("path") or tool_input.get("video_path") or ""
    if not Path(path).resolve().is_relative_to(DATA_DIR):
        event.cancel_tool = f"Only files in {DATA_DIR} can be read."

# Global agent variable
multimodal_agent = None

def get_agent():
    """Initialize agent if not already created"""
    global multimodal_agent
    if multimodal_agent is None:
        bedrock_model = BedrockModel(model_id=MODEL_ID)
        
        multimodal_agent = Agent(
            system_prompt=MULTIMODAL_SYSTEM_PROMPT,
            tools=[read, video_reader],
            hooks=[only_sample_files],
            model=bedrock_model
        )
    return multimodal_agent

@app.entrypoint
def invoke(payload):
    """Multimodal AI agent function"""
    user_message = payload.get("prompt", "Hello! How can I help you analyze images, documents, or videos today?")
    agent = get_agent()
    result = agent(user_message)
    return {"result": result.message}

if __name__ == "__main__":
    app.run()
