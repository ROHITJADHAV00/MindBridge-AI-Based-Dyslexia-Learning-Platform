import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import GameProgress
from .stats import progress_summary


class ProgressTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('rohit', password='pw12345!')
        self.other = User.objects.create_user('sam', password='pw12345!')
        self.client.login(username='rohit', password='pw12345!')

    def post(self, body):
        return self.client.post(reverse('record_progress'), data=json.dumps(body), content_type='application/json')

    def test_record_saves_for_logged_in_user(self):
        r = self.post({'game_type': 'listening', 'score': 1, 'total': 1, 'passed': True, 'metadata': {'attempts': 2}})
        self.assertEqual(r.status_code, 201)
        gp = GameProgress.objects.get()
        self.assertEqual((gp.user, gp.game_type, gp.passed, gp.metadata), (self.user, 'listening', True, {'attempts': 2}))

    def test_passed_defaults_to_sixty_percent_rule(self):
        self.post({'game_type': 'flashcards', 'score': 3, 'total': 5})
        self.post({'game_type': 'flashcards', 'score': 2, 'total': 5})
        self.assertEqual(list(GameProgress.objects.order_by('id').values_list('passed', flat=True)), [True, False])

    def test_rejects_bad_input(self):
        for body in [
            {'game_type': 'hack', 'score': 1, 'total': 1},
            {'game_type': 'quiz', 'score': 'x', 'total': 1},
            {'game_type': 'quiz', 'score': True, 'total': 1},
            {'game_type': 'quiz', 'score': 1, 'total': 0},
            {'game_type': 'quiz', 'score': -1, 'total': 1},
            {'game_type': 'quiz'},
        ]:
            self.assertEqual(self.post(body).status_code, 400, body)
        self.assertEqual(GameProgress.objects.count(), 0)

    def test_requires_login_and_post(self):
        self.client.logout()
        self.assertEqual(self.post({'game_type': 'quiz', 'score': 1, 'total': 1}).status_code, 401)
        self.client.login(username='rohit', password='pw12345!')
        self.assertEqual(self.client.get(reverse('record_progress')).status_code, 405)

    def test_summary_and_badges_only_count_own_rows(self):
        for _ in range(5):
            GameProgress.objects.create(user=self.user, game_type='flashcards', score=5, total=5, passed=True)
        GameProgress.objects.create(user=self.other, game_type='quiz', score=0, total=5, passed=False)
        s = progress_summary(self.user)
        self.assertEqual((s['total_games'], s['average_score'], s['best_score']), (5, 100, 100))
        names = {a['name'] for a in s['achievements']}
        self.assertTrue({'First Step', 'Learner', 'Star Performer', 'Perfect Score', 'Card Expert'} <= names)

    def test_dashboard_pages(self):
        GameProgress.objects.create(user=self.user, game_type='quiz', score=1, total=2, passed=False)
        for name in ['progress_dashboard', 'game_history']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        r = self.client.get(reverse('progress_dashboard'))
        self.assertContains(r, 'Average Score')
