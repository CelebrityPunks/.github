#!/usr/bin/env python3
"""Download full-resolution versions of the images used in shots.py into hires/."""
import json, os, sys, urllib.request
from shots import SHOTS
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "letter-match-video/1.0 (public-domain image research)"}
os.makedirs(os.path.join(HERE, "hires"), exist_ok=True)
for letter, key, rot, box in SHOTS:
    if not key:
        continue
    dst = os.path.join(HERE, "hires", key + ".jpg")
    if os.path.exists(dst):
        continue
    meta = None
    for d in os.listdir(os.path.join(HERE, "candidates")):
        p = os.path.join(HERE, "candidates", d, key + ".json")
        if os.path.exists(p):
            meta = json.load(open(p)); src_dir = d; break
    if key.startswith("nasa_"):
        nid = key[5:]
        urls = [f"https://images-assets.nasa.gov/image/{nid}/{nid}~large.jpg",
                f"https://images-assets.nasa.gov/image/{nid}/{nid}~medium.jpg"]
    else:
        urls = [meta["image"]]
    for u in urls:
        try:
            req = urllib.request.Request(u.replace(" ", "%20"), headers=UA)
            data = urllib.request.urlopen(req, timeout=60).read()
            open(dst, "wb").write(data); json.dump(meta, open(dst[:-4] + ".json", "w"), indent=1)
            print("ok", key, len(data) // 1024, "KB"); break
        except Exception as e:
            print("fail", key, u, e)
