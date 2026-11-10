"""Genera public/assets/panel-prueba.glb: un panel sintético de 50 x 50 cm con una abolladura de 15 mm.

No es un escaneo real. Sirve para probar el visor y la medición sin tener un GLB de LiDAR a la mano.
Uso: uv run python demo/depth/make_sample.py
"""
import json
import struct
from pathlib import Path

import numpy as np

N = 60
OUT = Path(__file__).resolve().parents[2] / "public" / "assets" / "panel-prueba.glb"


def main():
    xs, ys = np.meshgrid(np.linspace(0, 0.5, N), np.linspace(0, 0.5, N))
    z = -0.015 * np.exp(-((xs - 0.25) ** 2 + (ys - 0.25) ** 2) / (2 * 0.04 ** 2))
    vertices = np.column_stack([xs.ravel(), ys.ravel(), z.ravel()]).astype("<f4")
    i = np.arange(N * N).reshape(N, N)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()
    indices = np.column_stack([a, b, c, b, d, c]).ravel().astype("<u4")
    vbytes, ibytes = vertices.tobytes(), indices.tobytes()
    gltf = {
        "asset": {"version": "2.0", "generator": "demo/depth/make_sample.py (sintético)"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1, "material": 0}]}],
        "materials": [{"pbrMetallicRoughness": {"baseColorFactor": [0.55, 0.6, 0.68, 1], "metallicFactor": 0.6,
                                                "roughnessFactor": 0.35}, "doubleSided": True}],
        "buffers": [{"byteLength": len(vbytes) + len(ibytes)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(vbytes), "target": 34962},
                        {"buffer": 0, "byteOffset": len(vbytes), "byteLength": len(ibytes), "target": 34963}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(vertices), "type": "VEC3",
                       "min": vertices.min(axis=0).tolist(), "max": vertices.max(axis=0).tolist()},
                      {"bufferView": 1, "componentType": 5125, "count": len(indices), "type": "SCALAR"}],
    }
    body = json.dumps(gltf).encode()
    body += b" " * (-len(body) % 4)
    data = vbytes + ibytes
    total = 12 + 8 + len(body) + 8 + len(data)
    OUT.write_bytes(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(body), b"JSON") + body
                    + struct.pack("<I4s", len(data), b"BIN\0") + data)
    print(OUT, total, "bytes")


if __name__ == "__main__":
    main()
