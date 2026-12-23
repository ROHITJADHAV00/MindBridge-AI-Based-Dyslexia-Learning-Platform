from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AccountTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('rohit', password='pw12345!', first_name='Rohit')

    def test_home_page_is_public_and_has_about(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Learn Beyond Limits')
        self.assertContains(r, 'id="about"')
        self.assertContains(r, 'id="hero"')
        self.assertContains(r, 'Get Started')
        # visitors who click a feature are sent to Login first
        self.assertContains(r, reverse('login'))

    def test_home_for_logged_in_user_links_to_real_pages(self):
        self.client.login(username='rohit', password='pw12345!')
        r = self.client.get('/')
        self.assertContains(r, 'Go to Dashboard')
        self.assertContains(r, reverse('generate_quiz'))

    def test_brand_name_is_mindbridge_everywhere(self):
        self.client.login(username='rohit', password='pw12345!')
        for name in ['dashboard', 'notes_list', 'learning_list', 'summarizer', 'progress_dashboard', 'login']:
            r = self.client.get(reverse(name), follow=True)
            self.assertContains(r, 'MindBridge', msg_prefix=name)
            self.assertNotContains(r, '>Dys<', msg_prefix=name)
            self.assertNotContains(r, 'DysCo', msg_prefix=name)

    def test_dashboard_and_navbar_logout_link(self):
        self.client.login(username='rohit', password='pw12345!')
        r = self.client.get(reverse('dashboard'))
        self.assertContains(r, 'Welcome, Rohit')
        self.assertContains(r, 'href="/logout/"')       # the old /accounts/logout/ link was a 404
        self.assertNotContains(r, '/accounts/logout/')
        self.assertContains(r, 'Learning Tools')

    def test_every_page_shows_the_common_navbar(self):
        self.client.login(username='rohit', password='pw12345!')
        for name in ['notes_list', 'flashcards_list', 'learning_list', 'progress_dashboard', 'game_history', 'add_note', 'add_flashcard']:
            self.assertContains(self.client.get(reverse(name)), 'dysco-navbar', msg_prefix=name)

    def test_logout_works(self):
        self.client.login(username='rohit', password='pw12345!')
        self.assertRedirects(self.client.get('/logout/'), reverse('login'))
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)

    def test_login_and_register_pages_open(self):
        for name in ['login', 'register']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
