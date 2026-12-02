"""
Two badges described sample data rather than a rule anyone could check: "Week
Streak" asked for 12 days, and "Dedicated" said "Study every day".
"""

from django.db import migrations

DESCRIPTIONS = {
    'week-streak': ('7-day study streak', '12-day study streak'),
    'dedicated': ('30-day study streak', 'Study every day'),
}


def update(apps, schema_editor):
    Achievement = apps.get_model('progress', 'Achievement')
    for code, (new, _old) in DESCRIPTIONS.items():
        Achievement.objects.filter(code=code).update(description=new)


def restore(apps, schema_editor):
    Achievement = apps.get_model('progress', 'Achievement')
    for code, (_new, old) in DESCRIPTIONS.items():
        Achievement.objects.filter(code=code).update(description=old)


class Migration(migrations.Migration):

    dependencies = [
        ('progress', '0003_match_subject_and_timer_pages'),
    ]

    operations = [
        migrations.RunPython(update, restore),
    ]
