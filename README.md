# ReelBench Evaluation Code

This repository contains the evaluation pipeline and prompt templates for **ReelBench**, a benchmark for systematically evaluating multi-shot narrative video generation under image reference conditions.

## Overview

ReelBench evaluates generated narrative videos across **7 dimensions and 40 sub-dimensions**:

| Dimension | Module | Type | Sub-dimensions |
|---|---|---|---|
| Instruction Alignment | `vlm_a_instruction` | Shot-level | A1–A6 |
| Character Quality | `vlm_b_character` | Shot-level | B1–B7 |
| Visual Quality | `vlm_cd_technical` | Shot-level | C1–C3, D1–D6 |
| Physical Plausibility | `vlm_e_physics` | Shot-level | E1–E7 |
| Visual Continuity | `vlm_f_continuity` | Cross-shot | F1–F4 |
| Cinematic Quality | `vlm_g_cinematic` | Cross-shot | G1–G4 |
| Narrative Coherence | `vlm_h_narrative` | Cross-shot | H1–H3 |

The pipeline uses a multimodal language model (VLM) as the evaluator, processing video frames and reference images through structured evaluation prompts.

## Installation

```bash
pip install -r requirements.txt
```

Dependencies: `openai>=1.0.0`, `pyyaml>=6.0`

Optional: `ffmpeg` (for automatic video compression when files exceed API size limits)

## Configuration

1. Copy the example config:
   ```bash
   cp configs/model_config.yaml.example configs/model_config.yaml
   ```

2. Edit `configs/model_config.yaml` and fill in your API credentials. The pipeline uses an OpenAI-compatible API interface and is configured for Qwen3.5-Plus.

## Usage

```bash
python evaluate.py \
    --data_dir data/examples/story_001 \
    --config configs/model_config.yaml \
    --output results.json
```

The included `data/examples/story_001/manifest.json` illustrates the expected data format. Before running a real evaluation, replace the example media paths with actual video and reference image files.

### Arguments

| Argument | Default | Description |
|---|---|---|
| `--data_dir` | (required) | Path to story data directory |
| `--config` | `configs/model_config.yaml` | Path to model configuration |
| `--prompts_dir` | `prompts` | Path to evaluation prompt templates |
| `--output` | `results.json` | Output JSON path |

## Data Format

Each story is organized in a directory containing a `manifest.json` and media files:

```
story_001/
├── manifest.json
├── videos/
│   ├── shot_0.mp4
│   ├── shot_1.mp4
│   └── shot_2.mp4
└── assets/
    ├── character_keeper.png
    └── scene_lighthouse.png
```

### manifest.json Structure

```json
{
  "name": "Story Title",
  "description": "Story description",
  "total_shots": 3,
  "shots": [
    {
      "id": "shot_001",
      "shot_index": 0,
      "prompt": "Shot generation prompt text...",
      "video_file": "videos/shot_0.mp4",
      "ref_images": ["assets/character.png", "assets/scene.png"],
      "input_payload": {
        "imageUrls": [],
        "referenceOrigin": [
          {"type": "character", "name": "Name", "description": "..."},
          {"type": "scene", "name": "Name", "description": "..."}
        ]
      }
    }
  ]
}
```

## Output Format

The evaluation produces a JSON file with the following structure:

```json
{
  "metadata": {"name": "...", "total_shots": 3},
  "overall_score": 67.3,
  "shot_scores": [65.2, 68.1, 68.6],
  "shot_results": [
    {
      "shot_index": 0,
      "score": 65.2,
      "results": {
        "vlm_a_instruction": {"score": 72.5, "A1_action": {"score": 70, "detail": "..."}, ...},
        "vlm_b_character": {"score": 68.3, ...},
        "vlm_cd_technical": {"score": 61.0, ...},
        "vlm_e_physics": {"score": 55.8, ...}
      }
    }
  ],
  "cross_shot_results": [
    {
      "vlm_f_continuity": {"score": 70.2, "F1_performance": {"score": 72, "detail": "..."}, ...},
      "vlm_g_cinematic": {"score": 68.5, ...},
      "vlm_h_narrative": {"score": 71.0, ...}
    }
  ]
}
```

## Scoring

- **Sub-dimension scores**: 0–100 integer scale, produced by the VLM evaluator
- **Module score**: Mean of sub-dimension scores within the module
- **Shot score**: Mean of shot-level module scores and the average cross-shot score from adjacent pairs
- **Story score**: Mean of all shot scores

## Evaluation Pipeline

```
Stage 1: Shot-level evaluation
    For each shot → run VLM-A (Instruction), VLM-B (Character),
                     VLM-CD (Technical), VLM-E (Physics)

Stage 2: Cross-shot evaluation
    For each adjacent shot pair → run VLM-F (Continuity),
                                   VLM-G (Cinematic), VLM-H (Narrative)

Stage 3: Score aggregation
    Per-shot weighted average → story-level mean
```

## License

This project is released for research purposes during anonymous peer review.
