"""Recording study activity, the numbers on the Progress page, and earning badges."""

from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from study.models import Subject

from .models import QuizAttempt, StudySession, UserAchievement

PASSWORD = 'correct-horse-battery-9'
User = get_user_model()


class ActivityTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.user = self.make_user('student@example.com')
        self.log_in('student@example.com')

    def make_user(self, email):
        return User.objects.create_user(email, email, PASSWORD)

    def log_in(self, email):
        self.client.cookies.clear()
        self.client.post(
            '/api/auth/login/',
            {'email': email, 'password': PASSWORD},
            content_type='application/json',
        )

    def record(self, **body):
        return self.client.post('/api/progress/session/', body, content_type='application/json')

    def stats(self, period='week'):
        return self.client.get(f'/api/progress/stats/?period={period}').json()

    def add_session(self, when=None, user=None, **fields):
        return StudySession.objects.create(
            user=user or self.user,
            activity_type=fields.pop('activity_type', 'flashcards'),
            started_at=when or timezone.now(),
            duration_minutes=fields.pop('duration_minutes', 30),
            **fields,
        )

    def earned(self):
        return set(self.user.achievements_earned.values_list('achievement__code', flat=True))


class RecordSessionTests(ActivityTestCase):
    def test_needs_a_login(self):
        self.client.cookies.clear()
        self.assertEqual(self.record(activity_type='flashcards', minutes=5).status_code, 401)

    def test_saves_a_session_for_the_logged_in_student(self):
        response = self.record(activity_type='study_timer', minutes=25)

        self.assertEqual(response.status_code, 201)
        session = StudySession.objects.get(user=self.user)
        self.assertEqual(session.activity_type, 'study_timer')
        self.assertEqual(session.duration_minutes, 25)

    def test_start_time_comes_from_the_server(self):
        self.record(activity_type='flashcards', minutes=10, started_at='2001-01-01T00:00:00Z')

        session = StudySession.objects.get(user=self.user)
        expected = timezone.now() - timedelta(minutes=10)
        self.assertLess(abs(session.started_at - expected), timedelta(minutes=1))

    def test_rejects_bad_minutes(self):
        for minutes in (0, -5, 181, 'ten', None, True, 2.5):
            with self.subTest(minutes=minutes):
                self.assertEqual(self.record(activity_type='flashcards', minutes=minutes).status_code, 400)
        self.assertFalse(StudySession.objects.exists())

    def test_rejects_unknown_activities(self):
        self.assertEqual(self.record(activity_type='sleeping', minutes=5).status_code, 400)

    def test_ai_chat_can_only_be_recorded_by_the_server(self):
        self.assertEqual(self.record(activity_type='ai_chat', minutes=5).status_code, 400)

    def test_links_the_session_to_the_subject(self):
        self.record(activity_type='flashcards', minutes=5, subject={'id': 'abc', 'name': 'Biology'})

        session = StudySession.objects.get(user=self.user)
        self.assertEqual(session.subject.name, 'Biology')
        self.assertEqual(session.subject.link_id, 'abc')
        self.assertEqual(session.subject.user, self.user)

    def test_same_subject_is_not_created_twice(self):
        for _ in range(2):
            self.record(activity_type='flashcards', minutes=5, subject={'id': 'abc', 'name': 'Biology'})
        self.assertEqual(Subject.objects.filter(user=self.user).count(), 1)

    def test_two_browser_subjects_with_one_name_share_a_row(self):
        # The Add Subject form allows duplicates, but the database doesn't
        self.record(activity_type='flashcards', minutes=5, subject={'id': 'a', 'name': 'Biology'})
        response = self.record(activity_type='flashcards', minutes=5, subject={'id': 'b', 'name': 'Biology'})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Subject.objects.filter(user=self.user, name='Biology').count(), 1)

    def test_renaming_onto_another_subjects_name_does_not_fail(self):
        self.record(activity_type='flashcards', minutes=5, subject={'id': 'a', 'name': 'Biology'})
        self.record(activity_type='flashcards', minutes=5, subject={'id': 'b', 'name': 'Physics'})

        response = self.record(activity_type='flashcards', minutes=5, subject={'id': 'b', 'name': 'Biology'})

        self.assertEqual(response.status_code, 201)

    def test_two_students_can_use_the_same_link(self):
        other = self.make_user('other@example.com')
        Subject.objects.create(user=other, link_id='abc', name='Their subject')

        self.record(activity_type='flashcards', minutes=5, subject={'id': 'abc', 'name': 'Mine'})

        self.assertEqual(Subject.objects.get(user=other).name, 'Their subject')
        self.assertEqual(Subject.objects.get(user=self.user).name, 'Mine')

    def test_rejects_a_badly_formed_subject(self):
        for subject in ('abc', {'name': 'No id'}, {'id': 'x' * 101, 'name': 'Too long'}):
            with self.subTest(subject=subject):
                response = self.record(activity_type='flashcards', minutes=5, subject=subject)
                self.assertEqual(response.status_code, 400)
        self.assertFalse(StudySession.objects.exists())


class SaveSubjectTests(ActivityTestCase):
    def save(self, link_id='abc', **body):
        return self.client.put(f'/api/study/subjects/{link_id}/', body, content_type='application/json')

    def test_needs_a_login(self):
        self.client.cookies.clear()
        self.assertEqual(self.save(name='Biology').status_code, 401)

    def test_saves_the_subject(self):
        response = self.save(name='Biology', icon='🧬', color='bg-teal')

        self.assertEqual(response.status_code, 200)
        subject = Subject.objects.get(user=self.user)
        self.assertEqual((subject.name, subject.icon, subject.color), ('Biology', '🧬', 'bg-teal'))

    def test_renames_an_existing_subject(self):
        self.save(name='Biology')
        self.save(name='Bio 101')
        self.assertEqual(Subject.objects.get(user=self.user).name, 'Bio 101')

    def test_an_unnamed_subject_does_not_earn_the_badge(self):
        self.assertEqual(self.save(name='').status_code, 200)
        self.assertNotIn('first-subject', self.earned())

    def test_a_named_subject_earns_the_badge(self):
        self.save(name='Biology')
        self.assertIn('first-subject', self.earned())


class StatsTests(ActivityTestCase):
    def test_needs_a_login(self):
        self.client.cookies.clear()
        self.assertEqual(self.client.get('/api/progress/stats/').status_code, 401)

    def test_new_student_has_empty_numbers_not_sample_ones(self):
        data = self.stats()

        self.assertEqual(data['total_minutes'], 0)
        self.assertEqual(data['previous_minutes'], 0)
        self.assertEqual(data['today_minutes'], 0)
        self.assertEqual(data['sessions'], 0)
        self.assertEqual(data['streak_days'], 0)
        self.assertIsNone(data['average_score'])
        self.assertEqual(data['activity'], [])
        self.assertEqual(data['subjects'], [])

    def test_totals_this_period_and_the_one_before(self):
        self.add_session(duration_minutes=30)
        self.add_session(duration_minutes=15)
        self.add_session(when=timezone.now() - timedelta(days=7), duration_minutes=40)
        self.add_session(when=timezone.now() - timedelta(days=30), duration_minutes=99)

        data = self.stats()

        self.assertEqual(data['total_minutes'], 45)
        self.assertEqual(data['today_minutes'], 45)
        self.assertEqual(data['sessions'], 2)
        self.assertEqual(data['previous_minutes'], 40)

    def test_week_chart_runs_monday_to_sunday_and_future_days_are_empty(self):
        self.add_session(duration_minutes=30)

        days = self.stats()['daily']
        today = timezone.localdate()

        self.assertEqual(len(days), 7)
        self.assertEqual(days[0]['date'], (today - timedelta(days=today.weekday())).isoformat())
        by_date = {day['date']: day['minutes'] for day in days}
        self.assertEqual(by_date[today.isoformat()], 30)
        for day in days:
            if day['date'] > today.isoformat():
                self.assertIsNone(day['minutes'])

    def test_month_chart_starts_on_the_first(self):
        days = self.stats('month')['daily']

        self.assertEqual(days[0]['date'], timezone.localdate().replace(day=1).isoformat())
        self.assertEqual(days[-1]['date'][:7], timezone.localdate().isoformat()[:7])

    def test_days_follow_manila_time_not_utc(self):
        today = timezone.localdate()
        early = timezone.make_aware(datetime.combine(today, time(0, 30)))
        self.add_session(when=early, duration_minutes=20)

        by_date = {day['date']: day['minutes'] for day in self.stats()['daily']}

        self.assertEqual(by_date[today.isoformat()], 20)

    def test_unknown_period_is_rejected(self):
        response = self.client.get('/api/progress/stats/?period=decade')
        self.assertEqual(response.status_code, 400)

    def test_activity_mix_uses_display_names(self):
        self.add_session(activity_type='qa_practice', duration_minutes=10)
        self.add_session(activity_type='flashcards', duration_minutes=30)

        self.assertEqual(self.stats()['activity'], [
            {'name': 'Flashcards', 'minutes': 30},
            {'name': 'Q&A Practice', 'minutes': 10},
        ])

    def test_time_per_subject_skips_sessions_without_one(self):
        biology = Subject.objects.create(user=self.user, name='Biology')
        unnamed = Subject.objects.create(user=self.user, name='')
        self.add_session(subject=biology, duration_minutes=30)
        self.add_session(subject=unnamed, duration_minutes=10)
        self.add_session(activity_type='ai_chat', duration_minutes=5)

        self.assertEqual(self.stats()['subjects'], [
            {'subject': 'Biology', 'minutes': 30},
            {'subject': 'Untitled subject', 'minutes': 10},
        ])

    def test_average_score_comes_from_quizzes(self):
        subject = Subject.objects.create(user=self.user, name='Biology')
        QuizAttempt.objects.create(subject=subject, correct_count=9, total_count=10)
        QuizAttempt.objects.create(subject=subject, correct_count=5, total_count=10)

        self.assertEqual(self.stats()['average_score'], 70)

    def test_never_counts_another_students_data(self):
        other = self.make_user('other@example.com')
        subject = Subject.objects.create(user=other, name='Theirs')
        self.add_session(user=other, subject=subject)
        QuizAttempt.objects.create(subject=subject, correct_count=1, total_count=1)

        data = self.stats()

        self.assertEqual(data['total_minutes'], 0)
        self.assertIsNone(data['average_score'])
        self.assertEqual(data['subjects'], [])


class AchievementTests(ActivityTestCase):
    def study_on_days(self, days):
        for days_ago in range(1, days):
            self.add_session(when=timezone.now() - timedelta(days=days_ago))

    def test_a_new_student_has_no_badges(self):
        self.record(activity_type='flashcards', minutes=1)
        self.assertEqual(self.earned(), set())

    def test_seven_days_in_a_row_earns_week_streak(self):
        self.study_on_days(7)
        self.assertNotIn('week-streak', self.earned())

        self.record(activity_type='flashcards', minutes=1)

        self.assertIn('week-streak', self.earned())

    def test_six_days_is_not_enough(self):
        self.study_on_days(6)
        self.record(activity_type='flashcards', minutes=1)
        self.assertNotIn('week-streak', self.earned())

    def test_thirty_days_in_a_row_earns_dedicated(self):
        self.study_on_days(30)
        self.record(activity_type='flashcards', minutes=1)
        self.assertIn('dedicated', self.earned())

    def test_twenty_five_hours_earns_time_master(self):
        self.add_session(when=timezone.now() - timedelta(days=60), duration_minutes=1499)
        self.record(activity_type='flashcards', minutes=1)
        self.assertIn('time-master', self.earned())

    def test_just_under_twenty_five_hours_does_not(self):
        self.add_session(when=timezone.now() - timedelta(days=60), duration_minutes=1498)
        self.record(activity_type='flashcards', minutes=1)
        self.assertNotIn('time-master', self.earned())

    def test_a_perfect_quiz_earns_perfect_score(self):
        subject = Subject.objects.create(user=self.user, name='Biology')
        QuizAttempt.objects.create(subject=subject, correct_count=10, total_count=10)

        self.record(activity_type='flashcards', minutes=1)

        self.assertIn('perfect-score', self.earned())

    def test_a_badge_is_kept_after_the_streak_ends(self):
        self.study_on_days(7)
        self.record(activity_type='flashcards', minutes=1)
        self.user.study_sessions.all().delete()

        self.record(activity_type='flashcards', minutes=1)

        self.assertIn('week-streak', self.earned())
        self.assertEqual(UserAchievement.objects.filter(user=self.user, achievement__code='week-streak').count(), 1)

    def test_badges_show_on_the_account_page(self):
        self.study_on_days(7)
        self.record(activity_type='flashcards', minutes=1)

        data = self.client.get('/api/user/profile/').json()

        self.assertEqual(data['achievements_earned'], 1)
        earned = [badge['code'] for badge in data['achievements'] if badge['earned']]
        self.assertEqual(earned, ['week-streak'])

    def test_badge_text_matches_what_earns_it(self):
        badges = {b['code']: b['description'] for b in self.client.get('/api/user/profile/').json()['achievements']}

        self.assertEqual(badges['week-streak'], '7-day study streak')
        self.assertEqual(badges['dedicated'], '30-day study streak')


class ChatActivityTests(ActivityTestCase):
    def chat(self):
        return self.client.post('/api/chat/', {'message': 'Hello'}, content_type='application/json')

    @patch('chat.views.ask_model', return_value='Hi!')
    def test_a_reply_is_recorded_as_ai_chat(self, _ask_model):
        self.assertEqual(self.chat().status_code, 200)

        session = StudySession.objects.get(user=self.user)
        self.assertEqual(session.activity_type, 'ai_chat')
        self.assertEqual(session.duration_minutes, 1)
        self.assertIsNone(session.subject)

    @patch('chat.views.ask_model', side_effect=ConnectionError)
    def test_a_failed_reply_is_not_recorded(self, _ask_model):
        self.chat()
        self.assertFalse(StudySession.objects.exists())

    @patch('chat.views.ask_model', return_value='Hi!')
    def test_fifty_replies_earn_smart_learner(self, _ask_model):
        for _ in range(49):
            self.add_session(activity_type='ai_chat', duration_minutes=1)
        self.assertNotIn('smart-learner', self.earned())

        self.chat()

        self.assertIn('smart-learner', self.earned())

    @patch('chat.views.record_activity', side_effect=RuntimeError)
    @patch('chat.views.ask_model', return_value='Hi!')
    def test_the_reply_still_arrives_if_recording_fails(self, _ask_model, _record):
        response = self.chat()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['reply'], 'Hi!')
