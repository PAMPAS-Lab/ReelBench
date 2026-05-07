"""VLM-B: Character Consistency evaluation."""
import json
from src.modules.base import VLMModule, ModuleResult
from src.context import EvalContext
from src.scorer import SCORING_SCALE_TEXT


class CharacterConsistModule(VLMModule):
    name = "vlm_b_character"
    prompt_template = "vlm_b_character.md"

    def run(self, ctx: EvalContext, **kwargs) -> ModuleResult:
        try:
            variables = {
                "PROMPT": ctx.prompt,
                "SCORING_SCALE": SCORING_SCALE_TEXT,
                "CHAR_LABELS": self._format_character_labels(ctx.reference_origin),
            }
            images = ctx.get_effective_character_refs()
            response = self._call_vlm(
                variables=variables,
                video=ctx.get_effective_media(),
                images=images if images else None,
            )
            if response.error:
                return ModuleResult(success=False, data={}, error=response.error)
            if response.json_data:
                return ModuleResult(success=True, data=response.json_data, usage=response.usage)
            return ModuleResult(success=False, data={}, error="Failed to parse JSON response")
        except Exception as e:
            return ModuleResult(success=False, data={}, error=str(e))

    @staticmethod
    def _format_character_labels(reference_origin) -> str:
        characters = []
        for ref in reference_origin or []:
            if str(ref.get("type", "")).lower() not in {"character", "char"}:
                continue
            name = str(ref.get("name", "")).strip() or "Unnamed character"
            description = str(ref.get("description", "")).strip()
            if description:
                characters.append(f"- {name}: {description}")
            else:
                characters.append(f"- {name}")
        if not characters:
            return "No explicit character reference labels are provided."
        return "Character reference labels:\n" + "\n".join(characters)
