"""
Seeds the achievement catalog with the badges shown on the Account page
(anse/frontend/src/components/account.jsx). Safe to re-run: existing codes
are updated, not duplicated.
"""

from django.db import migrations

ACHIEVEMENTS = [
    ('first-subject', '🏆', 'First Subject', 'Created your first subject'),
    ('week-streak', '🔥', 'Week Streak', '12-day study streak'),
    ('book-worm', '📚', 'Book Worm', '100 flashcards created'),
    ('time-master', '⏱️', 'Time Master', '25 hours of study time'),
    ('perfect-score', '🎯', 'Perfect Score', 'Got 100% on a test'),
    ('dedicated', '💪', 'Dedicated', 'Study every day'),
    ('smart-learner', '🧠', 'Smart Learner', 'Used AI assistant 50 times'),
    ('progress', '📈', 'Progress', 'Improved by 20%'),
]


def seed(apps, schema_editor):
    Achievement = apps.get_model('progress', 'Achievement')
    for code, icon, title, description in ACHIEVEMENTS:
        Achievement.objects.update_or_create(
            code=code,
            defaults={'icon': icon, 'title': title, 'description': description},
        )


def unseed(apps, schema_editor):
    Achievement = apps.get_model('progress', 'Achievement')
    Achievement.objects.filter(code__in=[a[0] for a in ACHIEVEMENTS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('progress', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
