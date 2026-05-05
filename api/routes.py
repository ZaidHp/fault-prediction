from config.database import Model, get_db
from fastapi import APIRouter, Depends, HTTPException
from schemas.log_schemas import (
    PredictionRequest,
    PredictionResponse,
    TrainingRequest,
    TrainingResponse,
)
from services.predictor import predict_fault_batch
from services.training_service import train_user_specific_model
from sqlalchemy.orm import Session

router = APIRouter()


@router.post("/predict", response_model=PredictionResponse)
def analyze_logs(request: PredictionRequest, db: Session = Depends(get_db)):
    print(
        f"Received prediction request for Log Source ID: {request.logSourceId} with {len(request.log_keys)} log keys."
    )
    user_rec = db.query(Model).filter(Model.logSourceId == request.logSourceId).first()

    if not user_rec or not user_rec.isTrained:
        raise HTTPException(
            status_code=404,
            detail="User model not found. Please run onboarding training first.",
        )

    if len(request.log_keys) < 10:
        return PredictionResponse(
            is_fault=False,
            anomaly_score=0.0,
            confidence_score=0.0,
            logs_causing_anomaly=[],
            status="Not enough logs to form a sequence.",
        )

    try:
        result = predict_fault_batch(user_rec.modelPath, request.log_keys)

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Batch prediction failed: {str(e)}"
        )

    print(f"Prediction result: {result}")

    return PredictionResponse(
        is_fault=result["is_fault"],
        anomaly_score=result["max_probability"],
        confidence_score=1.0,
        logs_causing_anomaly=result["worst_window"],
        status="CRITICAL: Fault Imminent" if result["is_fault"] else "System Healthy",
    )


@router.post("/train/onboard", response_model=TrainingResponse)
def onboard_user_model(request: TrainingRequest, db: Session = Depends(get_db)):
    print(request)
    try:
        return train_user_specific_model(db, request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
