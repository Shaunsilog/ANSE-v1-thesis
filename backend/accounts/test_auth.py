"""Email + password accounts, login sessions, and rate limits. Only HTTP calls to n8n are faked."""

import os
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import TestCase

from .models import UserPreference

N8N_ENV = {
    'N8N_GOOGLE_VERIFY_URL': 'https://n8n.example.com/webhook/anse/google-register',
    'N8N_SEND_EMAIL_URL': 'https://n8n.example.com/webhook/anse/send-email',
    'N8N_WEBHOOK_SECRET': 'test-secret',
}
PASSWORD = 'correct-horse-battery-9'
EMAIL = 'student@example.com'
ACCESS = 'anse_access'
REFRESH = 'anse_refresh'
User = get_user_model()


def n8n_ok(body=None):
    reply = Mock(status_code=200)
    reply.json.return_value = body if body is not None else {'sent': True}
    return reply


class AuthTestCase(TestCase):
    def setUp(self):
        cache.clear()
        env = patch.dict(os.environ, N8N_ENV)
        env.start()
        self.addCleanup(env.stop)

    def post(self, path, body=None):
        return self.client.post(f'/api/auth/{path}/', body or {}, content_type='application/json')

    def register(self, **overrides):
        return self.post('register', {'name': 'Test Student', 'email': EMAIL, 'password': PASSWORD, **overrides})

    def make_user(self, email=EMAIL, active=True):
        return User.objects.create_user(email, email, PASSWORD, is_active=active)

    def link_from(self, post_mock):
        """The (uid, token) inside the verification link Django asked n8n to email."""
        query = parse_qs(urlparse(post_mock.call_args.kwargs['json']['verify_url']).query)
        return query['uid'][0], query['token'][0]


@patch('requests.post', return_value=n8n_ok())
class RegisterTests(AuthTestCase):
    def test_new_account_is_inactive_until_verified(self, post):
        self.assertEqual(self.register().status_code, 202)
        user = User.objects.get(email=EMAIL)
        self.assertFalse(user.is_active)
        self.assertEqual((user.first_name, user.last_name), ('Test', 'Student'))
        self.assertTrue(user.check_password(PASSWORD))
        self.assertTrue(UserPreference.objects.filter(user=user).exists())

    def test_verification_link_is_sent_through_n8n(self, post):
        self.register()

        args, kwargs = post.call_args
        self.assertEqual(args[0], N8N_ENV['N8N_SEND_EMAIL_URL'])
        self.assertEqual(kwargs['headers']['X-ANSE-Secret'], 'test-secret')
        self.assertEqual(kwargs['json']['to'], EMAIL)
        self.assertIn('/verify-email?', kwargs['json']['verify_url'])
        self.assertIn('timeout', kwargs)

    def test_email_is_stored_in_lowercase(self, post):
        self.register(email='Student@Example.COM')
        self.assertTrue(User.objects.filter(email=EMAIL).exists())

    def test_taken_email_gets_the_same_answer_and_changes_nothing(self, post):
        self.make_user()
        first = self.register(email='other@example.com')
        post.reset_mock()

        second = self.register(password='a-different-password-7')

        self.assertEqual(second.status_code, first.status_code)
        self.assertEqual(second.json(), first.json())
        self.assertEqual(User.objects.filter(email=EMAIL).count(), 1)
        self.assertTrue(User.objects.get(email=EMAIL).check_password(PASSWORD))
        post.assert_not_called()

    def test_registering_an_unverified_email_again_cannot_change_its_password(self, post):
        self.make_user(active=False)

        self.register(password='attacker-password-77')

        self.assertTrue(User.objects.get(email=EMAIL).check_password(PASSWORD))

    def test_weak_password_is_rejected(self, post):
        response = self.register(password='12345')

        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())
        self.assertFalse(User.objects.exists())

    def test_invalid_email_is_rejected(self, post):
        self.assertEqual(self.register(email='not-an-email').status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_non_string_fields_are_rejected(self, post):
        self.assertEqual(self.register(password=['x']).status_code, 400)
        self.assertEqual(self.register(email={'a': 1}).status_code, 400)

    def test_json_list_body_is_rejected(self, post):
        response = self.client.post('/api/auth/register/', [1, 2], content_type='application/json')
        self.assertEqual(response.status_code, 400)

    def test_failed_email_still_answers_the_same_so_user_can_resend(self, post):
        post.return_value = Mock(status_code=500)

        self.assertEqual(self.register().status_code, 202)
        self.assertTrue(User.objects.filter(email=EMAIL).exists())


@patch('requests.post', return_value=n8n_ok())
class VerifyEmailTests(AuthTestCase):
    def test_link_activates_the_account(self, post):
        self.register()
        uid, token = self.link_from(post)

        self.assertEqual(self.post('verify-email', {'uid': uid, 'token': token}).status_code, 200)
        self.assertTrue(User.objects.get(email=EMAIL).is_active)

    def test_link_works_only_once(self, post):
        self.register()
        uid, token = self.link_from(post)
        self.post('verify-email', {'uid': uid, 'token': token})

        self.assertEqual(self.post('verify-email', {'uid': uid, 'token': token}).status_code, 400)

    def test_tampered_token_is_rejected(self, post):
        self.register()
        uid, token = self.link_from(post)

        self.assertEqual(self.post('verify-email', {'uid': uid, 'token': token[:-1] + 'x'}).status_code, 400)
        self.assertFalse(User.objects.get(email=EMAIL).is_active)

    def test_another_users_token_is_rejected(self, post):
        self.register()
        _, token = self.link_from(post)
        self.register(email='other@example.com')
        other_uid, _ = self.link_from(post)

        self.assertEqual(self.post('verify-email', {'uid': other_uid, 'token': token}).status_code, 400)
        self.assertFalse(User.objects.get(email='other@example.com').is_active)

    def test_garbage_is_rejected(self, post):
        self.assertEqual(self.post('verify-email', {'uid': '!!!', 'token': 'x'}).status_code, 400)
        self.assertEqual(self.post('verify-email', {}).status_code, 400)

    def test_verifying_does_not_log_in(self, post):
        self.register()
        uid, token = self.link_from(post)

        response = self.post('verify-email', {'uid': uid, 'token': token})

        self.assertNotIn(ACCESS, response.cookies)


@patch('requests.post', return_value=n8n_ok())
class ResendTests(AuthTestCase):
    def test_unverified_account_gets_a_new_link(self, post):
        self.make_user(active=False)

        self.assertEqual(self.post('resend-verification', {'email': EMAIL}).status_code, 202)
        post.assert_called_once()

    def test_answer_does_not_reveal_whether_an_account_exists(self, post):
        self.make_user()

        verified = self.post('resend-verification', {'email': EMAIL})
        unknown = self.post('resend-verification', {'email': 'nobody@example.com'})

        self.assertEqual(verified.status_code, unknown.status_code)
        self.assertEqual(verified.json(), unknown.json())
        post.assert_not_called()

    def test_emails_per_address_are_capped_silently(self, post):
        self.make_user(active=False)

        replies = [self.post('resend-verification', {'email': EMAIL}) for _ in range(5)]

        self.assertEqual(post.call_count, 3)
        self.assertEqual({reply.status_code for reply in replies}, {202})


class LoginTests(AuthTestCase):
    def login(self, email=EMAIL, password=PASSWORD):
        return self.post('login', {'email': email, 'password': password})

    def test_correct_password_sets_httponly_cookies(self):
        self.make_user()

        response = self.login()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['user']['email'], EMAIL)
        for name in (ACCESS, REFRESH):
            self.assertTrue(response.cookies[name]['httponly'])
            self.assertEqual(response.cookies[name]['samesite'], 'Lax')
        self.assertNotIn(response.cookies[ACCESS].value, response.content.decode())

    def test_email_is_case_insensitive(self):
        self.make_user()
        self.assertEqual(self.login(email='Student@Example.com').status_code, 200)

    def test_wrong_password_and_unknown_email_look_identical(self):
        self.make_user()

        wrong = self.login(password='wrong-password-1')
        unknown = self.login(email='nobody@example.com')

        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(unknown.status_code, 401)
        self.assertEqual(wrong.json(), unknown.json())
        self.assertNotIn(ACCESS, wrong.cookies)

    def test_unverified_account_with_correct_password_is_told_to_verify(self):
        self.make_user(active=False)

        response = self.login()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['code'], 'email_not_verified')
        self.assertNotIn(ACCESS, response.cookies)

    def test_unverified_account_with_wrong_password_reveals_nothing(self):
        self.make_user(active=False)
        self.assertEqual(self.login(password='wrong-password-1').status_code, 401)

    def test_google_account_cannot_log_in_with_a_password(self):
        user = User(username='google_123', email=EMAIL)
        user.set_unusable_password()
        user.save()

        self.assertEqual(self.login().status_code, 401)

    def test_stale_session_cookie_does_not_block_logging_in(self):
        self.make_user()
        self.client.cookies[ACCESS] = 'expired-garbage'

        self.assertEqual(self.login().status_code, 200)

    def test_missing_fields_are_rejected(self):
        self.assertEqual(self.post('login', {}).status_code, 400)
        self.assertEqual(self.post('login', {'email': EMAIL, 'password': ['x']}).status_code, 400)


class SessionTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()

    def login(self):
        return self.post('login', {'email': EMAIL, 'password': PASSWORD})

    def test_me_needs_a_session(self):
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_me_returns_the_logged_in_user(self):
        self.login()

        response = self.client.get('/api/auth/me/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['user']['email'], EMAIL)

    def test_garbage_session_cookie_gets_401(self):
        self.client.cookies[ACCESS] = 'garbage'
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_deactivated_user_loses_access(self):
        self.login()
        User.objects.filter(pk=self.user.pk).update(is_active=False)

        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_refresh_issues_new_cookies(self):
        self.login()
        del self.client.cookies[ACCESS]

        response = self.post('refresh')

        self.assertEqual(response.status_code, 200)
        self.assertIn(ACCESS, response.cookies)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 200)

    def test_used_refresh_token_cannot_be_replayed(self):
        old = self.login().cookies[REFRESH].value
        self.post('refresh')
        self.client.cookies[REFRESH] = old

        self.assertEqual(self.post('refresh').status_code, 401)

    def test_refresh_without_a_cookie_gets_401(self):
        self.assertEqual(self.post('refresh').status_code, 401)

    def test_refresh_fails_for_a_deactivated_user(self):
        self.login()
        User.objects.filter(pk=self.user.pk).update(is_active=False)

        self.assertEqual(self.post('refresh').status_code, 401)

    def test_logout_clears_cookies_and_kills_the_refresh_token(self):
        old = self.login().cookies[REFRESH].value

        response = self.post('logout')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.cookies[ACCESS].value, '')
        self.assertEqual(response.cookies[REFRESH].value, '')
        self.client.cookies[REFRESH] = old
        self.assertEqual(self.post('refresh').status_code, 401)

    def test_logout_works_without_a_session(self):
        self.assertEqual(self.post('logout').status_code, 200)

    def test_blacklist_tables_have_row_level_security_on(self):
        with connection.cursor() as cursor:
            for table in ('token_blacklist_outstandingtoken', 'token_blacklist_blacklistedtoken'):
                cursor.execute('SELECT relrowsecurity FROM pg_class WHERE oid = %s::regclass', [table])
                self.assertTrue(cursor.fetchone()[0], table)


@patch('requests.post')
class GoogleSessionTests(AuthTestCase):
    VERIFIED = {'valid': True, 'google_id': '123', 'email': EMAIL, 'given_name': 'Test', 'family_name': 'Student'}

    def test_google_sign_in_starts_a_session(self, post):
        post.return_value = n8n_ok(self.VERIFIED)

        response = self.post('google', {'credential': 'token'})

        self.assertTrue(response.cookies[ACCESS]['httponly'])
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 200)

    def test_deactivated_google_account_is_refused(self, post):
        post.return_value = n8n_ok(self.VERIFIED)
        User.objects.create(username='google_123', email=EMAIL, is_active=False)

        response = self.post('google', {'credential': 'token'})

        self.assertEqual(response.status_code, 403)
        self.assertNotIn(ACCESS, response.cookies)


class RateLimitTests(AuthTestCase):
    def test_login_attempts_per_email_are_limited(self):
        self.make_user()
        for _ in range(10):
            self.post('login', {'email': EMAIL, 'password': 'wrong-password-1'})

        response = self.post('login', {'email': EMAIL, 'password': PASSWORD})

        self.assertEqual(response.status_code, 429)
        self.assertNotIn(ACCESS, response.cookies)

    def test_email_limit_ignores_letter_case(self):
        for attempt in range(10):
            email = EMAIL.upper() if attempt % 2 else EMAIL
            self.post('login', {'email': email, 'password': 'wrong-password-1'})

        self.assertEqual(self.post('login', {'email': EMAIL, 'password': 'x'}).status_code, 429)

    def test_login_attempts_per_ip_are_limited_across_emails(self):
        for number in range(20):
            self.post('login', {'email': f'user{number}@example.com', 'password': 'x'})

        self.assertEqual(self.post('login', {'email': 'another@example.com', 'password': 'x'}).status_code, 429)

    def test_one_address_being_limited_does_not_block_another(self):
        for _ in range(10):
            self.post('login', {'email': EMAIL, 'password': 'x'})

        self.assertEqual(self.post('login', {'email': 'other@example.com', 'password': 'x'}).status_code, 401)

    @patch('requests.post', return_value=n8n_ok())
    def test_registrations_per_ip_are_limited(self, post):
        for number in range(20):
            self.register(email=f'user{number}@example.com')

        self.assertEqual(self.register(email='another@example.com').status_code, 429)

    @patch('requests.post', return_value=n8n_ok())
    def test_google_checks_per_ip_are_limited(self, post):
        post.return_value = Mock(status_code=401)
        for _ in range(30):
            self.post('google', {'credential': 'junk'})
        calls_before = post.call_count

        self.assertEqual(self.post('google', {'credential': 'junk'}).status_code, 429)
        self.assertEqual(post.call_count, calls_before)
