import json
from pathlib import Path

from core.schemas import InspectionResult


class FakeVisionClient:
    def __init__(self, fixture: str | Path):
        self.fixture = Path(fixture)

    def inspect(self, image_id: str) -> InspectionResult:
        result = InspectionResult.model_validate(json.loads(self.fixture.read_text()))
        return result.model_copy(update={"image_id": image_id})
