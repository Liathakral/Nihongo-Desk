from sqlalchemy.orm import Session

from app.schemas.performance import PerformanceLogCreate
from app.models.performance import PerformanceLog
from app.models.study_session import StudySession
from app.services.timeline_cache import invalidate_timeline_cache


def create_performance_log(
    db: Session,
    data: PerformanceLogCreate
) -> PerformanceLog:
    log = PerformanceLog(
        session_id=data.session_id,
        perceived_performance=data.perceived_performance,
        focus_level=data.focus_level,
        difficulty_level=data.difficulty_level,
        primary_struggle=data.primary_struggle,
        activity_source=data.activity_source,
        note=data.note,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    session = db.query(StudySession).filter(StudySession.id == data.session_id).first()
    if session is not None:
        invalidate_timeline_cache(session.user_id)

    return log
