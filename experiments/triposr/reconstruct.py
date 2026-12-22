"""Experimental single-image 3D reconstruction using official TripoSR weights.

This is an isolated CPU adaptation: the neural model is unchanged, and
scikit-image supplies the marching-cubes surface extraction in place of
compiling the optional native torchmcubes extension. No paid endpoint.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import types
from pathlib import Path

import numpy as np
from PIL import Image
import torch
import trimesh
import rembg
from skimage.measure import marching_cubes as sk_marching_cubes

def marching_cubes(level, threshold):
    verts, faces, _, _ = sk_marching_cubes(
        level.detach().cpu().numpy(), level=float(threshold),
        allow_degenerate=False, gradient_direction="ascent"
    )
    # TripoSR's isosurface helper reverses the native extension's axes.
    return torch.from_numpy(verts[:, ::-1].copy()), torch.from_numpy(faces.copy().astype(np.int64))

adapter = types.ModuleType("torchmcubes")
adapter.marching_cubes = marching_cubes
sys.modules["torchmcubes"] = adapter

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--resolution", type=int, default=192)
parser.add_argument("--threads", type=int, default=4)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(args.threads)
torch.set_num_interop_threads(1)
from tsr.system import TSR
from tsr.utils import remove_background, resize_foreground, to_gradio_3d_orientation

start = time.monotonic()
print("Removing background from the original card...", flush=True)
with Image.open(args.source) as img:
    alpha = remove_background(img.convert("RGBA"), rembg.new_session("u2net"))
alpha.save(args.output / "galo-isolated.png")
alpha = resize_foreground(alpha, 0.85)
rgba = np.asarray(alpha).astype(np.float32) / 255.0
rgb = Image.fromarray((255 * (rgba[..., :3] * rgba[..., 3:4] + (1 - rgba[..., 3:4]) * 0.5)).astype(np.uint8))
rgb.save(args.output / "galo-input.png")

print("Loading official TripoSR model on CPU...", flush=True)
model = TSR.from_pretrained("stabilityai/TripoSR", "config.yaml", "model.ckpt")
model.eval().to("cpu")
model.renderer.set_chunk_size(8192)
print("Reconstructing 3D scene from input image...", flush=True)
with torch.inference_mode():
    codes = model([rgb], device="cpu")
    print("Extracting 3D mesh, resolution", args.resolution, flush=True)
    mesh = model.extract_mesh(codes, True, resolution=args.resolution)[0]
if not len(mesh.vertices) or not len(mesh.faces):
    raise RuntimeError("TripoSR returned an empty mesh")
# Use the orientation supplied by the official TripoSR interactive demo.
mesh = to_gradio_3d_orientation(mesh)
mesh.fix_normals()
mesh.export(args.output / "galo-triposr.glb")
report = {
    "method": "TripoSR official pretrained model, single-image CPU inference",
    "input_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
    "model": "stabilityai/TripoSR",
    "runtime": str(torch.__version__),
    "grid_resolution": args.resolution,
    "vertices": len(mesh.vertices),
    "triangles": len(mesh.faces),
    "watertight": bool(mesh.is_watertight),
    "bounds": mesh.bounds.tolist(),
    "elapsed_seconds": round(time.monotonic() - start, 2),
    "rigged": False,
    "material": "vertex colors inferred from the illustration; no separate team ribbon yet",
}
(args.output / "report.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2), flush=True)
