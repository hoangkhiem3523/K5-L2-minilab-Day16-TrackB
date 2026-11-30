#!/usr/bin/env python3
"""Local HTTP server for the Day 16 Track B interactive demo UI with live OpenCLIP text search."""
import csv
import json
import time
import urllib.parse
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import open_clip
import torch

ROOT = Path(__file__).resolve().parent.parent
PORT = 8765
INDEX_PATH = ROOT / "outputs" / "clip_embeddings.npz"
MANIFEST_PATH = ROOT / "data_manifest.csv"


class SearchEngine:
    def __init__(self):
        self.ready = False
        self.manifest = {}
        with MANIFEST_PATH.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                self.manifest[r["sample_id"]] = {
                    "source_name": r["source_name"],
                    "source_url": r["source_url"],
                    "license_ref": r["license_ref"],
                }

        if not INDEX_PATH.exists():
            print(f"[WARN] {INDEX_PATH} not found. Run scripts/build_clip_index.py to enable live search.")
            return

        data = np.load(INDEX_PATH, allow_pickle=False)
        self.sample_ids = data["sample_ids"].tolist()
        self.embeddings = data["embeddings"].astype(np.float32)

        self.device = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
        local_clip = Path.home() / ".cache" / "clip" / "ViT-B-32.pt"
        if local_clip.exists():
            model, _, _ = open_clip.create_model_and_transforms(
                "ViT-B-32", pretrained=None, quick_gelu=True
            )
            jit_sd = torch.jit.load(str(local_clip), map_location="cpu").state_dict()
            for k in ("input_resolution", "context_length", "vocab_size"):
                jit_sd.pop(k, None)
            model.load_state_dict(jit_sd, strict=True)
        else:
            model, _, _ = open_clip.create_model_and_transforms("ViT-B-32", pretrained="openai")

        self.model = model.to(self.device).eval()
        self.tokenizer = open_clip.get_tokenizer("ViT-B-32")
        self.ready = True
        print(f"Live OpenCLIP search ready: {len(self.sample_ids)} images indexed on {self.device}.", flush=True)

    def search(self, query: str, k: int = 10) -> dict:
        t0 = time.perf_counter()
        k = max(1, min(40, int(k)))
        with torch.no_grad():
            tokens = self.tokenizer([query]).to(self.device)
            feat = self.model.encode_text(tokens)
            feat = feat / feat.norm(dim=-1, keepdim=True)
            q_vec = feat.squeeze(0).cpu().numpy().astype(np.float32)

        sims = self.embeddings @ q_vec
        top_idx = np.argsort(-sims)[:k]
        results = []
        for rank, idx in enumerate(top_idx, 1):
            sid = self.sample_ids[int(idx)]
            meta = self.manifest.get(sid, {})
            results.append(
                {
                    "rank": rank,
                    "sample_id": sid,
                    "clip_score": round(float(sims[int(idx)]), 4),
                    "source_name": meta.get("source_name", ""),
                    "source_url": meta.get("source_url", ""),
                    "license_ref": meta.get("license_ref", ""),
                }
            )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "query": query,
            "k": k,
            "pool_size": len(self.sample_ids),
            "elapsed_ms": elapsed_ms,
            "results": results,
        }


ENGINE = None


class DemoHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format, *args):
        pass

    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json({"ok": True, "live_search": bool(ENGINE and ENGINE.ready)})
            return
        if parsed.path == "/api/search":
            if not (ENGINE and ENGINE.ready):
                self._send_json({"error": "Live search index not built yet."}, status=503)
                return
            qs = urllib.parse.parse_qs(parsed.query)
            q = (qs.get("q", [""])[0] or "").strip()
            k_str = (qs.get("k", ["10"])[0] or "10").strip()
            if not q:
                self._send_json({"error": "Missing query parameter 'q'."}, status=400)
                return
            try:
                k = int(k_str)
            except ValueError:
                k = 10
            self._send_json(ENGINE.search(q, k=k))
            return
        super().do_GET()


def main():
    global ENGINE
    ENGINE = SearchEngine()
    ThreadingHTTPServer.allow_reuse_address = True
    with ThreadingHTTPServer(("127.0.0.1", PORT), DemoHandler) as httpd:
        url = f"http://127.0.0.1:{PORT}/demo_ui.html"
        print(f"Demo UI running at: {url}", flush=True)
        print("Press Ctrl+C to stop.", flush=True)
        try:
            webbrowser.open(url)
        except Exception:
            pass
        httpd.serve_forever()


if __name__ == "__main__":
    main()
