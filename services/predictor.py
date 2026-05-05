import numpy as np
import tensorflow as tf
import os

model_cache = {}


def load_user_model(model_path: str):
    if model_path not in model_cache:
        if not os.path.exists(model_path):
            raise ValueError(f"Trained model not found at {model_path}")
        model_cache[model_path] = tf.keras.models.load_model(model_path)
    return model_cache[model_path]


def predict_fault(model_path: str, log_sequence: list, incoming_log_key: int) -> tuple:
    model = load_user_model(model_path)

    full_sequence = log_sequence + [incoming_log_key]
    input_seq = np.array([full_sequence[-10:]])

    prediction = model.predict(input_seq, verbose=0)[0][0]

    THRESHOLD = 0.75
    is_fault = bool(prediction >= THRESHOLD)

    anomaly_score = float(prediction)

    confidence_score = float(abs(prediction - 0.5) * 2)

    return is_fault, anomaly_score, confidence_score


def predict_fault_batch(model_path: str, log_keys: list) -> dict:
    """
    Takes a large batch of logs (e.g., 100 logs), creates sliding windows of 10,
    and returns the highest probability of a crash found within that interval.
    """
    if len(log_keys) < 10:
        return {"is_fault": False, "max_probability": 0.0, "worst_window": []}

    model = load_user_model(model_path)

    WINDOW_SIZE = 10
    X_batch = []

    for i in range(len(log_keys) - WINDOW_SIZE + 1):
        window = log_keys[i : i + WINDOW_SIZE]
        X_batch.append(window)

    X_matrix = np.array(X_batch)

    predictions = model.predict(X_matrix, verbose=0)

    max_prob = float(np.max(predictions))
    worst_index = int(np.argmax(predictions))

    THRESHOLD = 0.75

    return {
        "is_fault": max_prob >= THRESHOLD,
        "max_probability": max_prob,
        "worst_window": X_batch[worst_index],
        "worst_index": worst_index,
    }
