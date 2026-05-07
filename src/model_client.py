"""Unified model client for VLM/LLM API calls via OpenAI-compatible interface."""
import json
import base64
import time
import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass


@dataclass
class ModelResponse:
    content: str
    json_data: Optional[Dict] = None
    usage: Optional[Dict] = None
    error: Optional[str] = None


class VLMClient:
    """OpenAI-compatible API client supporting text, image, and video inputs."""

    VIDEO_MAX_BYTES = 9 * 1024 * 1024

    def __init__(self, config: Dict[str, Any]):
        """
        Args:
            config: dict with keys: api_key, base_url, model, max_tokens,
                    temperature, seed, top_p, video_fps (optional)
        """
        from openai import OpenAI
        self.config = config
        self.client = OpenAI(
            api_key=config["api_key"],
            base_url=config["base_url"],
            timeout=config.get("timeout", 120),
            max_retries=0,
        )

    def chat(self, system: str, user: str,
             images: Optional[List[str]] = None,
             video=None) -> ModelResponse:
        try:
            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            user_content = []
            if user:
                user_content.append({"type": "text", "text": user})

            # Add video(s)
            video_list = [video] if isinstance(video, str) else (video or [])
            for v in video_list:
                block = None
                if v.startswith(("http://", "https://")):
                    block = {"type": "video_url", "video_url": {"url": v}}
                elif Path(v).exists():
                    data = self._encode_video(v)
                    mt = self._get_video_media_type(v)
                    block = {"type": "video_url", "video_url": {"url": f"data:{mt};base64,{data}"}}
                if block:
                    fps = self.config.get("video_fps")
                    if fps is not None:
                        block["fps"] = fps
                    user_content.append(block)

            # Add images
            if images:
                for img in images:
                    if img.startswith(("http://", "https://")):
                        user_content.append({"type": "image_url", "image_url": {"url": img}})
                    elif Path(img).exists():
                        data = self._encode_image(img)
                        mt = self._get_image_media_type(img)
                        user_content.append({"type": "image_url", "image_url": {"url": f"data:{mt};base64,{data}"}})

            messages.append({"role": "user", "content": user_content if len(user_content) > 1 else user})

            kwargs = {
                "model": self.config["model"],
                "messages": messages,
                "max_tokens": self.config.get("max_tokens", 4096),
                "temperature": self.config.get("temperature", 0.1),
            }
            if self.config.get("seed") is not None:
                kwargs["seed"] = self.config["seed"]
            if self.config.get("top_p") is not None:
                kwargs["top_p"] = self.config["top_p"]
            if self.config.get("top_k") is not None:
                kwargs["extra_body"] = {"top_k": self.config["top_k"]}

            response = self.client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content or ""
            return ModelResponse(
                content=content,
                json_data=self._parse_json(content),
                usage=response.usage.model_dump() if response.usage else None,
            )
        except Exception as e:
            return ModelResponse(content="", error=str(e))

    # --- JSON parsing ---
    @staticmethod
    def _parse_json(content: str) -> Optional[Dict]:
        if not content or not content.strip():
            return None
        content = content.strip()
        # Strategy 1: direct parse
        try:
            r = json.loads(content)
            return r if isinstance(r, dict) else {"items": r} if isinstance(r, list) else {"value": r}
        except json.JSONDecodeError:
            pass
        # Strategy 2: extract from markdown code blocks
        for pat in [r'```json\s*([\s\S]*?)```', r'```\s*([\s\S]*?)```']:
            for m in re.findall(pat, content, re.IGNORECASE):
                try:
                    r = json.loads(m.strip())
                    return r if isinstance(r, dict) else {"items": r} if isinstance(r, list) else {"value": r}
                except json.JSONDecodeError:
                    continue
        # Strategy 3: find outermost { }
        start, end = content.find('{'), content.rfind('}')
        if start != -1 and end > start:
            try:
                return json.loads(content[start:end + 1])
            except json.JSONDecodeError:
                pass
        return None

    # --- Media encoding ---
    @staticmethod
    def _encode_image(path: str) -> str:
        with open(path, 'rb') as f:
            return base64.b64encode(f.read()).decode()

    @staticmethod
    def _get_image_media_type(path: str) -> str:
        return {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png',
                '.gif': 'image/gif', '.webp': 'image/webp'}.get(Path(path).suffix.lower(), 'image/jpeg')

    def _encode_video(self, path: str) -> str:
        if Path(path).stat().st_size > self.VIDEO_MAX_BYTES:
            compressed = self._compress_video(path)
            if compressed:
                path = compressed
        with open(path, 'rb') as f:
            return base64.b64encode(f.read()).decode()

    @staticmethod
    def _compress_video(path: str) -> Optional[str]:
        import subprocess, tempfile
        for scale in ["-2:480", "-2:360", "-2:240"]:
            tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
            tmp.close()
            try:
                subprocess.run(
                    ["ffmpeg", "-y", "-i", path, "-vf", f"scale={scale}",
                     "-c:v", "libx264", "-preset", "fast", "-crf", "28", "-an", tmp.name],
                    capture_output=True, timeout=60)
                if 0 < Path(tmp.name).stat().st_size <= 9 * 1024 * 1024:
                    return tmp.name
                Path(tmp.name).unlink(missing_ok=True)
            except Exception:
                Path(tmp.name).unlink(missing_ok=True)
        return None

    @staticmethod
    def _get_video_media_type(path: str) -> str:
        return {'.mp4': 'video/mp4', '.mov': 'video/quicktime',
                '.webm': 'video/webm'}.get(Path(path).suffix.lower(), 'video/mp4')


def call_vlm(client: VLMClient, system: str, user: str,
             images: Optional[List[str]] = None, video=None,
             max_retries: int = 3, initial_delay: float = 25.0) -> ModelResponse:
    """Call VLM with retry logic (exponential backoff, 429 handling)."""
    delay = initial_delay
    last_error = None
    for attempt in range(max_retries):
        response = client.chat(system=system, user=user, images=images, video=video)
        if response.error:
            last_error = response.error
            retry_match = re.search(r'[Rr]etry in (\d+\.?\d*)', last_error)
            wait = max(float(retry_match.group(1)) + 5, 25.0) if retry_match and '429' in last_error else max(delay, 25.0)
            print(f"[Retry {attempt+1}/{max_retries}] {last_error[:200]}... waiting {wait:.0f}s")
            time.sleep(min(wait, 120))
            delay = min(delay * 2, 90.0)
            continue
        if response.json_data or response.content:
            return response
        last_error = "Empty response"
        time.sleep(max(delay, 25.0))
        delay = min(delay * 2, 90.0)
    return ModelResponse(content="", error=f"Failed after {max_retries} attempts: {last_error}")
