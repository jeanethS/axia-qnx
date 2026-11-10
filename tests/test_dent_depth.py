import importlib.util
import json
import struct
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("dent_depth", ROOT / "demo" / "depth" / "dent_depth.py")
dent_depth = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dent_depth)


def panel(depth_mm=0.0, sigma_m=0.04, noise_mm=0.0, tilt=0.2, seed=0):
    """Panel de 50 x 50 cm en metros, inclinado, con una abolladura gaussiana hacia -z."""
    xs, ys = np.meshgrid(np.linspace(0, 0.5, 80), np.linspace(0, 0.5, 80))
    z = -depth_mm / 1000 * np.exp(-((xs - 0.25) ** 2 + (ys - 0.25) ** 2) / (2 * sigma_m ** 2))
    z = z + np.random.default_rng(seed).normal(0, noise_mm / 1000, xs.shape) + tilt * xs
    return np.column_stack([xs.ravel(), ys.ravel(), z.ravel()])


def write_glb(path, vertices, extensions_used=None):
    data = np.asarray(vertices, dtype="<f4").tobytes()
    gltf = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": len(data)}],
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(data)}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(vertices), "type": "VEC3"}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]}
    if extensions_used:
        gltf["extensionsUsed"] = extensions_used
    body = json.dumps(gltf).encode()
    body += b" " * (-len(body) % 4)
    data += b"\0" * (-len(data) % 4)
    total = 12 + 8 + len(body) + 8 + len(data)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(body), b"JSON") + body
                     + struct.pack("<I4s", len(data), b"BIN\0") + data)
    return path


def test_measures_depth_of_synthetic_dent(tmp_path):
    result = dent_depth.measure(panel(depth_mm=15))
    assert result["depth_mm"] == pytest.approx(15, abs=1.5)
    assert result["is_dent"] is True
    assert result["area_cm2"] == pytest.approx(162, rel=0.3)  # zona con más de 3 mm: pi * (7.2 cm)^2

    from_file = dent_depth.measure(dent_depth.read_glb_vertices(write_glb(tmp_path / "scan.glb", panel(depth_mm=15))))
    assert from_file["depth_mm"] == pytest.approx(result["depth_mm"], abs=0.1)
    line = dent_depth.summary_line(from_file)
    assert line == f"desviación de {from_file['depth_mm']:.0f} mm, {from_file['area_cm2']:.0f} cm2"
    assert "no se afirma abolladura" in dent_depth.summary_line(dent_depth.measure(panel(depth_mm=6)))


def test_flat_panel_is_not_a_dent():
    result = dent_depth.measure(panel(depth_mm=0))
    assert result["depth_mm"] < 0.5 and result["area_cm2"] == 0 and result["is_dent"] is False


def test_noise_below_threshold_is_not_a_dent():
    result = dent_depth.measure(panel(depth_mm=0, noise_mm=2))
    assert result["is_dent"] is False and result["depth_mm"] < 10
    small = dent_depth.measure(panel(depth_mm=6))
    assert small["is_dent"] is False and small["depth_mm"] == pytest.approx(6, abs=1)


def test_rejects_draco_compressed_glb(tmp_path):
    path = write_glb(tmp_path / "draco.glb", panel(), extensions_used=["KHR_draco_mesh_compression"])
    with pytest.raises(ValueError, match="sin compresión"):
        dent_depth.read_glb_vertices(path)
    (tmp_path / "bad.glb").write_bytes(b"no es glb")
    with pytest.raises(ValueError):
        dent_depth.read_glb_vertices(tmp_path / "bad.glb")


def test_area_does_not_depend_on_panel_rotation():
    points = panel(depth_mm=15)
    expected = dent_depth.measure(points)["area_cm2"]
    for degrees in (20, 45):
        angle = np.radians(degrees)
        spin = np.array([[np.cos(angle), -np.sin(angle), 0], [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
        assert dent_depth.measure(points @ spin.T)["area_cm2"] == pytest.approx(expected, rel=0.05)
