"""Small .glb reader: returns every mesh node with its group path and world-space triangles (Z up, metres)."""
import json, pathlib, struct
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load(path=ROOT / "phantom.glb"):
    b = pathlib.Path(path).read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + n]); data = b[28 + n:]

    def acc(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; t = np.dtype(CT[a["componentType"]]); c = NC[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", 0) or t.itemsize * c
        return np.lib.stride_tricks.as_strided(np.frombuffer(data, t, offset=o, count=(st * (a["count"] - 1)) // t.itemsize + c),
                                               (a["count"], c), (st, t.itemsize)).copy()
    out = {}

    def mat(nd):
        if "matrix" in nd: return np.array(nd["matrix"]).reshape(4, 4).T
        M = np.eye(4); x, y, z, w = nd.get("rotation", (0, 0, 0, 1))
        R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        M[:3, :3] = R * np.array(nd.get("scale", (1, 1, 1))); M[:3, 3] = nd.get("translation", (0, 0, 0)); return M

    def walk(i, M, path):
        nd = g["nodes"][i]; M = M @ mat(nd); name = nd.get("name", "")
        if "mesh" in nd:
            T = []; mats = []
            for p in g["meshes"][nd["mesh"]]["primitives"]:
                P = acc(p["attributes"]["POSITION"]).astype(float); I = acc(p["indices"]).ravel().astype(int).reshape(-1, 3)
                P = P @ M[:3, :3].T + M[:3, 3]; P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)   # glTF Y up -> Z up
                if np.linalg.det(M[:3, :3]) < 0: I = I[:, ::-1]
                T.append(P[I]); mats.append(g["materials"][p["material"]]["name"] if "material" in p else None)
            out[name] = dict(tri=np.concatenate(T), group=path[-1] if path else "", mats=mats)
        for c in nd.get("children", []): walk(c, M, path + [name])
    for r in g["scenes"][g.get("scene", 0)]["nodes"]: walk(r, np.eye(4), [])
    return out


def volume(t): return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6)
