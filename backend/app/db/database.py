import logging
import os
import time

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.logging_config import db_query_count_var, db_time_ms_var

load_dotenv()
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL must be configured")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SLOW_QUERY_THRESHOLD_MS = float(
    os.getenv("SLOW_QUERY_THRESHOLD_MS", "500")
)


@event.listens_for(engine, "before_cursor_execute")
def before_cursor_execute(
    connection, cursor, statement, parameters, context, executemany
):
    """Count request queries without logging SQL parameters or user data."""
    if context is not None:
        context._nihongo_query_started_at = time.perf_counter()
    db_query_count_var.set(db_query_count_var.get() + 1)


@event.listens_for(engine, "after_cursor_execute")
def after_cursor_execute(
    connection, cursor, statement, parameters, context, executemany
):
    """Track query duration and emit a warning for slow queries."""
    if context is None:
        return

    started_at = getattr(context, "_nihongo_query_started_at", None)
    if started_at is None:
        return

    duration_ms = (time.perf_counter() - started_at) * 1000
    db_time_ms_var.set(db_time_ms_var.get() + duration_ms)

    if duration_ms >= SLOW_QUERY_THRESHOLD_MS:
        logger.warning(
            "slow_database_query",
            extra={"slow_query_ms": round(duration_ms, 2)},
        )


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
