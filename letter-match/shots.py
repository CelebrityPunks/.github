"""Shot list for "STAY WILD, OLD SOUL": two public-domain images per letter.

Each shot: (letter, candidate key, rotation_degrees, box)
  rotation  turns the image so the shape reads as the letter (no mirroring; nothing else altered)
  box       None = auto-detect the object on its plain museum backdrop;
            or (x0, y0, x1, y1) in 0..1 image coordinates around the letter-shaped part
"""

MESSAGE = "STAY WILD, OLD SOUL"

SHOTS = [
    ("S", "nasa_PIA18204", 0, (0.18, 0.05, 0.92, 0.95)),
    ("S", "met_444754", 0, (0.30, 0.10, 0.62, 0.62)),
    ("T", "met_469929", 0, (0.07, 0.05, 0.50, 0.98)),
    ("T", "met_35893", 0, None),
    ("A", "met_441357", 0, (0.0, 0.0, 1.0, 1.0)),
    ("A", "met_343440", 0, (0.18, 0.02, 0.82, 0.80)),
    ("Y", "met_324791", -90, None),
    ("Y", "met_323050", -90, None),
    (" ", None, 0, None),
    ("W", "met_10025", 0, None),
    ("W", "met_199389", 0, (0.0, 0.0, 1.0, 0.70)),
    ("I", "nasa_6872176", 0, (0.44, 0.28, 0.60, 0.80)),
    ("I", "met_565085", 0, None),
    ("L", "met_156206", 0, None),
    ("L", "met_156195", 0, (0.48, 0.0, 1.0, 1.0)),
    ("D", "nasa_GSFC_20171208_Archive_e001863", 0, (0.0, 0.0, 1.0, 1.0)),
    (",", None, 0, None),
    ("O", "met_253623", 0, None),
    ("O", "nasa_KSC-20170809-PH_KLS02_0009", 0, (0.30, 0.15, 0.70, 0.85)),
    ("L", "met_158242", 0, (0.48, 0.0, 1.0, 1.0)),
    ("L", "met_157893", 0, (0.45, 0.0, 1.0, 1.0)),
    ("D", "nasa_GSFC_20171208_Archive_e000866", 0, (0.0, 0.0, 1.0, 1.0)),
    (" ", None, 0, None),
    ("S", "met_5368", 0, (0.62, 0.22, 0.95, 0.68)),
    ("O", "met_244284", 0, None),
    ("O", "met_468287", 0, None),
    ("U", "met_464904", 180, None),
    ("U", "met_466359", 180, None),
    ("L", "met_115798", 0, None),
]

# Shown as photographed (feathered rectangle): scenes, paintings and drawings, where the
# letter is part of a picture rather than an object on a plain backdrop.
AS_PHOTO = {"nasa_PIA18204", "met_441357", "met_343440", "nasa_6872176"}
