"""VLM-H: Cross-Shot Narrative Flow evaluation."""
import re
from src.modules.base import VLMModule, ModuleResult
from src.context import EvalContext
from src.scorer import SCORING_SCALE_TEXT


class NarrativeFlowModule(VLMModule):
    name = "vlm_h_narrative"
    prompt_template = "vlm_h_narrative.md"

    def run(self, ctx: EvalContext, **kwargs) -> ModuleResult:
        try:
            prev = ctx.metadata.get("prev_shot", {})
            curr = ctx.metadata.get("curr_shot", {})

            prev_prompt = prev.get("prompt", "")
            curr_prompt = curr.get("prompt", "")

            variables = {
                "PREV_PROMPT": prev_prompt,
                "CURR_PROMPT": curr_prompt,
                "PREV_ACTIONS": _extract_actions(prev_prompt),
                "PREV_SCENE": _extract_scene(prev_prompt),
                "CURR_ACTIONS": _extract_actions(curr_prompt),
                "CURR_SCENE": _extract_scene(curr_prompt),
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


def _extract_actions(prompt: str) -> str:
    """Extract character action descriptions from a shot prompt."""
    action_keywords = [
        "walk", "run", "stand", "sit", "look", "turn", "hold", "pick", "grab",
        "reach", "wave", "nod", "smile", "cry", "fight", "jump", "climb",
        "dance", "speak", "talk", "gesture", "point", "throw", "catch",
        "open", "close", "touch", "lean", "kneel", "bow", "polish",
    ]
    sentences = re.split(r'[.;。；]', prompt)
    action_parts = []
    for s in sentences:
        s = s.strip()
        if any(kw.lower() in s.lower() for kw in action_keywords):
            action_parts.append(s)
    return ". ".join(action_parts) if action_parts else "No explicit character actions described in prompt."


def _extract_scene(prompt: str) -> str:
    """Extract scene/environment descriptions from a shot prompt."""
    scene_keywords = [
        "lighthouse", "ocean", "sea", "cliff", "rock", "window", "staircase",
        "interior", "exterior", "room", "sky", "sunset", "sunrise", "fog",
        "forest", "city", "street", "mountain", "river", "beach", "garden",
        "light", "shadow", "golden", "warm", "dark", "bright",
        "background", "setting", "environment", "atmosphere",
    ]
    sentences = re.split(r'[.;。；]', prompt)
    scene_parts = []
    for s in sentences:
        s = s.strip()
        if any(kw.lower() in s.lower() for kw in scene_keywords):
            scene_parts.append(s)
    return ". ".join(scene_parts) if scene_parts else prompt
