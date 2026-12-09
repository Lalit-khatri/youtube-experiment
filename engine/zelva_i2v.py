"""Optional Image-to-Video (I2V) adapter scaffold for upgrading Zelva keyframes to full AI video clips.

Supports plugging in your own free-tier or paid API key (Fal.ai Wan 2.2, Replicate Wan,
or Higgsfield/HappyWan) so each graphic-novel keyframe becomes a 3-5s animated clip
while preserving the exact Piper TTS + SFX + Zelva caption stitcher.
"""

import json
import os
import urllib.request
from pathlib import Path
from typing import Optional


def submit_fal_wan_i2v(image_url: str, motion_prompt: str, api_key: Optional[str] = None) -> dict:
    """Example adapter for Fal.ai Wan 2.1/2.2 Image-to-Video (set FAL_KEY env var)."""
    key = api_key or os.environ.get("FAL_KEY")
    if not key:
        raise RuntimeError("Set FAL_KEY environment variable to use Fal Wan I2V.")
    payload = json.dumps({
        "image_url": image_url,
        "prompt": motion_prompt,
        "aspect_ratio": "9:16",
        "num_frames": 81,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://queue.fal.run/fal-ai/wan-i2v",
        data=payload,
        headers={"Authorization": f"Key {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))
