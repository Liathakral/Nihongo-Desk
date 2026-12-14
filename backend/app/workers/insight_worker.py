import logging

from sqlalchemy.orm import Session

from app.core.queue import insight_queue
from app.db.database import SessionLocal
from app.services.insights import generate_insights
from app.services.next_action import generate_next_action

logger = logging.getLogger(__name__)


def analyze_user_learning(user_id: int):
    db: Session = SessionLocal()
    try:
        logger.info(
            "background_analysis_started",
            extra={"user_id": user_id, "queue_name": "insight-analysis"},
        )
        generate_insights(db, user_id)
        generate_next_action(db, user_id)
        logger.info(
            "background_analysis_completed",
            extra={"user_id": user_id, "queue_name": "insight-analysis"},
        )
    except Exception:
        db.rollback()
        logger.exception(
            "background_analysis_failed",
            extra={"user_id": user_id, "queue_name": "insight-analysis"},
        )
        # Re-raise so RQ marks the job as failed and can apply retry policies.
        raise
    finally:
        db.close()
