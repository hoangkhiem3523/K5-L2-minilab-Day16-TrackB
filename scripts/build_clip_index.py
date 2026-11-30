#!/usr/bin/env python3
"""Precompute and save normalized OpenCLIP ViT-B-32 embeddings for all 800 pool images
so the live Demo UI can answer arbitrary text queries in <50ms."""
import csv
from pathlib import Path

import numpy as np
import open_clip
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data_manifest.csv"
IMG_DIR = ROOT / "data_images"
OUT_PATH = ROOT / "outputs" / "clip_embeddings.npz"
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_device() -> str:
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def main():
    device = get_device()
    with MANIFEST_PATH.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("role") == "pool"]
    rows.sort(key=lambda r: r["sample_id"])

    local_clip = Path.home() / ".cache" / "clip" / "ViT-B-32.pt"
    if local_clip.exists():
        model, _, preprocess = open_clip.create_model_and_transforms(
            "ViT-B-32", pretrained=None, quick_gelu=True
        )
        jit_sd = torch.jit.load(str(local_clip), map_location="cpu").state_dict()
        for k in ("input_resolution", "context_length", "vocab_size"):
            jit_sd.pop(k, None)
        model.load_state_dict(jit_sd, strict=True)
    else:
        model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32", pretrained="openai")
    model = model.to(device).eval()

    sample_ids = []
    all_feats = []
    bs = 32
    with torch.no_grad():
        for start in range(0, len(rows), bs):
            batch = rows[start : start + bs]
            imgs = []
            for r in batch:
                p = IMG_DIR / f"{r['sample_id']}.jpg"
                with Image.open(p) as im:
                    imgs.append(preprocess(im.convert("RGB")))
                sample_ids.append(r["sample_id"])
            feats = model.encode_image(torch.stack(imgs).to(device))
            feats = feats / feats.norm(dim=-1, keepdim=True)
            all_feats.append(feats.cpu().numpy().astype(np.float32))

    embeddings = np.concatenate(all_feats, axis=0)
    np.savez_compressed(OUT_PATH, sample_ids=np.array(sample_ids), embeddings=embeddings)
    print(f"Saved {embeddings.shape} embeddings to {OUT_PATH}", flush=True)


if __name__ == "__main__":
    main()
