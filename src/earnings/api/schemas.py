"""Response shapes. The OpenAPI specification is generated from these and the routes (API-01)."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel


class Feature(BaseModel):
    feature: str
    value: float | None
    shap: float
    direction: str


class PredictionItem(BaseModel):
    prediction_id: int
    prediction_point: str  # T0 or T1
    label: str  # "pre-call forecast" or "post-call nowcast" (decision C-17)
    predicted_class: str
    probabilities: dict[str, float]
    confidence: float
    top_features: list[Feature]
    input_as_of: dict[str, Any]
    model_version: str
    created_at: datetime


class EvidenceBase(BaseModel):
    """Product FR-21: from the ModelVersion record of the model that made the prediction."""

    training_window_from: date
    training_window_to: date
    test_window_from: date
    test_window_to: date
    training_events: int
    last_retrained: datetime


class EventInfo(BaseModel):
    event_id: int
    period_end: date | None
    announcement_date: date


class PredictionData(BaseModel):
    ticker: str
    company: str
    event: EventInfo
    predictions: list[PredictionItem]
    evidence_base: EvidenceBase


class PredictionResponse(BaseModel):
    data: PredictionData
    warnings: list[str]
    model_version: str | None


class HistoryRow(BaseModel):
    event_id: int
    announcement_date: date
    predicted_at: datetime
    predicted_class: str
    confidence: float
    realised_outcome: str  # miss, in-line, beat, or "Pending"
    model_version: str


class HistoryResponse(BaseModel):
    data: list[HistoryRow]
    warnings: list[str]
    model_version: str | None
    page: int
    page_size: int
    total: int
    next: str | None


class UniverseRow(BaseModel):
    ticker: str
    name: str


class UniverseResponse(BaseModel):
    data: list[UniverseRow]
    warnings: list[str]
    model_version: str | None


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str
    part: str | None = None


class ReportRow(BaseModel):
    """One stored row of the evaluation report; `report_id` links the number to it (MD-21)."""

    report_id: int
    model_version: str
    prediction_point: str
    metric: str
    value: float
    low: float | None
    high: float | None
    label_route: str
    created_at: datetime


class EvaluationData(BaseModel):
    model: str
    available: bool
    rows: list[ReportRow]
    context: list[ReportRow]


class EvaluationResponse(BaseModel):
    data: EvaluationData
    warnings: list[str]
    model_version: str | None
