from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from study.models import Subject

from .models import Achievement, QuizAttempt, StudySession, UserAchievement


class ProgressSchemaTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')
        self.subject = Subject.objects.create(user=self.user, name='Math')

    def test_achievement_catalog_is_seeded(self):
        self.assertEqual(Achievement.objects.count(), 8)
        self.assertTrue(Achievement.objects.filter(code='week-streak').exists())

    def test_quiz_score_is_computed(self):
        attempt = QuizAttempt.objects.create(subject=self.subject, correct_count=9, total_count=10)
        self.assertEqual(attempt.score_percent, 90.0)

    def test_quiz_correct_cannot_exceed_total(self):
        with self.assertRaises(IntegrityError):
            QuizAttempt.objects.create(subject=self.subject, correct_count=11, total_count=10)

    def test_session_duration_must_be_positive(self):
        with self.assertRaises(IntegrityError):
            StudySession.objects.create(
                user=self.user,
                activity_type=StudySession.ActivityType.AI_CHAT,
                started_at=timezone.now(),
                duration_minutes=0,
            )

    def test_achievement_earned_once_per_user(self):
        badge = Achievement.objects.get(code='first-subject')
        UserAchievement.objects.create(user=self.user, achievement=badge)
        with self.assertRaises(IntegrityError):
            UserAchievement.objects.create(user=self.user, achievement=badge)
