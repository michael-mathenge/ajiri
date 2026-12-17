import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import CVWorkspace, Skill
from .test_cv_extraction import SAMPLE
from .upload_fixtures import doc_bytes, text_pdf_bytes

ROOT = '/api/profiles/me/'


def reviewed(**overrides):
    content = {
        'schema_version': 1,
        'contact': {'name': 'Jane Mwangi', 'email': 'old-address@example.invalid', 'phone': '+254712345678', 'location': 'Nairobi, Kenya'},
        'headline': 'Senior Accountant', 'summary': 'Accountant with seven years in audit.',
        'skills': ['ms excel', 'QuickBooks', 'Taxation'],
        'employment': [{'title': 'Senior Accountant', 'organisation': 'Acme Ltd', 'start': '2020-01',
                        'end': '', 'current': True, 'description': '', 'achievements': ['Led payroll']}],
    }
    content.update(overrides)
    return content


class OnboardingTests(TestCase):
    def setUp(self):
        cache.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        setting = override_settings(MEDIA_ROOT=self.temp.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.user = get_user_model().objects.create_user(email='seeker@example.invalid', password='test-only')
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def upload(self, name, data):
        return self.client.post(ROOT + 'cv-import/', {'cv_file': SimpleUploadedFile(name, data)}, format='multipart')

    def test_new_account_is_not_ready_and_profile_reports_it(self):
        status = self.client.get(ROOT + 'onboarding/')
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.data['missing'], ['full_name', 'location', 'headline', 'skills'])
        self.assertFalse(status.data['is_ready'])
        self.assertEqual(status['Cache-Control'], 'private, no-store')
        self.assertFalse(self.client.get(ROOT).data['onboarding']['is_ready'])

    def test_import_returns_a_proposal_and_saves_only_the_file(self):
        response = self.upload('my cv.pdf', text_pdf_bytes(SAMPLE))
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response['Cache-Control'], 'private, no-store')
        self.assertEqual(response.data['content']['contact']['name'], 'Jane Wanjiku Mwangi')
        self.assertIn('review', response.data)
        self.user.refresh_from_db()
        profile = self.user.profile
        self.assertTrue(profile.cv_file.name.endswith('.pdf'))
        self.assertNotIn('my cv', profile.cv_file.name)
        # Nothing extracted is saved until the seeker confirms.
        self.assertEqual((self.user.full_name, profile.headline, profile.skills.count()), ('', '', 0))
        self.assertFalse(CVWorkspace.objects.exists())

    def test_unreadable_files_are_kept_but_explained(self):
        scanned = self.upload('scan.pdf', text_pdf_bytes([]))
        self.assertEqual((scanned.status_code, scanned.data['code']), (422, 'no_text'))
        legacy = self.upload('old.doc', doc_bytes())
        self.assertEqual((legacy.status_code, legacy.data['code']), (422, 'unsupported_type'))
        self.user.profile.refresh_from_db()
        self.assertTrue(self.user.profile.cv_file)

    def test_invalid_upload_is_rejected_before_storage(self):
        response = self.upload('cv.txt', b'plain text')
        self.assertEqual(response.status_code, 400)
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.cv_file)

    def test_confirming_fills_profile_and_cv_builder_and_marks_ready(self):
        response = self.client.post(ROOT + 'onboarding/', {'content': reviewed()}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data['is_ready'])
        self.assertIsNotNone(response.data['completed_at'])
        self.user.refresh_from_db()
        profile = self.user.profile
        self.assertEqual((self.user.full_name, self.user.phone_number, profile.location, profile.headline),
                         ('Jane Mwangi', '+254712345678', 'Nairobi, Kenya', 'Senior Accountant'))
        self.assertEqual(sorted(profile.skills.values_list('name', flat=True)),
                         ['Microsoft Excel', 'QuickBooks', 'Taxation'])
        workspace = CVWorkspace.objects.get(profile=profile)
        self.assertEqual(workspace.content['employment'][0]['organisation'], 'Acme Ltd')
        self.assertEqual(workspace.content['contact']['email'], 'seeker@example.invalid')

    def test_incomplete_profile_is_saved_but_not_ready(self):
        response = self.client.post(ROOT + 'onboarding/', {'content': reviewed(skills=['Sage', 'Excel'])},
                                    format='json')
        self.assertEqual(response.data['missing'], ['skills'])
        self.assertIsNone(response.data['completed_at'])

    def test_completion_time_survives_later_edits_and_skills_reuse_rows(self):
        Skill.objects.create(name='Microsoft Excel')
        first = self.client.post(ROOT + 'onboarding/', {'content': reviewed()}, format='json').data
        again = self.client.post(ROOT + 'onboarding/', {'content': reviewed(headline='Finance Lead')},
                                 format='json').data
        self.assertEqual(first['completed_at'], again['completed_at'])
        self.assertEqual(Skill.objects.filter(name__iexact='microsoft excel').count(), 1)

    def test_sections_not_sent_keep_existing_cv_builder_entries(self):
        self.client.post(ROOT + 'onboarding/', {'content': reviewed()}, format='json')
        scratch = reviewed(headline='Finance Lead')
        del scratch['employment']
        response = self.client.post(ROOT + 'onboarding/', {'content': scratch}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        workspace = CVWorkspace.objects.get(profile=self.user.profile)
        self.assertEqual(workspace.content['headline'], 'Finance Lead')
        self.assertEqual(workspace.content['employment'][0]['organisation'], 'Acme Ltd')

    def test_invalid_reviewed_content_is_rejected(self):
        bad = reviewed(employment=[{'title': 'X', 'organisation': 'Y', 'start': '2021-05', 'end': '2020-01'}])
        response = self.client.post(ROOT + 'onboarding/', {'content': bad}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(CVWorkspace.objects.exists())
        response = self.client.post(ROOT + 'onboarding/', {'content': reviewed(), 'extra': 1}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_anonymous_requests_are_refused(self):
        anonymous = APIClient()
        self.assertEqual(anonymous.get(ROOT + 'onboarding/').status_code, 401)
        self.assertEqual(anonymous.post(ROOT + 'cv-import/', {}, format='multipart').status_code, 401)
