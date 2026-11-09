import cv2
import numpy as np

from inspector.video import extract_frames, inspect_video


def video(tmp_path, frames):
    path = tmp_path / "sample.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 4, (64, 64))
    assert writer.isOpened()
    for frame in frames:
        writer.write(frame)
    writer.release()
    return path


def textured():
    grid = (np.indices((64, 64)).sum(axis=0) % 2 * 255).astype(np.uint8)
    return cv2.cvtColor(grid, cv2.COLOR_GRAY2BGR)


def test_extracts_one_frame_per_second(tmp_path):
    path = video(tmp_path, [textured()] * 12)
    assert len(list(extract_frames(path, blur_threshold=0))) == 3


def test_drops_blurry_frames(tmp_path):
    path = video(tmp_path, [textured()] * 4 + [np.zeros((64, 64, 3), np.uint8)] * 4)
    assert len(list(extract_frames(path, blur_threshold=10))) == 1


def test_reports_consistency_across_frames(tmp_path):
    path = video(tmp_path, [textured()] * 12)

    class Inspector:
        def __init__(self):
            self.calls = []

        def inspect(self, image_path):
            self.calls.append(image_path)
            return {"findings": [{"damage": "Dent"}] if len(self.calls) != 2 else []}

    inspector = Inspector()
    result = inspect_video(path, inspector, blur_threshold=0)
    assert len(inspector.calls) == 3
    assert result["Dent"] == 2 / 3
