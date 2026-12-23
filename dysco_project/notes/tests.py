import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Note


class NoteApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('rohit', password='pw12345!')
        self.client.login(username='rohit', password='pw12345!')

    def post(self, body):
        return self.client.post(reverse('api_add_note'), data=json.dumps(body), content_type='application/json')

    def test_save_note(self):
        r = self.post({'title': 'Summary: test', 'content': 'hello'})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Note.objects.get().user, self.user)

    def test_requires_title_and_login(self):
        self.assertEqual(self.post({'title': ' ', 'content': 'x'}).status_code, 400)
        self.client.logout()
        self.assertEqual(self.post({'title': 'a'}).status_code, 401)

    def test_notes_page_has_make_quiz_button(self):
        n = Note.objects.create(user=self.user, title='T', content='c')
        r = self.client.get(reverse('notes_list'))
        self.assertContains(r, f"{reverse('generate_quiz')}?note={n.id}")
