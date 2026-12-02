"""
progress — raw study events that the Dashboard, Progress, and Account
pages are calculated from.

Only facts are stored (a session happened, a quiz was taken, a badge was
earned). Totals, averages, percentages, streaks, and "recent activity"
are computed with queries, never saved — so they can't go out of date.
"""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from study.models import Module, Subject


class StudySession(models.Model):
    """One block of study time. Feeds study hours, activity mix, and streaks."""

    class ActivityType(models.TextChoices):
        FLASHCARDS = 'flashcards', 'Flashcards'
        PPT_REVIEW = 'ppt_review', 'PPT Review'
        QA_PRACTICE = 'qa_practice', 'Q&A Practice'
        AI_CHAT = 'ai_chat', 'AI Chat'
        STUDY_TIMER = 'study_timer', 'Study Timer'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='study_sessions',
    )
    # Optional — an AI chat session may not belong to any subject
    subject = models.ForeignKey(
        Subject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='study_sessions',
    )
    activity_type = models.CharField(max_length=20, choices=ActivityType.choices)
    started_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['-started_at']
        indexes = [
            # Speeds up "study hours this week" and streak queries
            models.Index(fields=['user', 'started_at'], name='session_user_started_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(duration_minutes__gte=1),
                name='session_duration_positive',
            ),
        ]

    def __str__(self):
        return f'{self.user} — {self.get_activity_type_display()} ({self.duration_minutes} min)'


class QuizAttempt(models.Model):
    """
    One self-test on a subject. Feeds "Average Score" and per-subject
    scores. The percentage is computed (correct / total), not stored.
    """

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='quiz_attempts')
    # Optional — which module's flashcards / Q&A the quiz came from
    module = models.ForeignKey(
        Module,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quiz_attempts',
    )
    correct_count = models.PositiveIntegerField()
    total_count = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    taken_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-taken_at']
        constraints = [
            models.CheckConstraint(condition=Q(total_count__gte=1), name='quiz_total_positive'),
            models.CheckConstraint(
                condition=Q(correct_count__lte=F('total_count')),
                name='quiz_correct_not_above_total',
            ),
        ]

    @property
    def score_percent(self):
        return round(100 * self.correct_count / self.total_count, 1)

    def __str__(self):
        return f'{self.subject} — {self.correct_count}/{self.total_count}'


class Achievement(models.Model):
    """The badge catalog (same for every user), e.g. 🔥 "Week Streak"."""

    code = models.SlugField(max_length=50, unique=True)  # Stable id used in code
    icon = models.CharField(max_length=10)
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=255)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return f'{self.icon} {self.title}'


class UserAchievement(models.Model):
    """Which badges a user has earned, and when (user ↔ achievement link)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='achievements_earned',
    )
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name='earned_by')
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-earned_at']
        constraints = [
            # A badge can only be earned once per user
            models.UniqueConstraint(fields=['user', 'achievement'], name='unique_achievement_per_user'),
        ]

    def __str__(self):
        return f'{self.user} earned {self.achievement}'
