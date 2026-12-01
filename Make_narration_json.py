import json

items = [
    ("narr_03.mp3", 2,  6.0),
    ("narr_04.mp3", 3,  7.5),
    ("narr_05.mp3", 4,  7.0),
    ("narr_06.mp3", 5,  6.5),
    ("narr_07.mp3", 6,  6.0),
    ("narr_08.mp3", 7,  0.5),
    ("narr_09.mp3", 8,  8.0),
    ("narr_11.mp3", 10, 7.5),
    ("narr_B1.mp3", 11, 0.3),
    ("narr_B2.mp3", 12, 0.3),
    ("narr_B3.mp3", 13, 0.3),
    ("narr_B4.mp3", 14, 0.3),
    ("narr_B5.mp3", 15, 7.0),
    ("narr_B6.mp3", 16, 7.0),
    ("narr_B7.mp3", 17, 7.0),
    ("narr_B8.mp3", 18, 4.8),
    ("narr_10.mp3", 19, 8.0),
]

data = [{"file": f, "clip": c, "offset": o} for f, c, o in items]

with open("narration.json", "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2)

print("narration.json written with", len(data), "entries")