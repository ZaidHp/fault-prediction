from pydantic import BaseModel


class PredictionRequest(BaseModel):
    userId: int
    logSourceId: int
    log_keys: list[int]


class PredictionResponse(BaseModel):
    is_fault: bool
    anomaly_score: float
    confidence_score: float
    logs_causing_anomaly: list[int]
    status: str


class TrainingRequest(BaseModel):
    userId: int
    logSourceId: int
    min_logs_required: int = 2000


class TrainingResponse(BaseModel):
    userId: int
    logSourceId: int
    status: str
    modelPath: str
    logs_processed: int
