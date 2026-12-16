"""Seed realistic demo records for an existing Nihongo Desk user.

Run from the backend container:
    docker compose exec backend python scripts/seed_user_1.py

If user 1 already has study data, the script stops rather than duplicating it.
To replace user 1's study/demo data, pass --reset:
    docker compose exec backend python scripts/seed_user_1.py --reset

The script never creates/deletes users and never touches refresh_tokens.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func

from app.db.database import SessionLocal
from app.models.daily_targets import DailyPlan, PlanCompletion
from app.models.insights import Insight, InsightType
from app.models.next_action import NextAction
from app.models.performance import MistakeType, PerformanceLog
from app.models.study_profile import JLPTLevel, StudyProfile
from app.models.study_session import StudySession
from app.models.users import User


USER_ID = 1


def clear_user_study_data(db, user_id: int) -> None:
    """Delete only user-owned study records, in foreign-key-safe order."""
    db.query(PlanCompletion).join(DailyPlan).filter(
        DailyPlan.user_id == user_id
    ).delete(synchronize_session=False)
    db.query(DailyPlan).filter(DailyPlan.user_id == user_id).delete(
        synchronize_session=False
    )
    db.query(PerformanceLog).join(StudySession).filter(
        StudySession.user_id == user_id
    ).delete(synchronize_session=False)
    db.query(StudySession).filter(StudySession.user_id == user_id).delete(
        synchronize_session=False
    )
    db.query(Insight).filter(Insight.user_id == user_id).delete(
        synchronize_session=False
    )
    db.query(NextAction).filter(NextAction.user_id == user_id).delete(
        synchronize_session=False
    )
    db.query(StudyProfile).filter(StudyProfile.user_id == user_id).delete(
        synchronize_session=False
    )


def user_has_study_data(db, user_id: int) -> bool:
    checks = (
        db.query(StudyProfile.id).filter(StudyProfile.user_id == user_id).first(),
        db.query(StudySession.id).filter(StudySession.user_id == user_id).first(),
        db.query(Insight.id).filter(Insight.user_id == user_id).first(),
        db.query(NextAction.id).filter(NextAction.user_id == user_id).first(),
        db.query(DailyPlan.id).filter(DailyPlan.user_id == user_id).first(),
    )
    return any(check is not None for check in checks)


def seed_user(db, user_id: int) -> None:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise SystemExit(
            f"User id={user_id} does not exist. Create/log in as that user first."
        )

    today = date.today()

    # One profile row per user (user_id is unique).
    profile = db.query(StudyProfile).filter(
        StudyProfile.user_id == user_id
    ).first()
    if profile is None:
        profile = StudyProfile(user_id=user_id)
        db.add(profile)

    profile.jlpt_level = JLPTLevel.N3
    profile.target_exam_date = today + timedelta(days=220)
    profile.daily_study_minutes = 90
    profile.vocab_known = 2200
    profile.kanji_known = 650
    profile.grammar_known = 120

    # Fourteen sessions over the previous two weeks, with linked performance logs.
    now = datetime.now(timezone.utc)
    mistake_types = [
        MistakeType.particle,
        MistakeType.vocabulary,
        MistakeType.grammar_structure,
        MistakeType.reading_inference,
        MistakeType.listening_detail,
        MistakeType.kanji,
        MistakeType.time_pressure,
    ]
    time_buckets = ["morning", "morning", "afternoon", "evening"]

    for index in range(14):
        session_start = (now - timedelta(days=13 - index)).replace(
            hour=7 + (index % 4) * 3, minute=15, second=0, microsecond=0
        )
        duration = [25, 30, 40, 45, 50, 60, 35][index % 7]
        session = StudySession(
            user_id=user_id,
            started_at=session_start,
            ended_at=session_start + timedelta(minutes=duration),
            duration_minutes=duration,
            time_of_day_bucket=time_buckets[index % len(time_buckets)],
        )
        db.add(session)
        db.flush()

        # Accuracy gradually improves to create a useful analytics trend.
        accuracy = min(0.92, 0.58 + index * 0.025)
        performance = PerformanceLog(
            session_id=session.id,
            activity_source="seed_demo",
            perceived_performance=round(accuracy, 2),
            primary_struggle=mistake_types[index % len(mistake_types)],
            focus_level=3 + (index % 3),
            difficulty_level=2 + (index % 4),
            note=f"Demo reflection for study session {index + 1}.",
        )
        db.add(performance)

    # Seven daily plans, each with a corresponding completion record.
    for offset in range(6, -1, -1):
        plan_date = today - timedelta(days=offset)
        plan = DailyPlan(
            user_id=user_id,
            date=plan_date,
            vocab_target=25,
            kanji_target=8,
            grammar_target=3,
            reading_minutes=20,
            listening_minutes=15,
        )
        db.add(plan)
        db.flush()

        is_today = offset == 0
        completion = PlanCompletion(
            plan_id=plan.id,
            vocab_done=12 if is_today else 25,
            kanji_done=4 if is_today else 8,
            grammar_done=1 if is_today else 3,
            reading_minutes_done=10 if is_today else 20,
            listening_minutes_done=5 if is_today else 15,
            completed=not is_today,
        )
        db.add(completion)

    # Representative insight records for the dashboard.
    db.add_all([
        Insight(
            user_id=user_id,
            insight_type=InsightType.weakness,
            title="Particles need more practice",
            message={
                "text": "You have made repeated particle mistakes. Review は, が, を, に and で."
            },
            evidence={"mistake_type": "particle", "occurrences": 4},
            severity=4,
            is_active=True,
            valid_until=datetime.now(timezone.utc) + timedelta(days=7),
        ),
        Insight(
            user_id=user_id,
            insight_type=InsightType.progress,
            title="Your study accuracy is improving",
            message={
                "text": "Your recent practice accuracy is higher than your earlier sessions."
            },
            evidence={"early_accuracy": 0.58, "recent_accuracy": 0.90},
            severity=2,
            is_active=True,
            valid_until=datetime.now(timezone.utc) + timedelta(days=7),
        ),
    ])

    db.add(
        NextAction(
            user_id=user_id,
            action_type="targeted_practice",
            duration_minutes=20,
            difficulty_level=3,
            message="Complete a focused particle practice session.",
            reasoning={
                "trigger": "weakness",
                "why": "Particle mistakes appeared repeatedly in demo sessions.",
            },
            is_active=True,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Nihongo Desk data for user 1.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete user 1's existing study data before inserting demo data.",
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        try:
            user = db.query(User).filter(User.id == USER_ID).first()
            if user is None:
                raise SystemExit(
                    f"User id={USER_ID} does not exist. No data was changed."
                )

            if user_has_study_data(db, USER_ID):
                if not args.reset:
                    raise SystemExit(
                        "User 1 already has study data. Nothing was changed. "
                        "Use --reset only if you want to replace that user's "
                        "profile, sessions, performance logs, insights, actions, "
                        "daily plans, and plan completions."
                    )
                clear_user_study_data(db, USER_ID)

            seed_user(db, USER_ID)
            db.commit()

            counts = {
                "study_profiles": db.query(StudyProfile).filter(
                    StudyProfile.user_id == USER_ID
                ).count(),
                "study_sessions": db.query(StudySession).filter(
                    StudySession.user_id == USER_ID
                ).count(),
                "performance_logs": db.query(PerformanceLog).join(
                    StudySession
                ).filter(StudySession.user_id == USER_ID).count(),
                "insights": db.query(Insight).filter(
                    Insight.user_id == USER_ID
                ).count(),
                "next_actions": db.query(NextAction).filter(
                    NextAction.user_id == USER_ID
                ).count(),
                "daily_plans": db.query(DailyPlan).filter(
                    DailyPlan.user_id == USER_ID
                ).count(),
                "plan_completion": db.query(PlanCompletion).join(
                    DailyPlan
                ).filter(DailyPlan.user_id == USER_ID).count(),
            }
            print(f"Seed complete for user_id={USER_ID}:")
            for table, count in counts.items():
                print(f"  {table}: {count}")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    main()
