<p align="center">
  <a href="https://pampas-lab.github.io/ReelBench/"><img src="project-page/media/reelbench.jpg" width="100%" alt="ReelBench: Towards Systematic Evaluation of Multi-Shot Narrative Video Generation under Image Reference"></a>
</p>

<p align="center">
  <a href="https://pampas-lab.github.io/ReelBench/"><img src="https://img.shields.io/badge/Project-Page-b3262d" alt="Project Page"></a>
  <a href="https://openreview.net/forum?id=X7vtATvMpt"><img src="https://img.shields.io/badge/Paper-OpenReview-b3262d" alt="Paper on OpenReview"></a>
  <a href="https://www.kaggle.com/datasets/ab0a86300a9dd7b939d97544b14ab6a1858b832097e16571c206491dd5d5fb18"><img src="https://img.shields.io/badge/Dataset-Kaggle-b3262d" alt="Dataset Kaggle"></a>
  <a href="#license"><img src="https://img.shields.io/badge/Code-Apache%202.0-b3262d" alt="Code license: Apache 2.0"></a>
  <a href="#citation"><img src="https://img.shields.io/badge/Citation-BibTeX-b3262d" alt="Citation BibTeX"></a>
</p>

# ReelBench: Towards Systematic Evaluation of Multi-Shot Narrative Video Generation under Image Reference

[Fengjing Zhang](https://openreview.net/profile?id=~Fengjing_Zhang1)<sup>∗</sup>, [Longrong Chen](https://openreview.net/profile?id=~Longrong_Chen1)<sup>∗</sup>, [Buyue Zhou](https://openreview.net/profile?id=~Buyue_Zhou1)<sup>∗</sup>, [Jian Peng](https://openreview.net/profile?id=~Jian_Peng3), [Meiling Lin](https://openreview.net/profile?id=~Meiling_Lin1), [Changliang Xu](https://openreview.net/profile?id=~Changliang_Xu1)<sup>†</sup>

Hangzhou Institute for Advanced Study, University of Chinese Academy of Sciences<br>
∗ Equal contribution · † Corresponding author

We introduce **ReelBench**, an evaluation framework and dataset for image-guided multi-shot narrative video generation. ReelBench supports controlled comparisons among different image reference conditions within the same story and evaluates generated videos along seven dimensions and 40 subdimensions.

[![ReelBench data, evaluation dimensions and reference conditions](project-page/media/teaser.png)](https://pampas-lab.github.io/ReelBench/)

## Evaluation

This repository provides the evaluator and prompts for scoring generated videos. It takes an ordered story manifest, video clips and reference images as input. The example manifest illustrates the schema; media must be supplied separately.

| Dimension | Module | Type | Subdimensions |
|---|---|---|---|
| Instruction Alignment | `vlm_a_instruction` | Shot-level | A1–A6 |
| Character Quality | `vlm_b_character` | Shot-level | B1–B7 |
| Visual Quality | `vlm_cd_technical` | Shot-level | C1–C3, D1–D6 |
| Physical Plausibility | `vlm_e_physics` | Shot-level | E1–E7 |
| Visual Continuity | `vlm_f_continuity` | Cross-shot | F1–F4 |
| Cinematic Quality | `vlm_g_cinematic` | Cross-shot | G1–G4 |
| Narrative Coherence | `vlm_h_narrative` | Cross-shot | H1–H3 |

The pipeline uses a multimodal language model (VLM) as the evaluator, processing video frames and reference images through structured evaluation prompts.

## Quick start

```bash
git clone https://github.com/PAMPAS-Lab/ReelBench.git
cd ReelBench
python -m pip install -r requirements.txt
cp configs/model_config.yaml.example configs/model_config.yaml
```

Set `vlm.api_key` in the local, ignored configuration file. Check the endpoint and model identifier for your provider. The paper uses Qwen3.5-Plus. The evaluator sends media and prompts to the configured API and may incur charges. Install FFmpeg for automatic compression of large videos.

Prepare a story directory using the [example manifest](data/examples/story_001/manifest.json). Resolve each media path relative to that directory. Then run:

```bash
python evaluate.py --data_dir /path/to/story --output results.json
```

The output includes `overall_score`, `shot_scores`, `shot_results`, `cross_shot_results` and story metadata. See [the scoring implementation](src/scorer.py) for aggregation details.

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

- **Subdimension scores**: 0–100 integer scale, produced by the VLM evaluator
- **Module score**: Mean of subdimension scores within the module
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

The ReelBench source code is licensed under the [Apache License 2.0](LICENSE).

The [ReelBench dataset](https://www.kaggle.com/datasets/ab0a86300a9dd7b939d97544b14ab6a1858b832097e16571c206491dd5d5fb18) is subject to the terms listed on Kaggle. The code license does not cover the dataset, paper, figures, images, or videos.

## Citation

```bibtex
@inproceedings{zhang2027reelbench,
  title = {{ReelBench}: Towards Systematic Evaluation of Multi-Shot Narrative Video Generation under Image Reference},
  author = {Fengjing Zhang and Longrong Chen and Buyue Zhou and Jian Peng and Meiling Lin and Changliang Xu},
  booktitle = {International Conference on Learning Representations},
  year = {2027},
  url = {https://openreview.net/forum?id=X7vtATvMpt}
}
```
