#!/usr/bin/env python3
"""Holt einen Musik-Clip von der lokalen Sound-KI und legt ihn unter raw/ ab.

Aufruf: python3 musicgen.py NAME "prompt" [SEKUNDEN] [SEED]
"""
import base64
import json
import os
import sys
import urllib.request

SERVER = os.environ.get("SOUND_KI", "http://192.168.178.191:8177")
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")


def generate(name, prompt, seconds=30, seed=None):
    body = {"prompt": prompt, "seconds": int(seconds)}
    if seed is not None:
        body["seed"] = int(seed)
    request = urllib.request.Request(SERVER + "/generate", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as response:
        data = json.load(response)
    if "error" in data:
        raise SystemExit(f"{name}: {data['error']}")
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, f"{name}.{data.get('format', 'wav')}")
    with open(path, "wb") as f:
        f.write(base64.b64decode(data["audio_base64"]))
    with open(os.path.join(RAW, name + ".txt"), "w") as f:
        f.write(f"seed {data.get('seed')} model {data.get('model')} seconds {data.get('seconds')}\n{prompt}\n")
    return path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    print(generate(*sys.argv[1:5]))
