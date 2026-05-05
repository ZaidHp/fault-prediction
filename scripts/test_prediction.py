import requests
import json
import re
import hashlib

URL = "http://127.0.0.1:8000/api/v1/predict"


def generate_log_key(log_message: str) -> int:
    template = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "<IP>", log_message)
    template = re.sub(r"\d+", "<NUM>", template)
    hash_hex = hashlib.md5(template.encode("utf-8")).hexdigest()
    return int(hash_hex, 16) % 1000


MSG_NORMAL = "User 123 authenticated successfully"
KEY_NORMAL = generate_log_key(MSG_NORMAL)

MSG_WARN = "Connection pool approaching exhaustion (95%)"
KEY_WARN = generate_log_key(MSG_WARN)


def print_response(response, num_logs):
    if response.status_code != 200:
        print(f"  API Error {response.status_code}: {response.text}\n")
        return

    try:
        data = response.json()
        probability = data.get("anomaly_score", 0) * 100

        print(
            f"  Scanned {num_logs} logs (Processed {num_logs - 9} overlapping windows)."
        )
        print(f"  Status: {data.get('status')}")
        print(f"  Peak Probability of Crash Found: {probability:.2f}%")

        if data.get("is_fault"):
            print(
                f"   Worst 10-Log Sequence Found: {data.get('logs_causing_anomaly')}\n"
            )
        else:
            print("  Entire interval is healthy.\n")

    except json.JSONDecodeError:
        print(f"  Failed to parse JSON. Raw response: {response.text}")


def run_prediction_tests():
    print("🚀 --- SwiftOps ML Engine Test (Batch Processing) --- 🚀\n")

    print("[Test 1] Simulating a 100-log interval (All Healthy)...")
    healthy_sequence = [KEY_NORMAL] * 100

    payload_normal = {
        "user_id": "test_user_001",
        "logSource_id": 1,
        "log_keys": healthy_sequence,
    }

    res_normal = requests.post(URL, json=payload_normal)
    print_response(res_normal, len(healthy_sequence))

    print("[Test 2] Simulating a 100-log interval (Hidden fault in the middle)...")
    failing_sequence = ([KEY_NORMAL] * 45) + ([KEY_WARN] * 10) + ([KEY_NORMAL] * 45)

    payload_abnormal = {
        "user_id": "test_user_001",
        "logSource_id": 1,
        "log_keys": failing_sequence,
    }

    res_abnormal = requests.post(URL, json=payload_abnormal)
    print_response(res_abnormal, len(failing_sequence))


if __name__ == "__main__":
    run_prediction_tests()
