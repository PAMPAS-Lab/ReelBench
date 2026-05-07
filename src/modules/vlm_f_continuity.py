"""VLM-F: Cross-Shot Visual Continuity evaluation."""
import json
from src.modules.base import VLMModule, ModuleResult
from src.context import EvalContext
from src.scorer import SCORING_SCALE_TEXT


class ContinuityModule(VLMModule):
    name = "vlm_f_continuity"
    prompt_template = "vlm_f_continuity.md"

    def run(self, ctx: EvalContext, **kwargs) -> ModuleResult:
        try:
            prev = ctx.metadata.get("prev_shot", {})
            curr = ctx.metadata.get("curr_shot", {})
            prev_res = prev.get("results", {})
            curr_res = curr.get("results", {})

            variables = {
                "PREV_PROMPT": prev.get("prompt", ""),
                "CURR_PROMPT": curr.get("prompt", ""),
                "PREV_A_SUMMARY": self._extract_summary(prev_res, "vlm_a_instruction"),
                "PREV_B_SUMMARY": self._extract_summary(prev_res, "vlm_b_character"),
                "CURR_A_SUMMARY": self._extract_summary(curr_res, "vlm_a_instruction"),
                "CURR_B_SUMMARY": self._extract_summary(curr_res, "vlm_b_character"),
                "SCORING_SCALE": SCORING_SCALE_TEXT,
            }

            prev_video = prev.get("video_path", "")
            curr_video = curr.get("video_path", ctx.get_effective_media())
            videos = [v for v in [prev_video, curr_video] if v]

            response = self._call_vlm(variables=variables, video=videos if videos else None)
            if response.error:
                return ModuleResult(success=False, data={}, error=response.error)
            if response.json_data:
                return ModuleResult(success=True, data=response.json_data, usage=response.usage)
            return ModuleResult(success=False, data={}, error="Failed to parse JSON response")
        except Exception as e:
            return ModuleResult(success=False, data={}, error=str(e))

    @staticmethod
    def _extract_summary(results: dict, mod_name: str) -> str:
        data = results.get(mod_name, {})
        if isinstance(data, dict):
            return data.get("summary", json.dumps(data, ensure_ascii=False)[:300])
        return str(data)[:300]
