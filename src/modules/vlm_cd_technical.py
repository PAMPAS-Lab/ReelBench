"""VLM-CD: Technical Quality evaluation."""
import json
from src.modules.base import VLMModule, ModuleResult
from src.context import EvalContext
from src.scorer import SCORING_SCALE_TEXT


class TechnicalQualityModule(VLMModule):
    name = "vlm_cd_technical"
    prompt_template = "vlm_cd_technical.md"

    def run(self, ctx: EvalContext, **kwargs) -> ModuleResult:
        try:
            variables = {"PROMPT": ctx.prompt, "SCORING_SCALE": SCORING_SCALE_TEXT}
            response = self._call_vlm(
                variables=variables,
                video=ctx.get_effective_media(),
            )
            if response.error:
                return ModuleResult(success=False, data={}, error=response.error)
            if response.json_data:
                return ModuleResult(success=True, data=response.json_data, usage=response.usage)
            return ModuleResult(success=False, data={}, error="Failed to parse JSON response")
        except Exception as e:
            return ModuleResult(success=False, data={}, error=str(e))
