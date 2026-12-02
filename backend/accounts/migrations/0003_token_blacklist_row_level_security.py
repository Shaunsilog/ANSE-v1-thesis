from django.db import migrations


class Migration(migrations.Migration):
    """
    The JWT logout tables come from djangorestframework-simplejwt, so its migrations
    create them with row-level security off. Without this, Supabase's public API roles
    could read and write them. Django connects as the table owner, so it isn't affected.
    """

    dependencies = [
        ('accounts', '0002_match_subject_and_timer_pages'),
        ('token_blacklist', '0013_alter_blacklistedtoken_options_and_more'),
    ]

    operations = [
        migrations.RunSQL(
            'ALTER TABLE token_blacklist_outstandingtoken ENABLE ROW LEVEL SECURITY;'
            'ALTER TABLE token_blacklist_blacklistedtoken ENABLE ROW LEVEL SECURITY;',
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
