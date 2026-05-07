"""Base evaluation module for ReelBench."""
import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from src.context import EvalContext
from src.model_client import VLMClient, ModelResponse, call_vlm


@dataclass
class ModuleResult:
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None
    usage: Optional[Dict[str, Any]] = None


class VLMModule:
    """Base class for VLM evaluation modules."""

    name: str = ""
    prompt_template: str = ""  # relative to prompts/ directory

    def __init__(self, client: VLMClient, prompts_dir: str = "prompts"):
        self.client = client
        self.prompts_dir = Path(prompts_dir)

    def run(self, ctx: EvalContext, **kwargs) -> ModuleResult:
        raise NotImplementedError

    def _load_and_render_template(self, variables: Dict[str, Any]) -> Dict[str, str]:
        """Load prompt template and render with variables."""
        prompt_path = self.prompts_dir / self.prompt_template
        if not prompt_path.exists():
            raise FileNotFoundError(f"Prompt template not found: {prompt_path}")

        with open(prompt_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Variable substitution: {{KEY}} -> value
        for key, value in variables.items():
            content = content.replace(f"{{{{{key}}}}}", str(value))

        result = {"system": "", "user": content}

        # Parse ## System Prompt section
        sys_match = re.search(
            r"## (?:System Prompt|Role)\s*\n(.*?)(?=\n## |\Z)", content, re.DOTALL | re.IGNORECASE)
        if sys_match:
            result["system"] = sys_match.group(1).strip()
            result["system"] = re.sub(r"^```\w*\n", "", result["system"])
            result["system"] = re.sub(r"\n```$", "", result["system"])

        # Parse ## User Prompt section
        user_match = re.search(
            r"## (?:User Prompt|Task|Input)\s*\n(.*?)(?=\n## |\Z)", content, re.DOTALL | re.IGNORECASE)
        if user_match:
            result["user"] = user_match.group(1).strip()
            result["user"] = re.sub(r"\n```$", "", result["user"])

        # Parse ## Output Format section and append to system prompt
        output_match = re.search(
            r"## (?:Output Format|Output)\s*\n(.*?)(?=\n## |\Z)", content, re.DOTALL | re.IGNORECASE)
        if output_match:
            output_section = output_match.group(1).strip()
            if result["system"]:
                result["system"] += f"\n\n{output_section}"
            else:
                result["system"] = output_section

        if not result["user"]:
            result["user"] = content

        return result

    def _call_vlm(self, variables: Dict[str, Any],
                  video=None, images: Optional[List[str]] = None) -> ModelResponse:
        """Render template and call VLM."""
        rendered = self._load_and_render_template(variables)
        return call_vlm(
            self.client,
            system=rendered["system"],
            user=rendered["user"],
            images=images,
            video=video,
        )
