#!/usr/bin/env python3
"""Holt ein Bild von der lokalen Bild-KI und legt es unter ai/raw/ ab.

Aufruf: python3 aigen.py NAME "prompt" [BREITExHOEHE] [MODELL]
Der Server liefert jedes Mal ein anderes Bild - die Rohbilder in ai/raw/
sind deshalb die Vorlagen, aus denen sprites.py die C64-Grafik baut.
"""
import base64
import json
import os
import sys
import urllib.request

SERVER = os.environ.get("BILD_KI", "http://192.168.178.191:8765")
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ai", "raw")


def generate(name, prompt, size="512x448", model="flux2-klein"):
    body = json.dumps({"prompt": prompt, "model": model, "size": size}).encode()
    request = urllib.request.Request(SERVER + "/generate", data=body)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=600) as response:
                data = json.load(response)
            break
        except Exception as error:                 # HTTP 500: nochmal versuchen
            if attempt == 2:
                raise SystemExit(f"{name}: {error}")
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, name + ".png")
    with open(path, "wb") as f:
        f.write(base64.b64decode(data["image"]))
    with open(os.path.join(RAW, name + ".txt"), "w") as f:
        f.write(f"{model} {size}\n{prompt}\n")
    return path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    print(generate(*sys.argv[1:5]))
