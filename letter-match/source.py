#!/usr/bin/env python3
"""Find public-domain images from approved libraries and save thumbnails + provenance.

Only items the library itself marks as public domain are kept:
  met      The Met Open Access         isPublicDomain == true (CC0)
  nasa     NASA Image and Video Library NASA-produced media (public domain); items whose
                                        description mentions copyright/courtesy are skipped
  commons  Wikimedia Commons           LicenseShortName is Public domain / PD-* / CC0

Usage: python3 source.py <met|nasa|commons> "<query>" <tag> [max]
Writes candidates/<tag>/<source>_<id>.jpg and .json (title, credit, license, page URL, image URL).
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "letter-match-video/1.0 (public-domain image research)"}


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return data if binary else json.loads(data)


def save(tag, key, img_url, meta):
    d = os.path.join(HERE, "candidates", tag)
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, re.sub(r"[^A-Za-z0-9_-]", "_", key))
    if os.path.exists(base + ".jpg"):
        return
    try:
        data = get(img_url, binary=True)
    except Exception as e:  # noqa: BLE001
        print("  skip", key, e)
        return
    with open(base + ".jpg", "wb") as fh:
        fh.write(data)
    with open(base + ".json", "w") as fh:
        json.dump(meta, fh, indent=1)
    print("  +", key, meta["title"][:70])


def met(q, tag, mx):
    ids = get("https://collectionapi.metmuseum.org/public/collection/v1.1/search?hasImages=true&q="
              + urllib.parse.quote(q)).get("objectIDs") or []
    n = 0
    for oid in ids[:mx * 4]:
        try:
            o = get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
        except Exception:  # noqa: BLE001  (some listed objects 404)
            continue
        if not o.get("isPublicDomain") or not o.get("primaryImageSmall"):
            continue
        save(tag, f"met_{oid}", o["primaryImageSmall"], {
            "source": "The Met", "title": o.get("title", ""), "date": o.get("objectDate", ""),
            "credit": "The Metropolitan Museum of Art, Open Access (CC0)", "license": "Public domain (CC0)",
            "page": o.get("objectURL"), "image": o.get("primaryImage")})
        n += 1
        if n >= mx:
            break


def nasa(q, tag, mx):
    res = get("https://images-api.nasa.gov/search?media_type=image&q=" + urllib.parse.quote(q))
    n = 0
    for it in res["collection"]["items"]:
        d = it["data"][0]
        desc = (d.get("description", "") + " " + d.get("secondary_creator", "")).lower()
        if any(w in desc for w in ("copyright", "courtesy of", "©", "getty", "reuters", "associated press")):
            continue
        thumb = next((lk["href"] for lk in it.get("links", []) if lk.get("render") == "image"), None)
        if not thumb:
            continue
        nid = d["nasa_id"]
        save(tag, f"nasa_{nid}", thumb.replace("~thumb", "~medium").replace(" ", "%20"), {
            "source": "NASA Image Library", "title": d.get("title", ""), "date": d.get("date_created", "")[:10],
            "credit": f"NASA{(' / ' + d['center']) if d.get('center') else ''}", "license": "Public domain (NASA)",
            "page": f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}", "image": thumb})
        n += 1
        if n >= mx:
            break


def commons(q, tag, mx):
    api = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search"
           "&gsrnamespace=6&gsrlimit=40&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=800&gsrsearch="
           + urllib.parse.quote(q))
    pages = get(api).get("query", {}).get("pages", {})
    n = 0
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        if not re.match(r"(?i)^(public domain|pd\b|pd-|cc0)", lic):
            continue
        if not ii.get("thumburl"):
            continue
        title = p["title"].replace("File:", "")
        artist = re.sub(r"<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip()
        save(tag, f"commons_{p['pageid']}", ii["thumburl"], {
            "source": "Wikimedia Commons", "title": title, "date": "", "credit": artist or "Wikimedia Commons",
            "license": lic, "page": ii.get("descriptionurl"), "image": ii.get("url")})
        n += 1
        if n >= mx:
            break


if __name__ == "__main__":
    src, q, tag = sys.argv[1], sys.argv[2], sys.argv[3]
    mx = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    {"met": met, "nasa": nasa, "commons": commons}[src](q, tag, mx)
