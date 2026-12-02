"""Who can use the chat endpoint, and how often. Only the model service call is faked."""

from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase

PASSWORD = 'correct-horse-battery-9'


def model_reply():
    reply = Mock(status_code=200)
    reply.json.return_value = {'reply': 'Hello!'}
    return reply


@patch('requests.post', return_value=model_reply())
class ChatAccessTests(TestCase):
    def setUp(self):
        cache.clear()

    def log_in(self, email):
        get_user_model().objects.create_user(email, email, PASSWORD)
        self.client.post(
            '/api/auth/login/',
            {'email': email, 'password': PASSWORD},
            content_type='application/json',
        )

    def chat(self):
        return self.client.post('/api/chat/', {'message': 'hi'}, content_type='application/json')

    def test_chat_needs_a_login(self, post):
        self.assertEqual(self.chat().status_code, 401)
        post.assert_not_called()

    def test_logged_in_user_can_chat(self, post):
        self.log_in('student@example.com')

        response = self.chat()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['reply'], 'Hello!')

    def test_each_user_is_limited_per_minute(self, post):
        self.log_in('student@example.com')
        for _ in range(20):
            self.chat()
        calls_before = post.call_count

        self.assertEqual(self.chat().status_code, 429)
        self.assertEqual(post.call_count, calls_before)

    def test_one_users_limit_does_not_affect_another(self, post):
        self.log_in('student@example.com')
        for _ in range(20):
            self.chat()
        self.client.cookies.clear()
        self.log_in('other@example.com')

        self.assertEqual(self.chat().status_code, 200)
