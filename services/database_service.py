from config.database import DATABASE_URL
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def fetch_logs_for_source(logSourceId: int, limit: int = 10):
    """Fetches log keys, raw text, and severity levels for supervised ML."""
    db = SessionLocal()
    try:
        query = text(
            'SELECT log_key, content, level FROM "log" WHERE "logSource_id" = :source_id ORDER BY id DESC LIMIT :limit'
        )
        result = db.execute(
            query, {"source_id": logSourceId, "limit": limit}
        ).fetchall()

        reversed_result = result[::-1]

        log_keys = [row[0] for row in reversed_result]
        log_texts = [row[1] for row in reversed_result]
        log_levels = [row[2] for row in reversed_result]

        return log_keys, log_texts, log_levels
    finally:
        db.close()
