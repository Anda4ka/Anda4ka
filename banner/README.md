# Animated banner

`assets/andark-banner.webp` is a 6-second seamless loop rendered in Blender 4.2 (Cycles).

```sh
# 1. Static background (text, grid, frame) -> 1760x640 PNG with transparent corners
#    Rasterize banner/background.svg at 2x, e.g. with headless Chrome. Needs the JetBrains Mono font.
# 2. 3D layer: title, orbits, gyroscope rings, core (120 transparent frames)
blender -b -P banner/scene.py -- Inter-ExtraBold.ttf frames 2
# 3. Composite, add bloom, encode
python3 banner/compose.py bg.png frames assets/andark-banner.webp
```

The title font is [Inter](https://github.com/rsms/inter) ExtraBold. `compose.py` needs Pillow and NumPy.
