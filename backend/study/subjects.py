"""
Keeps a Subject row for each subject a student has, so activity and badges can
point at something real.

TEMPORARY: the subject's modules, flashcards and Q&A are still saved only in the
browser (see anse/frontend/src/subjectStore.js) until the study API is built.
"""

from django.db import IntegrityError, transaction

from .models import Subject

MAX_LINK_CHARS = 100
MAX_NAME_CHARS = 100
MAX_ICON_CHARS = 20
MAX_COLOR_CHARS = 100


class InvalidSubject(ValueError):
    pass


def remember_subject(user, link_id, name='', icon=None, color=None):
    """
    Finds or creates the student's subject, and returns it.

    The browser allows two subjects with one name but the database doesn't, so a
    second one shares the first one's row. A blank name never erases a saved one.
    """
    if not isinstance(link_id, str) or not link_id or len(link_id) > MAX_LINK_CHARS:
        raise InvalidSubject
    if not isinstance(name, str):
        raise InvalidSubject
    for value in (icon, color):
        if value is not None and not isinstance(value, str):
            raise InvalidSubject
    name = name.strip()[:MAX_NAME_CHARS]
    # Only what was sent: recording a session has no icon or color, and mustn't blank them
    changes = {}
    if icon is not None:
        changes['icon'] = icon[:MAX_ICON_CHARS]
    if color is not None:
        changes['color'] = color[:MAX_COLOR_CHARS]

    mine = Subject.objects.filter(user=user)
    subject = mine.filter(link_id=link_id).first()
    if not subject and name:
        subject = mine.filter(name=name).first()

    if not subject:
        try:
            with transaction.atomic():
                return Subject.objects.create(user=user, link_id=link_id, name=name, **changes)
        except IntegrityError:  # The same subject arrived twice at once
            return mine.filter(link_id=link_id).first() or mine.get(name=name)

    if name and name != subject.name and not mine.filter(name=name).exists():
        changes['name'] = name
    if changes:
        for field, value in changes.items():
            setattr(subject, field, value)
        subject.save(update_fields=list(changes))
    return subject
