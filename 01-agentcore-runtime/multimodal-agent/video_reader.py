from strands import tool
import boto3
import os
from botocore.exceptions import ClientError
from typing import Dict, Any, Optional

# Converse accepts inline video bytes up to 25 MB (base64-encoded); larger videos need an S3 location.
MAX_VIDEO_BYTES = 18 * 1024 * 1024
VIDEO_FORMATS = {".mp4": "mp4", ".mov": "mov", ".mkv": "mkv", ".webm": "webm"}

@tool
def video_reader(
    video_path: str, 
    text_prompt: str = "Describe what you see in this video",
    model_id: str = "global.amazon.nova-2-lite-v1:0",
    region: Optional[str] = None,
    system_prompt: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Analyze video content with Amazon Nova 2 Lite, which takes video natively through the Converse API.

    The video is sent as inline bytes (no S3 upload). Nova analyzes the visual content only, not audio,
    and cannot identify people.

    Args:
        video_path: Absolute path to a local video file (mp4, mov, mkv or webm, up to 18 MB)
        text_prompt: Question or instruction for analyzing the video
        model_id: Bedrock model ID to use for analysis
        region: AWS region for Bedrock client (defaults to AWS_REGION)
        system_prompt: Custom system prompt for analysis

    Returns:
        Dictionary with video analysis results
    """
    video_format = VIDEO_FORMATS.get(os.path.splitext(video_path)[1].lower())
    if not video_format:
        return {"status": "error", "content": [{"text": "❌ Unsupported video format. Supported: mp4, mov, mkv, webm"}]}
    if not os.path.exists(video_path):
        return {"status": "error", "content": [{"text": f"❌ Video file not found: {video_path}"}]}
    if os.path.getsize(video_path) > MAX_VIDEO_BYTES:
        return {"status": "error", "content": [{"text": "❌ Video is larger than 18 MB. Compress it or use an S3 location."}]}

    try:
        with open(video_path, "rb") as video_file:
            video_bytes = video_file.read()

        bedrock_client = boto3.client("bedrock-runtime", region_name=region or os.getenv("AWS_REGION"))
        response = bedrock_client.converse(
            modelId=model_id,
            messages=[{
                "role": "user",
                "content": [
                    {"video": {"format": video_format, "source": {"bytes": video_bytes}}},
                    {"text": text_prompt},
                ],
            }],
            system=[{"text": system_prompt or "Always answer in the same language you are asked."}],
        )
        analysis = "".join(block.get("text", "") for block in response["output"]["message"]["content"])

        detailed_response = f"""🎥 Video Analysis Results:

{analysis}

---
**Technical Details:**
- Model Used: {model_id}
- Video Path: {video_path}
"""
        return {"status": "success", "content": [{"text": detailed_response}]}

    except ClientError as e:
        return {"status": "error", "content": [{"text": f"❌ AWS Error: {e.response['Error']['Message']}"}]}
