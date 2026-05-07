"""Score aggregation for ReelBench evaluation."""
from typing import Dict, List, Optional
import re

SHOT_MODULES = ["vlm_a_instruction", "vlm_b_character", "vlm_cd_technical", "vlm_e_physics"]
CROSS_MODULES = ["vlm_f_continuity", "vlm_g_cinematic", "vlm_h_narrative"]

SUB_DIM_RE = re.compile(r'^[A-H]\d+_')

SCORING_SCALE_TEXT = """\
### Scoring Criteria (100-point scale, default-range method)

Each sub-dimension uses a **0–100 integer score**. The overall module score equals the mean of all sub-dimension scores (computed automatically; you do not need to calculate the mean manually).

**"Default Range → Asymmetric Self-Check" scoring method (mandatory)**:
1. The **starting evaluation range for all sub-dimensions is 40–70**. Most sub-dimensions of most AI-generated videos should fall within this range.
2. **Breaking upward (>70)**: You must identify clear **positive quality evidence** — performance in this aspect clearly exceeds the current average level of AI video generation, approaching professional production quality. "No obvious problems observed" alone cannot justify a score above 70.
3. **Breaking downward (<40)**: A score below 40 is warranted whenever a **specific, human-perceptible issue** exists during normal viewing. It does not require "severe" or "multiple" defects — a single clearly visible problem is sufficient to break below the lower bound.
4. **Score range semantics**:
   - **85–100**: This aspect reaches professional film/animation production quality; impressively strong positive performance
   - **70–84**: This aspect has clearly describable positive quality highlights
   - **40–69**: Baseline level; no significant highlights and no significant defects
   - **20–39**: Specific defects perceptible to human viewers exist
   - **0–19**: Severe or multiple defects exist
5. **Quality degradation cascade rule**: If the video exhibits sudden full-frame quality collapse during high-amplitude motion (blurring, texture loss, detail collapse), this affects not only the clarity dimension but also all dimensions that depend on visual clarity — if you cannot see clearly, then identity consistency, anatomical structure, costume/props, and other assessments are all compromised."""


def recalc_module_score(result: Dict) -> float:
    """Recalculate module score from sub-dimension scores."""
    scores = []
    for key, val in result.items():
        if SUB_DIM_RE.match(key) and isinstance(val, dict):
            s = val.get("score")
            if isinstance(s, (int, float)):
                scores.append(float(s))
    if scores:
        return round(sum(scores) / len(scores), 1)
    return result.get("score", 0.0)


def compute_shot_score(
    shot_results: Dict[str, Dict],
    cross_prev: Optional[Dict[str, Dict]] = None,
    cross_next: Optional[Dict[str, Dict]] = None,
) -> float:
    """Compute shot score as the mean of all contributing module scores.

    Shot-level modules contribute directly. Cross-shot modules contribute
    with 0.5x weight to each adjacent shot (averaged across the pair).
    """
    scores = []

    for mod_name, result in shot_results.items():
        if isinstance(result, dict) and "score" in result:
            scores.append(result["score"])

    cross_scores = []
    for cross_results in [cross_prev, cross_next]:
        if cross_results:
            for mod_name, result in cross_results.items():
                if isinstance(result, dict) and "score" in result:
                    cross_scores.append(result["score"])

    if cross_scores:
        scores.append(sum(cross_scores) / len(cross_scores))

    return round(sum(scores) / len(scores), 1) if scores else 0.0


def compute_story_score(shot_scores: List[float]) -> float:
    """Compute story-level score as the mean of shot scores."""
    if not shot_scores:
        return 0.0
    return round(sum(shot_scores) / len(shot_scores), 1)
