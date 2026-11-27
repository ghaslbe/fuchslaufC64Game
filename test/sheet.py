#!/usr/bin/env python3
"""Setzt Testfotos (test/shot_N.png) zu einem Uebersichtsbild zusammen."""
import sys
from PIL import Image

names = sys.argv[1:]
ims = [Image.open(f"test/shot_{n}.png").crop((32, 35, 352, 235)) for n in names]
cols = 2
sheet = Image.new("RGB", (cols * 324, ((len(ims) + 1) // cols) * 204), (60, 60, 60))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * 324, (i // cols) * 204))
sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save("test/sheet.png")
