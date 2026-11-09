from typing import Literal

from pydantic import BaseModel, Field

from core.taxonomy import PARTS, DAMAGES


class Finding(BaseModel):
    part: Literal[*PARTS]
    damage: Literal[*DAMAGES]
    confidence: float = Field(ge=0, le=1)
    price_mxn: float = Field(ge=0)
    price_source: Literal["tabla", "propuesto"]


class InspectionResult(BaseModel):
    image_id: str
    findings: list[Finding]
    discount_mxn: float = Field(ge=0)


class Lesson(BaseModel):
    id: str
    when: str
    then: str
    evidence: list[str] = Field(min_length=1)
    round: int
    kind: Literal["detect", "price"]


class RunLine(BaseModel):
    run_id: str
    task_id: str
    split: Literal["dev", "test"]
    version: str
    ablation: str | None
    seed: int
    macro_f1: float = Field(ge=0, le=1)
    success: bool
    price_mae_mxn: float | None
    tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0)
    duration_s: float = Field(ge=0)
    human_intervention: str | None
    expected: list[Literal[*DAMAGES]] | None = None
    predicted: list[Literal[*DAMAGES]] | None = None
    discount_mxn: float | None = Field(default=None, ge=0)
    image_path: str | None = None
