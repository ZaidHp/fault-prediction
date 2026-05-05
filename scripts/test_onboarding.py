import requests
import json

URL = "http://127.0.0.1:8000/api/v1/train/onboard"

payload = {"user_id": "3", "logSource_id": 4, "min_logs_required": 3000}


def test_model_training():
    print(
        f"🚀 Sending training request for User: '{payload['user_id']}' | Log Source: {payload['logSource_id']}..."
    )

    try:
        response = requests.post(URL, json=payload, timeout=120)

        if response.status_code == 200:
            print("\n Training Complete! Model compiled and saved successfully.")
            print("Response Details:")
            print(json.dumps(response.json(), indent=4))
        else:
            print(f"\nFailed with status code: {response.status_code}")
            try:
                print(json.dumps(response.json(), indent=4))
            except json.JSONDecodeError:
                print(response.text)

    except requests.exceptions.ConnectionError:
        print(
            "\n Error: Could not connect to the FastAPI server. Is Uvicorn running on port 8000?"
        )
    except requests.exceptions.Timeout:
        print(
            "\n Error: The request timed out. The model might still be training in the background."
        )


if __name__ == "__main__":
    test_model_training()
