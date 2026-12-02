"""
chat — saved ANSE AI conversations.

Roles use the model service's names ("user" / "assistant") so history can
be sent to MODEL/server.py without converting. The system prompt is never
stored here — it lives only in MODEL/AGENT/agent.py.
"""

from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """One chat thread between a user and ANSE AI."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations',
    )
    title = models.CharField(max_length=200, default='New Chat')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return self.title


class Message(models.Model):
    """A single turn in a conversation."""

    class Role(models.TextChoices):
        USER = 'user', 'User'
        ASSISTANT = 'assistant', 'ANSE AI'

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            # Loading a conversation = all its messages in time order
            models.Index(fields=['conversation', 'created_at'], name='message_convo_created_idx'),
        ]

    def __str__(self):
        return f'{self.role}: {self.content[:50]}'
