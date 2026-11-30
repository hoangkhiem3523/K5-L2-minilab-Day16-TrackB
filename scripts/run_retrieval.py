#!/usr/bin/env python3
"""Day 16 Track B retrieval script on coco-2017-merged-800.

Baseline: YOLO11s class co-occurrence for {person, bench, dog} without spatial rules.
Proposed: OpenCLIP (ViT-B-32, openai) semantic similarity + YOLO11s spatial relation scoring.

Both methods run deterministically (seed=null) on the exact same 800-image pool
defined in data_manifest.csv and select Top-K (K=10) candidates.
"""
import csv
import json
import math
from pathlib import Path

import numpy as np
import open_clip
import torch
from PIL import Image
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data_manifest.csv"
IMG_DIR = ROOT / "data_images"
OUT_DIR = ROOT / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

K = 10
CLS_PERSON = 0
CLS_BENCH = 13
CLS_DOG = 16

POSITIVE_PROMPTS = [
    "a photo of a person sitting on a bench with a dog",
    "a person seated on a park bench next to a dog",
    "someone sitting on a bench together with their dog",
]


def get_device() -> str:
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def box_edge_distance(b1, b2) -> float:
    dx = max(0.0, max(b1[0] - b2[2], b2[0] - b1[2]))
    dy = max(0.0, max(b1[1] - b2[3], b2[1] - b1[3]))
    return math.hypot(dx, dy)


def box_overlap_ratio(b1, b2) -> float:
    ix1, iy1 = max(b1[0], b2[0]), max(b1[1], b2[1])
    ix2, iy2 = min(b1[2], b2[2]), min(b1[3], b2[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    a1 = max(1.0, (b1[2] - b1[0]) * (b1[3] - b1[1]))
    a2 = max(1.0, (b2[2] - b2[0]) * (b2[3] - b2[1]))
    return inter / min(a1, a2)


def box_union(b1, b2):
    return [min(b1[0], b2[0]), min(b1[1], b2[1]), max(b1[2], b2[2]), max(b1[3], b2[3])]


def box_diag(b) -> float:
    return max(1.0, math.hypot(b[2] - b[0], b[3] - b[1]))


def compute_spatial_score(persons, benches, dogs) -> tuple[float, dict]:
    """Compute spatial relation score in [0, 1] for 'person sitting on bench with dog'."""
    best_score = 0.0
    best_info = {"mode": "none"}

    if persons and benches and dogs:
        for p_box, p_conf in persons:
            for b_box, b_conf in benches:
                pb_dist = box_edge_distance(p_box, b_box)
                pb_overlap = box_overlap_ratio(p_box, b_box)
                b_diag = box_diag(b_box)
                pb_prox = math.exp(-2.5 * (pb_dist / b_diag))
                horiz_inter = max(0.0, min(p_box[2], b_box[2]) - max(p_box[0], b_box[0]))
                p_w = max(1.0, p_box[2] - p_box[0])
                horiz_ratio = horiz_inter / p_w
                # Sitting posture proxy: person's vertical span overlaps bench (not standing high above)
                p_cy = 0.5 * (p_box[1] + p_box[3])
                b_h = max(1.0, b_box[3] - b_box[1])
                sitting_ok = 1.0 if (b_box[1] - 0.6 * b_h <= p_cy <= b_box[3] + 0.2 * b_h) else 0.4
                pb_score = (0.45 * pb_prox + 0.35 * min(1.0, pb_overlap * 2.0) + 0.20 * horiz_ratio) * sitting_ok

                group_box = box_union(p_box, b_box)
                g_diag = box_diag(group_box)

                for d_box, d_conf in dogs:
                    d_dist = box_edge_distance(d_box, group_box)
                    d_prox = math.exp(-2.2 * (d_dist / g_diag))
                    conf_factor = (p_conf * b_conf * d_conf) ** (1.0 / 3.0)
                    triple_score = (0.55 * pb_score + 0.45 * d_prox) * (0.6 + 0.4 * conf_factor)
                    if triple_score > best_score:
                        best_score = triple_score
                        best_info = {
                            "mode": "triple",
                            "pb_score": round(pb_score, 3),
                            "d_prox": round(d_prox, 3),
                            "pb_dist_norm": round(pb_dist / b_diag, 3),
                            "d_dist_norm": round(d_dist / g_diag, 3),
                        }
        return min(1.0, best_score), best_info

    # Partial fallback capped at 0.30 so complete triples dominate
    if persons and dogs:
        for p_box, p_conf in persons:
            for d_box, d_conf in dogs:
                dist = box_edge_distance(p_box, d_box)
                prox = math.exp(-2.0 * (dist / max(box_diag(p_box), box_diag(d_box))))
                s = 0.30 * prox * math.sqrt(p_conf * d_conf)
                if s > best_score:
                    best_score = s
                    best_info = {"mode": "person_dog_only", "prox": round(prox, 3)}
    elif persons and benches:
        for p_box, p_conf in persons:
            for b_box, b_conf in benches:
                dist = box_edge_distance(p_box, b_box)
                prox = math.exp(-2.5 * (dist / box_diag(b_box)))
                s = 0.22 * prox * math.sqrt(p_conf * b_conf)
                if s > best_score:
                    best_score = s
                    best_info = {"mode": "person_bench_only", "prox": round(prox, 3)}
    elif benches and dogs:
        for b_box, b_conf in benches:
            for d_box, d_conf in dogs:
                dist = box_edge_distance(b_box, d_box)
                prox = math.exp(-2.0 * (dist / box_diag(b_box)))
                s = 0.22 * prox * math.sqrt(b_conf * d_conf)
                if s > best_score:
                    best_score = s
                    best_info = {"mode": "bench_dog_only", "prox": round(prox, 3)}

    return best_score, best_info


def main():
    device = get_device()
    print(f"Using device: {device}", flush=True)

    with MANIFEST_PATH.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("role") == "pool"]
    rows.sort(key=lambda r: r["sample_id"])
    print(f"Loaded {len(rows)} pool samples from manifest.", flush=True)

    img_paths = []
    img_sizes = {}
    for r in rows:
        p = IMG_DIR / f"{r['sample_id']}.jpg"
        if not p.exists():
            raise FileNotFoundError(f"Missing image: {p}")
        img_paths.append(p)
        with Image.open(p) as im:
            img_sizes[r["sample_id"]] = list(im.size)

    # 1. Run YOLO11s on CPU (cached)
    yolo_cache = OUT_DIR / "yolo_detections.json"
    if yolo_cache.exists():
        print(f"Loading cached YOLO detections from {yolo_cache}...", flush=True)
        detections = json.loads(yolo_cache.read_text(encoding="utf-8"))
    else:
        print("Running YOLO11s detection on CPU...", flush=True)
        yolo_weights = Path("/Users/admin/Downloads/K5-L2-Day16-Mau-Nop-Bai-A-E-v02/B/yolo11s.pt")
        yolo = YOLO(str(yolo_weights) if yolo_weights.exists() else "yolo11s.pt")
        detections = {}
        batch_size = 16
        for start in range(0, len(rows), batch_size):
            batch_rows = rows[start : start + batch_size]
            batch_paths = [str(p) for p in img_paths[start : start + batch_size]]
            results = yolo.predict(
                batch_paths,
                conf=0.20,
                classes=[CLS_PERSON, CLS_BENCH, CLS_DOG],
                device="cpu",
                verbose=False,
            )
            for r, res in zip(batch_rows, results):
                sid = r["sample_id"]
                persons, benches, dogs = [], [], []
                if res.boxes is not None and len(res.boxes) > 0:
                    xyxy = res.boxes.xyxy.cpu().numpy()
                    confs = res.boxes.conf.cpu().numpy()
                    clss = res.boxes.cls.cpu().numpy().astype(int)
                    for box, conf, cls_id in zip(xyxy, confs, clss):
                        item = ([round(float(v), 1) for v in box.tolist()], round(float(conf), 4))
                        if cls_id == CLS_PERSON:
                            persons.append(item)
                        elif cls_id == CLS_BENCH:
                            benches.append(item)
                        elif cls_id == CLS_DOG:
                            dogs.append(item)
                detections[sid] = {"person": persons, "bench": benches, "dog": dogs}
            done = min(start + batch_size, len(rows))
            if done % 160 == 0 or done == len(rows):
                print(f"  YOLO progress: {done}/{len(rows)}", flush=True)
        yolo_cache.write_text(json.dumps(detections), encoding="utf-8")
        print("YOLO detection complete and cached.", flush=True)

    # 2. Run OpenCLIP ViT-B-32 (openai) on MPS
    print(f"Running OpenCLIP ViT-B-32 (openai) encoding on {device}...", flush=True)
    model_name = "ViT-B-32"
    local_clip = Path.home() / ".cache" / "clip" / "ViT-B-32.pt"
    if local_clip.exists():
        model, _, preprocess = open_clip.create_model_and_transforms(
            model_name, pretrained=None, quick_gelu=True
        )
        jit_sd = torch.jit.load(str(local_clip), map_location="cpu").state_dict()
        for k in ("input_resolution", "context_length", "vocab_size"):
            jit_sd.pop(k, None)
        model.load_state_dict(jit_sd, strict=True)
    else:
        model, _, preprocess = open_clip.create_model_and_transforms(model_name, pretrained="openai")
    tokenizer = open_clip.get_tokenizer(model_name)
    model = model.to(device).eval()

    with torch.no_grad():
        text_tokens = tokenizer(POSITIVE_PROMPTS).to(device)
        text_feats = model.encode_text(text_tokens)
        text_feats = text_feats / text_feats.norm(dim=-1, keepdim=True)
        query_feat = text_feats.mean(dim=0, keepdim=True)
        query_feat = query_feat / query_feat.norm(dim=-1, keepdim=True)

        clip_scores = {}
        clip_bs = 32
        for start in range(0, len(rows), clip_bs):
            batch_rows = rows[start : start + clip_bs]
            batch_imgs = []
            for p in img_paths[start : start + clip_bs]:
                with Image.open(p) as im:
                    batch_imgs.append(preprocess(im.convert("RGB")))
            img_tensor = torch.stack(batch_imgs).to(device)
            img_feats = model.encode_image(img_tensor)
            img_feats = img_feats / img_feats.norm(dim=-1, keepdim=True)
            sims = (img_feats @ query_feat.T).squeeze(-1).cpu().numpy()
            for r, sim in zip(batch_rows, sims):
                clip_scores[r["sample_id"]] = float(sim)
        print(f"  CLIP encoded {len(clip_scores)}/{len(rows)} images.", flush=True)

    clip_vals = np.array(list(clip_scores.values()))
    c_min, c_max = float(clip_vals.min()), float(clip_vals.max())
    print(f"CLIP encoding complete. Sim range: [{c_min:.4f}, {c_max:.4f}]", flush=True)

    # 3. Compute Baseline and Proposed scores
    records = []
    for r in rows:
        sid = r["sample_id"]
        det = detections[sid]
        p_max = max([c for _, c in det["person"] if c >= 0.25], default=0.0)
        b_max = max([c for _, c in det["bench"] if c >= 0.25], default=0.0)
        d_max = max([c for _, c in det["dog"] if c >= 0.25], default=0.0)
        n_classes = int(p_max > 0) + int(b_max > 0) + int(d_max > 0)
        baseline_sum = p_max + b_max + d_max

        clip_raw = clip_scores[sid]
        clip_norm = (clip_raw - c_min) / max(1e-8, c_max - c_min)
        spatial_score, spatial_info = compute_spatial_score(
            det["person"], det["bench"], det["dog"]
        )
        proposed_score = 0.50 * clip_norm + 0.50 * spatial_score

        records.append(
            {
                "sample_id": sid,
                "source_name": r["source_name"],
                "source_url": r["source_url"],
                "license_ref": r["license_ref"],
                "img_size": img_sizes[sid],
                "n_classes": n_classes,
                "p_max": round(p_max, 4),
                "b_max": round(b_max, 4),
                "d_max": round(d_max, 4),
                "baseline_sum": round(baseline_sum, 4),
                "clip_raw": round(clip_raw, 4),
                "clip_norm": round(clip_norm, 4),
                "spatial_score": round(spatial_score, 4),
                "spatial_info": spatial_info,
                "proposed_score": round(proposed_score, 4),
                "boxes": det,
            }
        )

    baseline_ranked = sorted(
        records, key=lambda x: (-x["n_classes"], -x["baseline_sum"], x["sample_id"])
    )
    proposed_ranked = sorted(
        records, key=lambda x: (-x["proposed_score"], x["sample_id"])
    )

    top_baseline = baseline_ranked[:K]
    top_proposed = proposed_ranked[:K]

    n_all3 = sum(1 for x in records if x["n_classes"] == 3)
    print(f"\nImages with all 3 classes (conf>=0.25): {n_all3} / {len(records)}", flush=True)

    print("\n=== TOP 10 BASELINE (YOLO Class Co-occurrence) ===", flush=True)
    for rank, x in enumerate(top_baseline, 1):
        print(
            f"  #{rank:2d} {x['sample_id']} | cls={x['n_classes']} sum={x['baseline_sum']:.3f} "
            f"(p={x['p_max']:.2f}, b={x['b_max']:.2f}, d={x['d_max']:.2f})",
            flush=True,
        )

    print("\n=== TOP 10 PROPOSED (CLIP + YOLO Spatial) ===", flush=True)
    for rank, x in enumerate(top_proposed, 1):
        print(
            f"  #{rank:2d} {x['sample_id']} | score={x['proposed_score']:.3f} "
            f"(clip={x['clip_raw']:.3f}/norm={x['clip_norm']:.2f}, spatial={x['spatial_score']:.3f} {x['spatial_info']['mode']})",
            flush=True,
        )

    out_json = OUT_DIR / "retrieval_results.json"
    out_json.write_text(
        json.dumps(
            {
                "k": K,
                "pool_size": len(records),
                "images_with_all_3_classes": n_all3,
                "baseline_top_k": top_baseline,
                "proposed_top_k": top_proposed,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved detailed results to {out_json}", flush=True)


if __name__ == "__main__":
    main()
