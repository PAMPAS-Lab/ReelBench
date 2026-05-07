"""
ReelBench Evaluation Pipeline

Evaluates multi-shot narrative videos across 7 dimensions and 40 sub-dimensions.
Runs sequentially: shot-level modules (A-E) first, then cross-shot modules (F-H).

Usage:
    python evaluate.py --data_dir data/examples/story_001 --config configs/model_config.yaml
"""
import argparse
import json
import yaml
from pathlib import Path
from typing import Dict, List

from src.context import EvalContext
from src.data_loader import load_story
from src.model_client import VLMClient
from src.scorer import (
    recalc_module_score, compute_shot_score, compute_story_score,
    SHOT_MODULES, CROSS_MODULES,
)
from src.modules.vlm_a_instruction import InstructionAlignModule
from src.modules.vlm_b_character import CharacterConsistModule
from src.modules.vlm_cd_technical import TechnicalQualityModule
from src.modules.vlm_e_physics import PhysicsPlausibilityModule
from src.modules.vlm_f_continuity import ContinuityModule
from src.modules.vlm_g_cinematic import CinematicCoherenceModule
from src.modules.vlm_h_narrative import NarrativeFlowModule


def create_modules(client: VLMClient, prompts_dir: str = "prompts"):
    """Create all evaluation module instances."""
    kwargs = dict(client=client, prompts_dir=prompts_dir)
    return {
        "vlm_a_instruction": InstructionAlignModule(**kwargs),
        "vlm_b_character": CharacterConsistModule(**kwargs),
        "vlm_cd_technical": TechnicalQualityModule(**kwargs),
        "vlm_e_physics": PhysicsPlausibilityModule(**kwargs),
        "vlm_f_continuity": ContinuityModule(**kwargs),
        "vlm_g_cinematic": CinematicCoherenceModule(**kwargs),
        "vlm_h_narrative": NarrativeFlowModule(**kwargs),
    }


def evaluate_story(data_dir: str, client: VLMClient, prompts_dir: str = "prompts") -> Dict:
    """Evaluate a single story.

    Args:
        data_dir: path to story directory containing manifest.json and videos/
        client: VLM API client
        prompts_dir: path to prompt templates directory

    Returns:
        dict with overall_score, shot_scores, and detailed per-shot results
    """
    story = load_story(data_dir)
    shots = story["shots"]
    metadata = story["metadata"]
    modules = create_modules(client, prompts_dir)

    print(f"Evaluating story: {metadata['name']} ({len(shots)} shots)")

    # --- Stage 1: Shot-level evaluation (A-E) ---
    shot_results: List[Dict] = []
    for shot in shots:
        ctx = EvalContext.from_sample(shot)
        print(f"  Shot {shot['shot_index']}: running shot-level modules...")

        results = {}
        for mod_name in SHOT_MODULES:
            module = modules[mod_name]
            result = module.run(ctx)
            if result.success:
                result.data["score"] = recalc_module_score(result.data)
                results[mod_name] = result.data
                print(f"    {mod_name}: {result.data.get('score', 'N/A')}")
            else:
                print(f"    {mod_name}: FAILED - {result.error}")
                results[mod_name] = {"error": result.error}

        ctx.results = results
        shot_results.append({
            "shot_index": shot["shot_index"],
            "prompt": shot["prompt"],
            "video_path": shot["video_path"],
            "results": results,
        })

    # --- Stage 2: Cross-shot evaluation (F-H) ---
    cross_results: List[Dict] = []
    for i in range(len(shots) - 1):
        prev_shot = shots[i]
        curr_shot = shots[i + 1]

        ctx = EvalContext.from_sample(curr_shot)
        ctx.metadata["prev_shot"] = {
            "prompt": prev_shot["prompt"],
            "video_path": prev_shot["video_path"],
            "results": shot_results[i]["results"],
        }
        ctx.metadata["curr_shot"] = {
            "prompt": curr_shot["prompt"],
            "video_path": curr_shot["video_path"],
            "results": shot_results[i + 1]["results"],
        }

        print(f"  Cross-shot {i}-{i+1}: running cross-shot modules...")
        cross = {}
        for mod_name in CROSS_MODULES:
            module = modules[mod_name]
            result = module.run(ctx)
            if result.success:
                result.data["score"] = recalc_module_score(result.data)
                cross[mod_name] = result.data
                print(f"    {mod_name}: {result.data.get('score', 'N/A')}")
            else:
                print(f"    {mod_name}: FAILED - {result.error}")
                cross[mod_name] = {"error": result.error}

        cross_results.append(cross)

    # --- Stage 3: Score aggregation ---
    shot_scores = []
    for i, sr in enumerate(shot_results):
        cross_prev = cross_results[i - 1] if i > 0 else None
        cross_next = cross_results[i] if i < len(cross_results) else None
        score = compute_shot_score(sr["results"], cross_prev, cross_next)
        shot_scores.append(score)
        sr["score"] = score
        print(f"  Shot {sr['shot_index']} score: {score}")

    overall = compute_story_score(shot_scores)
    print(f"  Story overall score: {overall}")

    return {
        "metadata": metadata,
        "overall_score": overall,
        "shot_scores": shot_scores,
        "shot_results": shot_results,
        "cross_shot_results": cross_results,
    }


def main():
    parser = argparse.ArgumentParser(description="ReelBench Video Evaluation")
    parser.add_argument("--data_dir", required=True, help="Path to story data directory")
    parser.add_argument("--config", default="configs/model_config.yaml",
                        help="Path to model configuration YAML")
    parser.add_argument("--prompts_dir", default="prompts",
                        help="Path to prompt templates directory")
    parser.add_argument("--output", default="results.json",
                        help="Output JSON path")
    args = parser.parse_args()

    with open(args.config, "r") as f:
        config = yaml.safe_load(f)

    vlm_config = config.get("vlm", config)
    client = VLMClient(vlm_config)

    result = evaluate_story(args.data_dir, client, args.prompts_dir)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\nResults saved to {output_path}")


if __name__ == "__main__":
    main()
