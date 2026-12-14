import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.queue import insight_queue
from app.db.database import get_db
from app.schemas.performance import PerformanceLogCreate, PerformanceLogResponse
from app.services.dependencies import get_current_user
from app.services.performance import create_performance_log
from app.workers.insight_worker import analyze_user_learning

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/performance", tags=["performance"])


@router.post("/", response_model=PerformanceLogResponse)
def log_performance(
    data: PerformanceLogCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    log = create_performance_log(db, data)

    try:
        job = insight_queue.enqueue(analyze_user_learning, user.id)
    except Exception:
        logger.exception(
            "performance_analysis_enqueue_failed",
            extra={"user_id": user.id},
        )
        raise

    logger.info(
        "performance_analysis_enqueued",
        extra={"user_id": user.id, "job_id": job.id, "queue_name": "insight-analysis"},
    )
    return log
