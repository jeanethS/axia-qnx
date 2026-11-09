from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2


def extract_frames(path, blur_threshold=100):
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError(f"Cannot open video: {path}")
    try:
        fps = capture.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            raise ValueError("Video has no frame rate")
        index = 0
        second = 0
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if index == round(second * fps):
                second += 1
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                if cv2.Laplacian(gray, cv2.CV_64F).var() >= blur_threshold:
                    yield frame
            index += 1
    finally:
        capture.release()


def inspect_video(path, inspector, blur_threshold=100):
    counts = Counter()
    total = 0
    with TemporaryDirectory() as directory:
        for frame in extract_frames(path, blur_threshold):
            image_path = Path(directory) / f"frame-{total}.jpg"
            if not cv2.imwrite(str(image_path), frame):
                raise OSError(f"Cannot write frame: {image_path}")
            result = inspector.inspect(str(image_path))
            findings = result["findings"] if isinstance(result, dict) else result.findings
            counts.update({item["damage"] if isinstance(item, dict) else item.damage for item in findings})
            total += 1
    return {damage: count / total for damage, count in counts.items()}
