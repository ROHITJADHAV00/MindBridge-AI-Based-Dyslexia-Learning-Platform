import json
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Card


class FlashcardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('rohit', password='pw12345!')
        self.other = User.objects.create_user('sam', password='pw12345!')
        self.client.login(username='rohit', password='pw12345!')
        Card.objects.create(user=self.user, name='Apple', image_url='https://x.test/a.jpg')
        Card.objects.create(user=self.other, name='Secret', image_url='https://x.test/s.jpg')

    def test_pages(self):
        for name in ['flashcards_list', 'flashcard_games', 'object_detector', 'add_flashcard']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_games_page_only_contains_own_cards(self):
        r = self.client.get(reverse('flashcard_games'))
        self.assertContains(r, 'Apple')
        self.assertNotContains(r, 'Secret')

    def test_add_form_has_image_finder(self):
        self.assertContains(self.client.get(reverse('add_flashcard')), 'findImageBtn')

    @override_settings(UNSPLASH_ID='')
    def test_image_without_key(self):
        r = self.client.get(reverse('card_image', args=['dog']))
        self.assertEqual(r.status_code, 503)
        self.assertIn('UNSPLASH_ID', r.json()['message'])

    @override_settings(UNSPLASH_ID='u' * 20)
    @mock.patch('flashcards.views.requests.get')
    def test_image_success_and_empty(self, get):
        resp = mock.Mock(ok=True, status_code=200)
        resp.json.return_value = {'results': [{'urls': {'regular': 'https://img.test/dog.jpg'}}]}
        get.return_value = resp
        r = self.client.get(reverse('card_image', args=['dog']))
        self.assertEqual(r.json()['url'], 'https://img.test/dog.jpg')
        self.assertEqual(get.call_args.kwargs['headers']['Authorization'], 'Client-ID ' + 'u' * 20)
        resp.json.return_value = {'results': []}
        self.assertEqual(self.client.get(reverse('card_image', args=['zzz'])).status_code, 404)

    def test_image_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('card_image', args=['dog'])).status_code, 401)

    def test_api_add_card(self):
        def post(body):
            return self.client.post(reverse('api_add_card'), data=json.dumps(body), content_type='application/json')
        r = post({'name': 'Dog', 'description': 'an animal', 'image_url': 'https://img.test/d.jpg'})
        self.assertEqual(r.status_code, 201)
        self.assertTrue(Card.objects.filter(user=self.user, name='Dog').exists())
        self.assertEqual(post({'name': 'Dog', 'image_url': 'javascript:alert(1)'}).status_code, 400)
        self.assertEqual(post({'name': '', 'image_url': 'https://a.test/x.jpg'}).status_code, 400)
        self.assertEqual(post({'name': 'x'}).status_code, 400)
