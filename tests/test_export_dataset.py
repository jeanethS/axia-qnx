import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "finetune"))
from export_dataset import DAMAGES, export


class ExportDatasetTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "damages"
        (self.root / "File1" / "ann").mkdir(parents=True)
        (self.root / "meta.json").write_text(json.dumps({"classes": [{"title": c} for c in DAMAGES]}))
        for i in range(40):
            ann = {"objects": [{"classTitle": DAMAGES[i % 8]}, {"classTitle": "Dent"}]}
            (self.root / "File1" / "ann" / f"img{i}.jpg.json").write_text(json.dumps(ann))

    def rows(self, name):
        return [json.loads(line) for line in (self.base / "out" / name).read_text().splitlines()]

    def test_only_dev_images_are_exported(self):
        export(self.root, self.base / "split.json", self.base / "out", write_split=True)
        split = json.loads((self.base / "split.json").read_text())
        exported = {r["task_id"] for r in self.rows("train.jsonl") + self.rows("dev.jsonl")}
        self.assertEqual(exported, set(split["dev"]))
        self.assertFalse(exported & set(split["test"]))
        self.assertTrue(split["test"])

    def test_answer_matches_labels(self):
        export(self.root, self.base / "split.json", self.base / "out", write_split=True)
        row = self.rows("train.jsonl")[0]
        answer = json.loads(row["messages"][-1]["content"][0]["text"])
        self.assertEqual(answer["danos"], row["labels"])
        self.assertEqual(row["image"], f"File1/img/{row['task_id']}")

    def test_existing_split_is_respected(self):
        (self.base / "split.json").write_text(json.dumps({"dev": ["img1.jpg"], "test": ["img2.jpg"]}))
        counts = export(self.root, self.base / "split.json", self.base / "out")
        self.assertEqual(sum(counts.values()), 1)

    def test_requires_split_unless_asked(self):
        with self.assertRaises(SystemExit):
            export(self.root, self.base / "split.json", self.base / "out")

    def test_rejects_parts_folder(self):
        (self.root / "meta.json").write_text(json.dumps({"classes": [{"title": "Hood"}]}))
        with self.assertRaises(SystemExit):
            export(self.root, self.base / "split.json", self.base / "out", write_split=True)

    def test_rejects_overlapping_split(self):
        (self.base / "split.json").write_text(json.dumps({"dev": ["img1.jpg"], "test": ["img1.jpg"]}))
        with self.assertRaises(SystemExit):
            export(self.root, self.base / "split.json", self.base / "out")


if __name__ == "__main__":
    unittest.main()
