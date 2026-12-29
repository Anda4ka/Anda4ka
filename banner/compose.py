"""Put the Blender frames over the static background and write the animation.

python3 banner/compose.py <background.png> <frames_dir> <out.webp> [still.png]
"""
import glob
import sys

import numpy as np
from PIL import Image, ImageFilter

bg_path, frames_dir, out = sys.argv[1:4]
bg = Image.open(bg_path).convert("RGBA")
mask = bg.getchannel("A")
frames = []
for path in sorted(glob.glob(frames_dir + "/f_*.png")):
    fg = Image.open(path).convert("RGBA").resize(bg.size, Image.LANCZOS)
    frame = Image.alpha_composite(bg, fg)
    # Bloom: blurred copy of the rendered layer, added on top.
    a = np.asarray(fg, dtype=np.float32) / 255
    lum = a[..., :3].max(axis=-1, keepdims=True)
    bright = np.clip((lum - 0.7) / 0.25, 0, 1)   # only the emissive parts glow
    glow = Image.fromarray((a[..., :3] * a[..., 3:] * bright * 255).astype(np.uint8))
    acc = np.asarray(frame, dtype=np.float32)[..., :3]
    for radius, gain in ((bg.width / 220, 0.35), (bg.width / 55, 0.25)):
        acc += np.asarray(glow.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) * gain
    frame = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)).convert("RGBA")
    frame.putalpha(mask)
    frames.append(frame)

frames[0].save(out, save_all=True, append_images=frames[1:], duration=50, loop=0,
               quality=82, method=6, minimize_size=True)
if len(sys.argv) > 4:
    frames[0].save(sys.argv[4])
