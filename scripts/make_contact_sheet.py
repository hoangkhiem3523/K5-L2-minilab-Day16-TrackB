#!/usr/bin/env python3
"""Render contact sheets of Top-K baseline and proposed images to a scratch folder
outside the git repository for manual verification."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "data_images"
RESULTS_PATH = ROOT / "outputs" / "retrieval_results.json"


def make_grid(items, title, out_path: Path, cols=5, thumb_w=380, thumb_h=285):
    rows = (len(items) + cols - 1) // cols
    header_h = 50
    label_h = 46
    canvas = Image.new("RGB", (cols * thumb_w, header_h + rows * (thumb_h + label_h)), (248, 250, 252))
    draw = ImageDraw.Draw(canvas)
    draw.text((16, 14), title, fill=(15, 23, 42))

    for idx, item in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = c * thumb_w
        y0 = header_h + r * (thumb_h + label_h)
        sid = item["sample_id"]
        img_p = IMG_DIR / f"{sid}.jpg"
        with Image.open(img_p) as im:
            im = im.convert("RGB")
            im.thumbnail((thumb_w - 8, thumb_h - 8))
            ox = x0 + (thumb_w - im.width) // 2
            oy = y0 + (thumb_h - im.height) // 2
            canvas.paste(im, (ox, oy))
        draw.rectangle([x0 + 2, y0 + 2, x0 + thumb_w - 2, y0 + thumb_h + label_h - 2], outline=(203, 213, 225), width=2)
        line1 = f"#{idx+1} {sid}"
        if title.startswith("BASELINE"):
            line2 = f"cls={item['n_classes']} p={item['p_max']:.2f} b={item['b_max']:.2f} d={item['d_max']:.2f}"
        else:
            line2 = f"score={item['proposed_score']:.3f} clip={item['clip_raw']:.2f} sp={item['spatial_score']:.2f}"
        draw.text((x0 + 8, y0 + thumb_h + 4), line1, fill=(15, 23, 42))
        draw.text((x0 + 8, y0 + thumb_h + 22), line2, fill=(71, 85, 105))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    print(f"Saved {out_path}")


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "outputs"
    data = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    make_grid(data["baseline_top_k"], "BASELINE Top-10 (YOLO Class Co-occurrence)", out_dir / "baseline_top10_800.jpg")
    make_grid(data["proposed_top_k"], "PROPOSED Top-10 (CLIP + YOLO Spatial)", out_dir / "proposed_top10_800.jpg")


if __name__ == "__main__":
    main()
