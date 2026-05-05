import os
import re
import random
import hashlib
import pandas as pd
from sqlalchemy import create_engine

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/swiftops"
)
LOG_SOURCE_ID = 4
TOTAL_LOGS_TO_GENERATE = 3000
FAULT_INJECTION_RATE = 0.05


def generate_log_key(log_message: str) -> int:
    template = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "<IP>", log_message)
    template = re.sub(r"\d+", "<NUM>", template)
    hash_hex = hashlib.md5(template.encode("utf-8")).hexdigest()
    return int(hash_hex, 16) % 1000


NORMAL_LOGS = [
    ("INFO", "Received GET request for /api/users"),
    ("INFO", "Acquired connection from pool"),
    ("INFO", "Query executed successfully in {ms}ms"),
    ("INFO", "Returned HTTP 200 OK"),
    ("DEBUG", "Cache hit for user session {id}"),
    ("INFO", "User {id} authenticated successfully"),
]

FAULT_SEQUENCE = [
    ("WARN", "Memory utilization exceeded 85% threshold"),
    ("WARN", "Connection pool approaching exhaustion (95%)"),
    ("WARN", "Query execution delayed: {ms}ms"),
    ("ERROR", "FATAL: Connection timed out. Database unresponsive."),
    ("ERROR", "FATAL: HTTP 500 Internal Server Error - Service Unavailable"),
]


def generate_mock_logs():
    print(f"Generating {TOTAL_LOGS_TO_GENERATE} simulated logs...")
    data = []

    for i in range(TOTAL_LOGS_TO_GENERATE):
        if random.random() < FAULT_INJECTION_RATE and i < TOTAL_LOGS_TO_GENERATE - len(
            FAULT_SEQUENCE
        ):
            for level, msg in FAULT_SEQUENCE:
                msg = (
                    msg.format(ms=random.randint(5000, 9000)) if "{ms}" in msg else msg
                )
                log_key = generate_log_key(msg)
                data.append(
                    {
                        "content": msg,
                        "level": level,
                        "logSource_id": LOG_SOURCE_ID,
                        "log_key": log_key,
                    }
                )
            # Skip ahead since we just added multiple logs
            i += len(FAULT_SEQUENCE) - 1
        else:
            # Normal log
            level, msg = random.choice(NORMAL_LOGS)
            msg = (
                msg.format(ms=random.randint(2, 20), id=random.randint(100, 999))
                if "{" in msg
                else msg
            )
            log_key = generate_log_key(msg)
            data.append(
                {
                    "content": msg,
                    "level": level,
                    "logSource_id": LOG_SOURCE_ID,
                    "log_key": log_key,
                }
            )

    return pd.DataFrame(data)


def seed_database():
    df = generate_mock_logs()

    print(f"Connecting to database and injecting {len(df)} logs...")
    engine = create_engine(DATABASE_URL)

    try:
        df.to_sql("log", engine, if_exists="append", index=False)
        print("Database seeded successfully!")

        error_count = len(df[df["level"] == "ERROR"])
        print(f"Total Logs: {len(df)} | Simulated Errors: {error_count}")

    except Exception as e:
        print(f"Failed to insert data: {e}")


if __name__ == "__main__":
    seed_database()
