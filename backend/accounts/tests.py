import os
from unittest.mock import Mock, patch

import requests
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError
from django.test import TestCase

from .models import UserPreference, UserProfile


class UserPreferenceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')

    def test_pomodoro_defaults_to_25_minutes(self):
        self.assertEqual(UserPreference.objects.create(user=self.user).pomodoro_minutes, 25)

    def test_pomodoro_above_the_page_limit_is_rejected(self):
        with self.assertRaises(IntegrityError):
            UserPreference.objects.create(user=self.user, pomodoro_minutes=181)

    def test_pomodoro_of_zero_is_rejected(self):
        with self.assertRaises(IntegrityError):
            UserPreference.objects.create(user=self.user, pomodoro_minutes=0)


N8N_ENV = {
    'N8N_GOOGLE_VERIFY_URL': 'https://n8n.example.com/webhook/anse/google-register',
    'N8N_WEBHOOK_SECRET': 'test-secret',
}
VERIFIED = {
    'valid': True,
    'google_id': '1234567890',
    'email': 'student@example.com',
    'name': 'Test Student',
    'given_name': 'Test',
    'family_name': 'Student',
    'picture': 'https://example.com/photo.png',
}


def n8n_reply(status_code, body=None):
    reply = Mock(status_code=status_code)
    reply.json.return_value = body if body is not None else {}
    return reply


@patch.dict(os.environ, N8N_ENV)
class GoogleSignInTests(TestCase):
    """POST /api/auth/google/. Only the HTTP call to n8n is faked."""

    def setUp(self):
        cache.clear()

    def sign_in(self, body=None):
        return self.client.post(
            '/api/auth/google/',
            body if body is not None else {'credential': 'google-token'},
            content_type='application/json',
        )

    @patch('requests.post')
    def test_first_sign_in_creates_the_account(self, post):
        post.return_value = n8n_reply(200, VERIFIED)

        response = self.sign_in()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['created'])
        self.assertEqual(response.json()['user']['email'], 'student@example.com')
        self.assertEqual(response.json()['user']['name'], 'Test Student')
        user = get_user_model().objects.get(email='student@example.com')
        self.assertEqual((user.first_name, user.last_name), ('Test', 'Student'))
        self.assertEqual(user.profile.avatar_url, 'https://example.com/photo.png')
        self.assertTrue(UserPreference.objects.filter(user=user).exists())

    @patch('requests.post')
    def test_google_accounts_cannot_log_in_with_a_password(self, post):
        post.return_value = n8n_reply(200, VERIFIED)

        self.sign_in()

        user = get_user_model().objects.get(email='student@example.com')
        self.assertFalse(user.has_usable_password())

    @patch('requests.post')
    def test_second_sign_in_reuses_the_account(self, post):
        post.return_value = n8n_reply(200, VERIFIED)

        self.sign_in()
        response = self.sign_in()

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['created'])
        self.assertEqual(get_user_model().objects.filter(email='student@example.com').count(), 1)

    @patch('requests.post')
    def test_same_email_with_another_google_id_is_not_merged(self, post):
        existing = get_user_model().objects.create_user('admin', 'student@example.com', 'pw')
        post.return_value = n8n_reply(200, VERIFIED)

        response = self.sign_in()

        self.assertTrue(response.json()['created'])
        self.assertFalse(UserProfile.objects.filter(user=existing).exists())
        existing.refresh_from_db()
        self.assertTrue(existing.check_password('pw'))

    @patch('requests.post')
    def test_token_and_secret_are_sent_to_n8n(self, post):
        post.return_value = n8n_reply(200, VERIFIED)

        self.sign_in()

        args, kwargs = post.call_args
        self.assertEqual(args[0], N8N_ENV['N8N_GOOGLE_VERIFY_URL'])
        self.assertEqual(kwargs['json'], {'credential': 'google-token'})
        self.assertEqual(kwargs['headers']['X-ANSE-Secret'], 'test-secret')
        self.assertIn('timeout', kwargs)

    @patch('requests.post')
    def test_oversized_picture_url_does_not_break_sign_in(self, post):
        post.return_value = n8n_reply(200, {**VERIFIED, 'picture': 'https://example.com/' + 'a' * 300})

        response = self.sign_in()

        self.assertEqual(response.status_code, 200)
        user = get_user_model().objects.get(email='student@example.com')
        self.assertEqual(user.profile.avatar_url, '')

    @patch('requests.post')
    def test_rejected_token_returns_401_without_an_account(self, post):
        post.return_value = n8n_reply(401, {'valid': False, 'error': 'invalid_token'})

        response = self.sign_in()

        self.assertEqual(response.status_code, 401)
        self.assertFalse(get_user_model().objects.exists())

    @patch('requests.post')
    def test_google_outage_returns_503(self, post):
        post.return_value = n8n_reply(503, {'valid': False, 'error': 'verification_unavailable'})

        self.assertEqual(self.sign_in().status_code, 503)

    @patch('requests.post')
    def test_wrong_webhook_secret_returns_503_not_401(self, post):
        # n8n's 403 is our misconfiguration, not the student's bad token.
        post.return_value = n8n_reply(403)

        self.assertEqual(self.sign_in().status_code, 503)

    @patch('requests.post', side_effect=requests.ConnectionError('n8n down'))
    def test_n8n_unreachable_returns_503(self, post):
        self.assertEqual(self.sign_in().status_code, 503)

    @patch('requests.post')
    def test_200_without_valid_true_creates_nothing(self, post):
        post.return_value = n8n_reply(200, {'email': 'student@example.com', 'google_id': '1'})

        self.assertEqual(self.sign_in().status_code, 503)
        self.assertFalse(get_user_model().objects.exists())

    @patch('requests.post')
    def test_200_without_google_id_creates_nothing(self, post):
        post.return_value = n8n_reply(200, {'valid': True, 'email': 'student@example.com'})

        self.assertEqual(self.sign_in().status_code, 503)
        self.assertFalse(get_user_model().objects.exists())

    @patch('requests.post')
    def test_non_json_reply_returns_503(self, post):
        reply = n8n_reply(200)
        reply.json.side_effect = ValueError('not json')
        post.return_value = reply

        self.assertEqual(self.sign_in().status_code, 503)

    @patch('requests.post')
    def test_json_list_reply_returns_503(self, post):
        post.return_value = n8n_reply(200, [VERIFIED])

        self.assertEqual(self.sign_in().status_code, 503)
        self.assertFalse(get_user_model().objects.exists())

    @patch('requests.post')
    def test_missing_token_returns_400_without_calling_n8n(self, post):
        self.assertEqual(self.sign_in({}).status_code, 400)
        post.assert_not_called()

    @patch('requests.post')
    def test_non_string_token_returns_400_without_calling_n8n(self, post):
        self.assertEqual(self.sign_in({'credential': {'a': 1}}).status_code, 400)
        post.assert_not_called()

    @patch('requests.post')
    def test_oversized_token_returns_400_without_calling_n8n(self, post):
        self.assertEqual(self.sign_in({'credential': 'x' * 5000}).status_code, 400)
        post.assert_not_called()

    @patch('requests.post')
    def test_missing_configuration_returns_503_without_calling_n8n(self, post):
        with patch.dict(os.environ, {'N8N_WEBHOOK_SECRET': ''}):
            self.assertEqual(self.sign_in().status_code, 503)
        post.assert_not_called()
