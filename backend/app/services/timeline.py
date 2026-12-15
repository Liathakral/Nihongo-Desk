from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.study_session import StudySession
from app.models.performance import PerformanceLog
from app.models.insights import Insight
from app.services.timeline_cache import cache_timeline, get_cached_timeline


def _build_user_timeline(db: Session, user_id: int):
    accuracy_data = (
        db.query(
            func.date(StudySession.started_at).label("date"),
            func.avg(PerformanceLog.perceived_performance).label("avg_accuracy"),
        )
        .join(PerformanceLog, PerformanceLog.session_id == StudySession.id)
        .filter(StudySession.user_id == user_id)
        .group_by(func.date(StudySession.started_at))
        .order_by(func.date(StudySession.started_at))
        .all()
    )
    accuracy_trend = [
        {"date": str(row.date), "accuracy": round(row.avg_accuracy * 100, 2)}
        for row in accuracy_data
    ]

    mistake_data = (
        db.query(PerformanceLog.primary_struggle, func.count(PerformanceLog.id).label("count"))
        .join(StudySession, StudySession.id == PerformanceLog.session_id)
        .filter(StudySession.user_id == user_id)
        .group_by(PerformanceLog.primary_struggle)
        .all()
    )
    mistake_breakdown = [
        {"mistake_type": row.primary_struggle.value if row.primary_struggle else None, "count": row.count}
        for row in mistake_data
    ]

    total_sessions = (
        db.query(func.count(StudySession.id))
        .filter(StudySession.user_id == user_id)
        .scalar()
    ) or 0

    recent_insights = (
        db.query(Insight)
        .filter(Insight.user_id == user_id)
        .order_by(Insight.created_at.desc())
        .limit(3)
        .all()
    )
    insights_data = [
        {"title": item.title, "message": item.message, "severity": item.severity}
        for item in recent_insights
    ]

    weakest_area = max(mistake_breakdown, key=lambda item: item["count"])["mistake_type"] if mistake_breakdown else None
    trend_direction = "stable"
    if len(accuracy_trend) >= 2:
        if accuracy_trend[-1]["accuracy"] > accuracy_trend[-2]["accuracy"]:
            trend_direction = "improving"
        elif accuracy_trend[-1]["accuracy"] < accuracy_trend[-2]["accuracy"]:
            trend_direction = "declining"

    return {
        "accuracy_trend": accuracy_trend,
        "mistake_breakdown": mistake_breakdown,
        "total_sessions": total_sessions,
        "recent_insights": insights_data,
        "weakest_area": weakest_area,
        "trend_direction": trend_direction,
    }


def get_user_timeline(db: Session, user_id: int):
    cached = get_cached_timeline(user_id)
    if cached is not None:
        return cached
    result = _build_user_timeline(db, user_id)
    cache_timeline(user_id, result)
    return result
