"""
study — what a student studies: subjects, the modules inside them, and each
module's uploaded materials and flashcards / Q&A items.

Ownership flows downward: User → Subject → Module → StudyMaterial / MaterialItem.
Only Subject stores the user; everything below reaches the owner through its
parent, so ownership is never stored twice.

This matches the Dashboard and Subject pages. Counts like "study materials" on a
subject card are computed, never stored.
"""

from uuid import uuid4

from django.conf import settings
from django.db import models
from django.db.models import Q


def new_link_id():
    return uuid4().hex


class Subject(models.Model):
    """A course the student is studying, e.g. "Math" or "Chemistry"."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subjects',
    )
    # The <id> in the /subject/<id> link. Users can open a link with any text in it
    link_id = models.CharField(max_length=100, default=new_link_id)
    # Blank is allowed: a subject opened from a link may not be named yet ("Untitled subject")
    name = models.CharField(max_length=100, blank=True)
    icon = models.CharField(max_length=20, blank=True)  # An emoji typed by the user
    color = models.CharField(max_length=100, blank=True)  # The card's Tailwind gradient classes
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        constraints = [
            # A student can't have two subjects with the same name (unnamed ones don't count)
            models.UniqueConstraint(
                fields=['user', 'name'],
                condition=~Q(name=''),
                name='unique_subject_per_user',
            ),
            models.UniqueConstraint(fields=['user', 'link_id'], name='unique_subject_link_per_user'),
        ]

    def __str__(self):
        return self.name or 'Untitled subject'


class Module(models.Model):
    """A lesson inside a subject. Its date on the page is created_at."""

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='modules')
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return self.name


class StudyMaterial(models.Model):
    """A file uploaded to a module (the Materials tab), e.g. a PPT or PDF."""

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=255)  # The file's name
    # A URL to storage, not the file itself. Blank until file storage exists
    file_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class MaterialItem(models.Model):
    """
    One flashcard (front → back) or Q&A pair (question → answer) in a module.
    Both share the same shape, so item_type tells them apart.
    """

    class ItemType(models.TextChoices):
        FLASHCARD = 'flashcard', 'Flashcard'
        QA = 'qa', 'Q&A'

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='items')
    item_type = models.CharField(max_length=20, choices=ItemType.choices)
    prompt = models.TextField()  # Flashcard front / question
    answer = models.TextField()  # Flashcard back / answer
    position = models.PositiveIntegerField(default=0)  # Display order inside the module
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['module', 'position', 'created_at']

    def __str__(self):
        return self.prompt[:50]
