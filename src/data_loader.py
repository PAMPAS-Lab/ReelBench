"""Data loader for ReelBench evaluation data."""
import json
from pathlib import Path
from typing import List, Dict


def load_story(data_dir: str) -> Dict:
    """Load a story from its manifest.json.

    Returns:
        dict with keys: metadata (dict), shots (list of shot dicts)
    """
    data_path = Path(data_dir)
    manifest_path = data_path / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    shots = []
    for shot in sorted(manifest.get("shots", []), key=lambda x: x.get("shot_index", 0)):
        vf = shot["video_file"]
        video_path = Path(vf) if Path(vf).is_absolute() else data_path / vf
        ref_paths = [
            str(Path(r) if Path(r).is_absolute() else data_path / r)
            for r in shot.get("ref_images", [])
        ]
        image_urls = shot.get("input_payload", {}).get("imageUrls", [])
        ref_urls = [u for u in image_urls if isinstance(u, str) and u.startswith("http")]

        shots.append({
            "id": shot["id"],
            "shot_index": shot["shot_index"],
            "prompt": shot.get("prompt", ""),
            "video_path": str(video_path),
            "ref_image_paths": ref_paths,
            "ref_image_urls": ref_urls,
            "reference_origin": shot.get("input_payload", {}).get("referenceOrigin", []),
        })

    metadata = {
        "name": manifest.get("name", ""),
        "description": manifest.get("description", ""),
        "total_shots": manifest.get("total_shots", len(shots)),
    }
    return {"metadata": metadata, "shots": shots}
