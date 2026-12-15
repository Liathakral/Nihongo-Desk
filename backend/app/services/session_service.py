from sqlalchemy.orm import Session

from app.models.study_session import StudySession
from app.schemas.sessions import StudySessionCreate
from app.services.timeline_cache import invalidate_timeline_cache


def create_study_session(
    db: Session,
    user_id: int,
    data: StudySessionCreate
) -> StudySession:
    session = StudySession(
        user_id=user_id,
        started_at=data.started_at,
        ended_at=data.ended_at,
        duration_minutes=int((data.ended_at - data.started_at).total_seconds() / 60),
        time_of_day_bucket=data.time_of_day_bucket,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    invalidate_timeline_cache(user_id)
    return session
