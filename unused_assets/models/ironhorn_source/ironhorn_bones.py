"""Ironhorn's skeleton: trike_bones.glb with the sheaths of its horns painted as iron.
args: trike_bones.glb out.glb    Needs only numpy. The shapes are left exactly as they are."""
import json, struct, sys
import numpy as np

raw = bytearray(open(sys.argv[1], "rb").read())
n = struct.unpack_from("<I", raw, 12)[0]
doc, start = json.loads(raw[20:20 + n]), 20 + n + 8
TYPES = {5121: np.uint8, 5123: np.uint16, 5126: np.float32}


def view(i):
    a = doc["accessors"][i]
    b = doc["bufferViews"][a["bufferView"]]
    kind, wide = TYPES[a["componentType"]], {"VEC3": 3, "VEC4": 4}[a["type"]]
    size = np.dtype(kind).itemsize
    return np.ndarray((a["count"], wide), kind, raw, start + b.get("byteOffset", 0) + a.get("byteOffset", 0), (b.get("byteStride", size * wide), size))


def linear(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


BANDS = [(.86, "#aab6cc"), (.60, "#f4f7fc"), (.25, "#c3ccdd"), (-.15, "#8391ac"), (-.62, "#4c566e"), (-2, "#6f7b95")]
for mesh in doc["meshes"]:
    for part in mesh["primitives"]:
        at = part["attributes"]
        if "COLOR_0" not in at:
            continue
        col, up, pos = view(at["COLOR_0"]), view(at["NORMAL"])[:, 1], view(at["POSITION"])
        top = {np.uint8: 255, np.uint16: 65535, np.float32: 1}[col.dtype.type]
        c = col[:, :3] / top
        horn = (c[:, 2] < c[:, 0] * .30) & (c[:, 0] > .08)
        print(mesh["name"], doc["materials"][part["material"]]["name"], len(c), "horn", horn.sum(), pos[horn].min(0) if horn.any() else "", pos[horn].max(0) if horn.any() else "", np.median(c, 0))
        for low, paint in reversed(BANDS):
            pick = horn & (up > low)
            col[pick, :3] = (linear(paint) * top).astype(col.dtype)
open(sys.argv[2], "wb").write(raw)
