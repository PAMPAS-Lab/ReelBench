"""Evaluation context for passing data through the pipeline."""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, List, Optional


@dataclass
class EvalContext:
    """Unified evaluation context shared across pipeline stages."""
    sample_id: str = ""
    prompt: str = ""
    media_path: str = ""  # video path
    ref_media_paths: List[str] = field(default_factory=list)
    ref_media_urls: List[str] = field(default_factory=list)
    character_ref_paths: List[str] = field(default_factory=list)
    character_ref_urls: List[str] = field(default_factory=list)
    storyboard_paths: List[str] = field(default_factory=list)
    storyboard_urls: List[str] = field(default_factory=list)
    reference_origin: List[Dict] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    results: Dict[str, Any] = field(default_factory=dict)

    def set_result(self, module_name: str, result: Dict):
        self.results[module_name] = result

    def get_result(self, module_name: str) -> Dict:
        return self.results.get(module_name, {})

    def get_effective_media(self) -> str:
        if self.media_path and Path(self.media_path).exists():
            return str(Path(self.media_path).resolve())
        return self.media_path

    def get_effective_storyboard(self) -> List[str]:
        result = []
        for p in self.storyboard_paths:
            if Path(p).exists():
                result.append(str(Path(p).resolve()))
        if not result:
            result = self.storyboard_urls
        return result

    def get_effective_character_refs(self) -> List[str]:
        result = []
        for p in self.character_ref_paths:
            if Path(p).exists():
                result.append(str(Path(p).resolve()))
        if not result:
            result = self.character_ref_urls
        return result

    @classmethod
    def from_sample(cls, sample: Dict) -> "EvalContext":
        ctx = cls()
        ctx.sample_id = sample.get("id", "")
        ctx.prompt = sample.get("prompt", "")
        ctx.media_path = sample.get("video_path", "")
        ctx.ref_media_paths = sample.get("ref_image_paths", [])
        ctx.ref_media_urls = sample.get("ref_image_urls", [])
        ctx.reference_origin = sample.get("reference_origin", [])

        ref_paths = sample.get("ref_image_paths", [])
        ref_origins = sample.get("reference_origin", [])
        char_types = {"character", "char"}
        story_types = {"scene", "storyboard", "prop"}
        for i, ref in enumerate(ref_origins):
            rtype = ref.get("type", "").lower()
            if i < len(ref_paths):
                if rtype in char_types:
                    ctx.character_ref_paths.append(ref_paths[i])
                else:
                    ctx.storyboard_paths.append(ref_paths[i])
        if not ctx.storyboard_paths and not ctx.character_ref_paths:
            ctx.storyboard_paths = list(ref_paths)
        return ctx
