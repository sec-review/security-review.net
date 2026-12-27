"""Bloom and tone mapping of the picture rendered by scene.py."""

import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as g

a = np.load(sys.argv[1] + ".npy")
h = a.shape[0]
c = np.minimum(a, 12)
b = sum(w * np.stack([g(c[..., k], h * s) for k in range(3)], -1) for s, w in ((0.0025, 0.14), (0.010, 0.08), (0.045, 0.07)))
x = np.maximum(a * 0.85 + b, 0) * 1.25
x = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
x = np.clip(x, 0, 1) ** (1 / 2.2)
Image.fromarray((x * 255).astype("uint8")).save(sys.argv[1] + ".png")
