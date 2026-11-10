"""Mide la profundidad de una abolladura en un escaneo LiDAR (GLB) de un panel del auto.

Extra de demo, sin eval: no hay dataset público de daños escaneados con LiDAR y etiquetados. No llama al modelo.
Asume un panel casi plano: ajusta un plano por mínimos cuadrados y mide cuánto se hunde la superficie respecto a él.
Un panel curvo (cofre, salpicadera) necesita otro ajuste y aquí daría una profundidad inflada. Las coordenadas del
GLB se leen en metros y sin aplicar las transformaciones de los nodos.

Uso: uv run python demo/depth/dent_depth.py escaneo.glb [--threshold-mm 10] [--noise-mm 3]
Imprime el resultado en JSON y una línea lista para pegar al dictamen.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

import cv2
import numpy as np

THRESHOLD_MM = 10.0  # debajo de esto no se afirma abolladura: es el orden del ruido del LiDAR del teléfono
NOISE_MM = 3.0       # desviación a partir de la cual un punto cuenta para el área


def _fit_plane(points):
    center = points.mean(axis=0)
    normal = np.linalg.svd(points - center, full_matrices=False)[2][-1]
    return center, normal


def measure(vertices, threshold_mm=THRESHOLD_MM, noise_mm=NOISE_MM):
    points = np.asarray(vertices, dtype=float).reshape(-1, 3)
    if len(points) < 3:
        raise ValueError("el escaneo necesita al menos 3 vértices")
    # Segundo ajuste solo con los puntos cercanos al primer plano, para que la abolladura no lo jale.
    center, normal = _fit_plane(points)
    near = np.abs((points - center) @ normal) * 1000 <= noise_mm
    if near.sum() >= 3:
        center, normal = _fit_plane(points[near])
    signed_mm = (points - center) @ normal * 1000
    # El lado hundido es el de la desviación más grande; el signo de la normal es arbitrario.
    if abs(signed_mm.min()) > abs(signed_mm.max()):
        signed_mm = -signed_mm
    depth_mm = float(max(signed_mm.max(), 0.0))
    # Área: fracción de puntos hundidos más que el ruido por el área del panel sobre su plano.
    u = np.cross(normal, [1.0, 0.0, 0.0] if abs(normal[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    flat = (points - center) @ np.column_stack([u, v])
    # Contorno convexo y no caja alineada a u, v: la caja crece si el panel llega girado e infla el área.
    panel_cm2 = float(cv2.contourArea(cv2.convexHull(flat.astype(np.float32)))) * 1e4
    sunk = signed_mm > noise_mm
    area_cm2 = float(sunk.mean() * panel_cm2) if depth_mm > noise_mm else 0.0
    return {"depth_mm": round(depth_mm, 1), "area_cm2": round(area_cm2, 1), "is_dent": bool(depth_mm > threshold_mm),
            "threshold_mm": threshold_mm, "noise_mm": noise_mm, "vertices": int(len(points))}


def read_glb_vertices(path):
    data = Path(path).read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError(f"{path} no es un archivo GLB")
    offset, chunks = 12, {}
    while offset + 8 <= len(data):
        length, kind = struct.unpack_from("<I4s", data, offset)
        chunks[kind] = data[offset + 8: offset + 8 + length]
        offset += 8 + length
    gltf = json.loads(chunks[b"JSON"])
    if "KHR_draco_mesh_compression" in gltf.get("extensionsUsed", []):
        raise ValueError("el GLB viene con compresión Draco: reexpórtalo sin compresión")
    binary = chunks.get(b"BIN\0", b"")
    vertices = []
    for mesh in gltf.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            accessor = gltf["accessors"][primitive["attributes"]["POSITION"]]
            if accessor["componentType"] != 5126 or accessor["type"] != "VEC3":
                raise ValueError("POSITION no es VEC3 de float32")
            view = gltf["bufferViews"][accessor["bufferView"]]
            start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
            stride = view.get("byteStride", 12)
            raw = np.frombuffer(binary, dtype=np.uint8, count=(accessor["count"] - 1) * stride + 12, offset=start)
            index = (np.arange(accessor["count"])[:, None] * stride + np.arange(12)).ravel()
            vertices.append(raw[index].view("<f4").reshape(-1, 3))
    if not vertices:
        raise ValueError(f"{path} no trae mallas con POSITION")
    return np.concatenate(vertices)


def summary_line(result):
    line = f"desviación de {result['depth_mm']:.0f} mm, {result['area_cm2']:.0f} cm2"
    return line if result["is_dent"] else f"{line}: debajo del umbral de {result['threshold_mm']:.0f} mm, no se afirma abolladura"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("glb")
    parser.add_argument("--threshold-mm", type=float, default=THRESHOLD_MM)
    parser.add_argument("--noise-mm", type=float, default=NOISE_MM)
    args = parser.parse_args()
    try:
        result = measure(read_glb_vertices(args.glb), args.threshold_mm, args.noise_mm)
    except ValueError as exc:
        sys.exit(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(summary_line(result))


if __name__ == "__main__":
    main()
