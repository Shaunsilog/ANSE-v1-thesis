"""Saves what a student did, then awards any badge that activity earned."""

from datetime import timedelta

from django.db.models import F, Sum
from django.utils import timezone

from .models import Achievement, QuizAttempt, StudySession, UserAchievement
from .stats import study_streak

WEEK_STREAK_DAYS = 7
DEDICATED_STREAK_DAYS = 30
TIME_MASTER_MINUTES = 25 * 60
SMART_LEARNER_REPLIES = 50


def record_activity(user, activity_type, minutes, subject=None):
    """The start time comes from the server, so it can't be backdated."""
    session = StudySession.objects.create(
        user=user,
        subject=subject,
        activity_type=activity_type,
        started_at=timezone.now() - timedelta(minutes=minutes),
        duration_minutes=minutes,
    )
    award_achievements(user)
    return session


def qualifying_badges(user):
    """
    Book Worm and Progress aren't here yet: flashcards are still saved only in the
    browser, and "improved by 20%" needs quizzes to compare.
    """
    sessions = user.study_sessions
    streak = study_streak(user)
    total_minutes = sessions.aggregate(total=Sum('duration_minutes'))['total'] or 0
    rules = {
        'first-subject': user.subjects.exclude(name='').exists(),
        'week-streak': streak >= WEEK_STREAK_DAYS,
        'dedicated': streak >= DEDICATED_STREAK_DAYS,
        'time-master': total_minutes >= TIME_MASTER_MINUTES,
        'smart-learner': sessions.filter(
            activity_type=StudySession.ActivityType.AI_CHAT,
        ).count() >= SMART_LEARNER_REPLIES,
        'perfect-score': QuizAttempt.objects.filter(
            subject__user=user,
            correct_count=F('total_count'),
        ).exists(),
    }
    return [code for code, earned in rules.items() if earned]


def award_achievements(user):
    """A badge is earned once and kept, even if the streak behind it later ends."""
    badges = Achievement.objects.filter(code__in=qualifying_badges(user))
    UserAchievement.objects.bulk_create(
        [UserAchievement(user=user, achievement=badge) for badge in badges],
        ignore_conflicts=True,
    )
