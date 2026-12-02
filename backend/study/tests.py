from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection
from django.test import TestCase

from .models import MaterialItem, Module, StudyMaterial, Subject


class StudySchemaTests(TestCase):
    def test_subject_name_unique_per_user(self):
        user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')
        Subject.objects.create(user=user, name='Math')
        with self.assertRaises(IntegrityError):
            Subject.objects.create(user=user, name='Math')

    def test_two_users_can_share_a_subject_name(self):
        User = get_user_model()
        Subject.objects.create(user=User.objects.create_user('a', 'a@example.com', 'pw'), name='Math')
        Subject.objects.create(user=User.objects.create_user('b', 'b@example.com', 'pw'), name='Math')
        self.assertEqual(Subject.objects.filter(name='Math').count(), 2)

    def test_a_user_can_have_several_unnamed_subjects(self):
        user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')
        Subject.objects.create(user=user, link_id='first')
        Subject.objects.create(user=user, link_id='second')
        self.assertEqual(Subject.objects.filter(user=user, name='').count(), 2)

    def test_subject_link_unique_per_user(self):
        user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')
        Subject.objects.create(user=user, name='Math', link_id='biology-101')
        with self.assertRaises(IntegrityError):
            Subject.objects.create(user=user, name='Science', link_id='biology-101')

    def test_subject_gets_its_own_link_by_default(self):
        user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')
        first = Subject.objects.create(user=user, name='Math')
        second = Subject.objects.create(user=user, name='Science')
        self.assertTrue(first.link_id)
        self.assertNotEqual(first.link_id, second.link_id)

    def test_deleting_a_subject_deletes_its_modules_and_their_contents(self):
        user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')
        subject = Subject.objects.create(user=user, name='Biology', icon='🔬', color='bg-gradient-to-br')
        module = Module.objects.create(subject=subject, name='Cells')
        StudyMaterial.objects.create(module=module, title='cells.pdf')
        MaterialItem.objects.create(
            module=module,
            item_type=MaterialItem.ItemType.FLASHCARD,
            prompt='What is a cell?',
            answer='The basic unit of life',
        )

        subject.delete()

        self.assertFalse(Module.objects.exists())
        self.assertFalse(StudyMaterial.objects.exists())
        self.assertFalse(MaterialItem.objects.exists())

    def test_module_contents_stay_in_their_own_module(self):
        user = get_user_model().objects.create_user('student', 'student@example.com', 'pw')
        subject = Subject.objects.create(user=user, name='Biology')
        cells = Module.objects.create(subject=subject, name='Cells')
        genetics = Module.objects.create(subject=subject, name='Genetics')
        MaterialItem.objects.create(module=cells, item_type=MaterialItem.ItemType.QA, prompt='Q', answer='A')

        self.assertEqual(cells.items.count(), 1)
        self.assertEqual(genetics.items.count(), 0)

    def test_module_table_is_protected_from_public_supabase_access(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT relrowsecurity FROM pg_class WHERE oid = 'study_module'::regclass")
            self.assertTrue(cursor.fetchone()[0])
