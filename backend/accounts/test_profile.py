"""GET and PUT /api/user/profile/, the data behind the Account page."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from progress.models import Achievement, StudySession, UserAchievement
from study.models import Subject

from .models import UserProfile

PASSWORD = 'correct-horse-battery-9'
User = get_user_model()


class ProfileTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.user = self.make_user('student@example.com', first_name='Test', last_name='Student')
        self.log_in('student@example.com')

    def make_user(self, email, **fields):
        return User.objects.create_user(email, email, PASSWORD, **fields)

    def log_in(self, email):
        self.client.cookies.clear()
        self.client.post(
            '/api/auth/login/',
            {'email': email, 'password': PASSWORD},
            content_type='application/json',
        )

    def profile(self):
        return self.client.get('/api/user/profile/').json()

    def save(self, body):
        return self.client.put('/api/user/profile/', body, content_type='application/json')

    def add_session(self, user=None, days_ago=0, **fields):
        return StudySession.objects.create(
            user=user or self.user,
            activity_type=fields.pop('activity_type', 'flashcards'),
            started_at=timezone.now() - timedelta(days=days_ago),
            duration_minutes=fields.pop('duration_minutes', 30),
            **fields,
        )


class ReadProfileTests(ProfileTestCase):
    def test_needs_a_login(self):
        self.client.cookies.clear()
        self.assertEqual(self.client.get('/api/user/profile/').status_code, 401)

    def test_shows_the_logged_in_users_details(self):
        data = self.profile()

        self.assertEqual(data['name'], 'Test Student')
        self.assertEqual(data['email'], 'student@example.com')
        self.assertEqual(data['joined'], self.user.date_joined.isoformat())

    def test_shows_the_saved_picture(self):
        UserProfile.objects.create(user=self.user, avatar_url='https://example.com/me.png')
        self.assertEqual(self.profile()['avatar_url'], 'https://example.com/me.png')

    def test_account_without_a_profile_row_still_works(self):
        self.assertEqual(self.profile()['avatar_url'], '')

    def test_new_account_has_nothing_earned_or_recorded(self):
        data = self.profile()

        self.assertEqual(data['streak_days'], 0)
        self.assertEqual(data['achievements_earned'], 0)
        self.assertEqual(data['recent_activity'], [])

    def test_lists_the_whole_badge_catalog_and_marks_earned_ones(self):
        badge = Achievement.objects.first()
        UserAchievement.objects.create(user=self.user, achievement=badge)

        data = self.profile()

        self.assertEqual(data['achievements_earned'], 1)
        self.assertEqual(len(data['achievements']), Achievement.objects.count())
        earned = [item['code'] for item in data['achievements'] if item['earned']]
        self.assertEqual(earned, [badge.code])

    def test_recent_activity_is_newest_first_and_capped_at_five(self):
        subject = Subject.objects.create(user=self.user, name='Biology')
        for days_ago in range(7):
            self.add_session(days_ago=days_ago, subject=subject)

        activity = self.profile()['recent_activity']

        self.assertEqual(len(activity), 5)
        self.assertEqual(activity[0]['activity'], 'Flashcards')
        self.assertEqual(activity[0]['subject'], 'Biology')
        self.assertEqual(activity[0]['minutes'], 30)
        self.assertGreater(activity[0]['started_at'], activity[1]['started_at'])

    def test_activity_without_a_subject_is_fine(self):
        self.add_session(activity_type='ai_chat')

        activity = self.profile()['recent_activity'][0]

        self.assertEqual(activity['activity'], 'AI Chat')
        self.assertEqual(activity['subject'], '')

    def test_never_shows_another_students_data(self):
        other = self.make_user('other@example.com', first_name='Other')
        self.add_session(user=other)
        UserAchievement.objects.create(user=other, achievement=Achievement.objects.first())

        data = self.profile()

        self.assertEqual(data['email'], 'student@example.com')
        self.assertEqual(data['recent_activity'], [])
        self.assertEqual(data['achievements_earned'], 0)
        self.assertEqual(data['streak_days'], 0)


class StreakTests(ProfileTestCase):
    def test_consecutive_days_ending_today_count(self):
        for days_ago in (0, 1, 2):
            self.add_session(days_ago=days_ago)
        self.assertEqual(self.profile()['streak_days'], 3)

    def test_not_studying_yet_today_keeps_the_streak(self):
        for days_ago in (1, 2):
            self.add_session(days_ago=days_ago)
        self.assertEqual(self.profile()['streak_days'], 2)

    def test_a_missed_day_ends_the_streak(self):
        for days_ago in (0, 1, 3, 4):
            self.add_session(days_ago=days_ago)
        self.assertEqual(self.profile()['streak_days'], 2)

    def test_last_study_two_days_ago_means_no_streak(self):
        self.add_session(days_ago=2)
        self.assertEqual(self.profile()['streak_days'], 0)

    def test_several_sessions_in_one_day_count_once(self):
        self.add_session()
        self.add_session()
        self.assertEqual(self.profile()['streak_days'], 1)

    def test_days_follow_manila_time_not_utc(self):
        # 1 AM in Manila is 5 PM the day before in UTC, but it's still today in Manila.
        manila_today = timezone.localtime().replace(hour=1, minute=0, second=0, microsecond=0)
        StudySession.objects.create(
            user=self.user,
            activity_type='flashcards',
            started_at=manila_today,
            duration_minutes=30,
        )
        self.assertEqual(self.profile()['streak_days'], 1)


class EditProfileTests(ProfileTestCase):
    def test_saving_a_name_persists(self):
        response = self.save({'name': 'Juan Dela Cruz'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['name'], 'Juan Dela Cruz')
        self.assertEqual(self.profile()['name'], 'Juan Dela Cruz')
        self.user.refresh_from_db()
        self.assertEqual((self.user.first_name, self.user.last_name), ('Juan Dela', 'Cruz'))

    def test_single_word_name_is_allowed(self):
        self.assertEqual(self.save({'name': 'Juan'}).json()['name'], 'Juan')

    def test_surrounding_spaces_are_removed(self):
        self.assertEqual(self.save({'name': '  Juan Cruz  '}).json()['name'], 'Juan Cruz')

    def test_blank_name_is_rejected(self):
        response = self.save({'name': '   '})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.profile()['name'], 'Test Student')

    def test_non_text_name_is_rejected(self):
        self.assertEqual(self.save({'name': ['x']}).status_code, 400)
        self.assertEqual(self.save({}).status_code, 400)

    def test_overlong_name_is_rejected(self):
        self.assertEqual(self.save({'name': 'x' * 151}).status_code, 400)

    def test_email_cannot_be_changed_here(self):
        self.save({'name': 'Juan', 'email': 'hacker@example.com', 'username': 'hacker'})

        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'student@example.com')
        self.assertEqual(self.user.username, 'student@example.com')

    def test_saving_needs_a_login(self):
        self.client.cookies.clear()
        self.assertEqual(self.save({'name': 'Juan'}).status_code, 401)

    def test_saving_only_changes_your_own_account(self):
        other = self.make_user('other@example.com', first_name='Other')

        self.save({'name': 'Juan'})

        other.refresh_from_db()
        self.assertEqual(other.first_name, 'Other')
