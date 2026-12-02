"""
accounts — extra per-user data on top of Django's built-in auth User.

Django's auth_user already stores username, email, password hash,
first_name, last_name, and date_joined, so none of that is repeated here.
Counts like "achievements" and "streak" are NOT stored — they are computed
from progress data (see docs/database/NORMALIZATION.md).
"""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class UserProfile(models.Model):
    """Profile details shown on the Account page (one per user)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    avatar_url = models.URLField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Profile of {self.user}'


class UserPreference(models.Model):
    """Settings page toggles and the Study Timer's custom length (one per user)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='preferences',
    )
    push_notifications = models.BooleanField(default=True)
    email_updates = models.BooleanField(default=False)
    study_reminders = models.BooleanField(default=True)
    # Pomodoro length set in the Study Timer's settings
    pomodoro_minutes = models.PositiveSmallIntegerField(
        default=25,
        validators=[MinValueValidator(1), MaxValueValidator(180)],
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(pomodoro_minutes__gte=1, pomodoro_minutes__lte=180),
                name='pomodoro_minutes_in_range',
            ),
        ]

    def __str__(self):
        return f'Preferences of {self.user}'
