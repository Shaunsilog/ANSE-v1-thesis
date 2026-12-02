"""Numbers computed from raw study events. Never stored, so they can't go out of date."""

from datetime import datetime, time, timedelta

from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from .models import QuizAttempt, StudySession


def study_streak(user):
    """
    Days in a row with at least one study session, in the project's time zone.
    Not having studied yet today doesn't end a streak, but missing a whole day does.
    """
    days = (
        user.study_sessions
        .annotate(day=TruncDate('started_at'))
        .order_by('-day')
        .values_list('day', flat=True)
        .distinct()
    )
    today = timezone.localdate()
    streak = 0
    expected = None
    for day in days:
        if expected is None:
            if day < today - timedelta(days=1):
                return 0
            expected = day
        if day != expected:
            break
        streak += 1
        expected = day - timedelta(days=1)
    return streak


def period_bounds(period, today):
    """(start, end, previous start) as dates. The end is the first day after the period."""
    if period == 'week':
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=7), start - timedelta(days=7)
    start = today.replace(day=1)
    next_month = (start + timedelta(days=32)).replace(day=1)
    return start, next_month, (start - timedelta(days=1)).replace(day=1)


def start_of(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def total_minutes(sessions):
    return sessions.aggregate(total=Sum('duration_minutes'))['total'] or 0


def progress_stats(user, period):
    """Everything the Progress page shows for this week or this month."""
    today = timezone.localdate()
    start, end, previous_start = period_bounds(period, today)
    all_sessions = user.study_sessions.order_by()
    sessions = all_sessions.filter(started_at__gte=start_of(start), started_at__lt=start_of(end))

    minutes_by_day = dict(
        sessions.annotate(day=TruncDate('started_at'))
        .values('day')
        .annotate(total=Sum('duration_minutes'))
        .values_list('day', 'total')
    )
    days = [start + timedelta(days=offset) for offset in range((end - start).days)]

    quizzes = QuizAttempt.objects.filter(
        subject__user=user,
        taken_at__gte=start_of(start),
        taken_at__lt=start_of(end),
    ).aggregate(correct=Sum('correct_count'), total=Sum('total_count'))

    return {
        'period': period,
        'total_minutes': total_minutes(sessions),
        'previous_minutes': total_minutes(all_sessions.filter(
            started_at__gte=start_of(previous_start),
            started_at__lt=start_of(start),
        )),
        'today_minutes': total_minutes(all_sessions.filter(
            started_at__gte=start_of(today),
            started_at__lt=start_of(today + timedelta(days=1)),
        )),
        'sessions': sessions.count(),
        'streak_days': study_streak(user),
        # None means no quizzes yet, which isn't the same as scoring 0%
        'average_score': round(100 * quizzes['correct'] / quizzes['total']) if quizzes['total'] else None,
        'daily': [
            # Days still to come have no value, so the chart's line stops at today
            {'date': day.isoformat(), 'minutes': None if day > today else minutes_by_day.get(day, 0)}
            for day in days
        ],
        'activity': [
            {'name': StudySession.ActivityType(row['activity_type']).label, 'minutes': row['total']}
            for row in sessions.values('activity_type')
            .annotate(total=Sum('duration_minutes'))
            .order_by('-total', 'activity_type')
        ],
        'subjects': [
            {'subject': row['subject__name'] or 'Untitled subject', 'minutes': row['total']}
            for row in sessions.filter(subject__isnull=False)
            .values('subject_id', 'subject__name')
            .annotate(total=Sum('duration_minutes'))
            .order_by('-total', 'subject__name')
        ],
    }
