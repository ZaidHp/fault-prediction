import datetime
import os

import numpy as np
import tensorflow as tf
from config.database import Model
from schemas.log_schemas import TrainingRequest, TrainingResponse
from sqlalchemy.orm import Session

from services.database_service import fetch_logs_for_source

MODEL_DIR = "ml_models/user_models/"
os.makedirs(MODEL_DIR, exist_ok=True)


def train_user_specific_model(db: Session, req: TrainingRequest) -> TrainingResponse:
    try:
        log_keys, _, log_levels = fetch_logs_for_source(req.logSourceId, limit=5000)
    except Exception as e:
        raise Exception(f"Database fetch failed: {str(e)}")

    if len(log_keys) < req.min_logs_required:
        raise ValueError(
            f"Insufficient logs: Found {len(log_keys)}, need {req.min_logs_required}"
        )

    WINDOW_SIZE = 10
    HORIZON = 5
    X, y = [], []
    fault_count = 0

    CRITICAL_LEVELS = {"ERROR", "FATAL", "PANIC"}

    for i in range(len(log_keys) - WINDOW_SIZE - HORIZON):
        current_window = log_keys[i : i + WINDOW_SIZE]
        future_levels = log_levels[i + WINDOW_SIZE : i + WINDOW_SIZE + HORIZON]

        if any(level in CRITICAL_LEVELS for level in future_levels):
            label = 1
            fault_count += 1
        else:
            label = 0

        X.append(current_window)
        y.append(label)

    X, y = np.array(X), np.array(y)

    total = len(y)
    if fault_count > 0:
        weight_0 = (1 / (total - fault_count)) * (total / 2.0)
        weight_1 = (1 / fault_count) * (total / 2.0)
        class_weight = {0: weight_0, 1: weight_1}
    else:
        raise ValueError(
            "No ERROR, FATAL, or PANIC logs found in historical data. Cannot train a predictive model yet."
        )

    vocab_size = 1000

    try:
        model = tf.keras.models.Sequential(
            [
                tf.keras.layers.Embedding(input_dim=vocab_size, output_dim=32),
                tf.keras.layers.LSTM(64),
                tf.keras.layers.Dense(32, activation="relu"),
                tf.keras.layers.Dense(1, activation="sigmoid"),
            ]
        )

        model.compile(
            optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"]
        )
        model.fit(X, y, epochs=30, batch_size=32, class_weight=class_weight, verbose=0)

        model_filename = f"source_{req.logSourceId}_lstm.keras"

        model_path = os.path.join(MODEL_DIR, model_filename)
        model.save(model_path)
    except Exception as e:
        raise Exception(f"Machine Learning failure: {str(e)}")

    try:
        user_rec = db.query(Model).filter(Model.logSourceId == req.logSourceId).first()
        if not user_rec:
            user_rec = Model(userId=req.userId, logSourceId=req.logSourceId)
            db.add(user_rec)

        user_rec.modelPath = model_path
        user_rec.isTrained = True
        user_rec.lastTrained = datetime.datetime.utcnow()
        db.commit()

    except Exception as e:
        db.rollback()
        raise Exception(f"SwiftOps DB update failed: {str(e)}")

    return TrainingResponse(
        userId=req.userId,
        logSourceId=req.logSourceId,
        status="success",
        modelPath=model_path,
        logs_processed=len(log_keys),
    )
