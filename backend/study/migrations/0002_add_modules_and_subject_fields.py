"""
Matches the study tables to the Dashboard and Subject pages:
- Subject gains link_id, icon and color, and its name can be blank
- New Module table between Subject and its contents
- StudyMaterial is now only an uploaded file in a module
- MaterialItem now belongs directly to a module, as a flashcard or a Q&A pair

The new required module columns have no default on purpose. The tables were empty
when this was written, and on a database that has rows the migration should stop
with an error, because those rows need a decision about which module they go in.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import study.models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('study', '0001_initial'),
    ]

    operations = [
        # Subject
        migrations.RemoveConstraint(model_name='subject', name='unique_subject_per_user'),
        migrations.AddField(
            model_name='subject',
            name='link_id',
            field=models.CharField(default=study.models.new_link_id, max_length=100),
        ),
        migrations.AddField(
            model_name='subject',
            name='icon',
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name='subject',
            name='color',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AlterField(
            model_name='subject',
            name='name',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddConstraint(
            model_name='subject',
            constraint=models.UniqueConstraint(
                condition=models.Q(('name', ''), _negated=True),
                fields=('user', 'name'),
                name='unique_subject_per_user',
            ),
        ),
        migrations.AddConstraint(
            model_name='subject',
            constraint=models.UniqueConstraint(fields=('user', 'link_id'), name='unique_subject_link_per_user'),
        ),

        # Module
        migrations.CreateModel(
            name='Module',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('subject', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='modules', to='study.subject')),
            ],
            options={'ordering': ['created_at', 'id']},
        ),
        # Django creates tables with row-level security off, but every other public table
        # has it on. Without this, Supabase's public API roles could read and write this table.
        # Django connects as the table owner, so its own queries aren't affected.
        migrations.RunSQL(
            'ALTER TABLE study_module ENABLE ROW LEVEL SECURITY;',
            reverse_sql=migrations.RunSQL.noop,
        ),

        # StudyMaterial
        migrations.RemoveField(model_name='studymaterial', name='subject'),
        migrations.RemoveField(model_name='studymaterial', name='material_type'),
        migrations.AddField(
            model_name='studymaterial',
            name='module',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='materials', to='study.module'),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='studymaterial',
            name='title',
            field=models.CharField(max_length=255),
        ),

        # MaterialItem
        migrations.RemoveField(model_name='materialitem', name='material'),
        migrations.AddField(
            model_name='materialitem',
            name='module',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='study.module'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='materialitem',
            name='item_type',
            field=models.CharField(choices=[('flashcard', 'Flashcard'), ('qa', 'Q&A')], max_length=20),
            preserve_default=False,
        ),
        migrations.AlterModelOptions(
            name='materialitem',
            options={'ordering': ['module', 'position', 'created_at']},
        ),
    ]
