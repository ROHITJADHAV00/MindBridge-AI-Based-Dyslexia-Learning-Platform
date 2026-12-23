import json
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, Client, override_settings
from django.urls import reverse

from notes.models import Note
from progress.models import GameProgress
from . import services
from .models import Quiz, Question, QuizOption

QUIZ_JSON = json.dumps([
    {"question": "What is the capital of France?",
     "options": [{"text": "Paris", "isCorrect": True}, {"text": "Rome", "isCorrect": False},
                 {"text": "Madrid", "isCorrect": False}, {"text": "Berlin", "isCorrect": False}],
     "correctAnswer": "Paris", "difficulty": "easy", "explanation": "Paris is the capital."},
    {"question": "2 + 2 = ?",
     "options": ["3", "4", "5"], "correctAnswer": "4", "difficulty": "HARD", "explanation": ""},
])


def fake_response(status=200, payload=None, text=''):
    r = mock.Mock()
    r.status_code = status
    r.ok = 200 <= status < 300
    r.json.return_value = payload if payload is not None else {}
    r.text = text
    return r


def gemini_reply(content):
    return fake_response(200, {'candidates': [{'content': {'parts': [{'text': content}]}}]})


class BaseCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('rohit', password='pw12345!')
        self.other = User.objects.create_user('sam', password='pw12345!')
        self.client.login(username='rohit', password='pw12345!')
        self.note = Note.objects.create(user=self.user, title='France', content='Paris is the capital of France. ' * 5)
        self.other_note = Note.objects.create(user=self.other, title='Secret', content='private text')


class PageTests(BaseCase):
    def test_all_pages_open_for_logged_in_user(self):
        for name in ['learning_list', 'generate_quiz', 'summarizer', 'text_to_speech',
                     'speech_to_text', 'listening_game', 'pronunciation_game']:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)

    def test_pages_redirect_when_logged_out(self):
        anon = Client()
        for name in ['generate_quiz', 'summarizer', 'listening_game', 'speech_to_text']:
            r = anon.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)

    def test_api_returns_json_401_when_logged_out(self):
        anon = Client()
        for name in ['api_generate_quiz', 'api_summarize', 'api_transcribe']:
            r = anon.post(reverse(name), data='{}', content_type='application/json')
            self.assertEqual(r.status_code, 401, name)
            self.assertFalse(r.json()['ok'])

    def test_csrf_is_enforced(self):
        strict = Client(enforce_csrf_checks=True)
        strict.login(username='rohit', password='pw12345!')
        r = strict.post(reverse('api_summarize'), data='{"text":"x"}', content_type='application/json')
        self.assertEqual(r.status_code, 403)


@override_settings(GEMINI_API_KEY='k' * 40, GEMINI_MODEL='gemini-test')
class QuizGenerationTests(BaseCase):
    def post(self, **extra):
        body = {'note_id': self.note.id, 'quiz_type': 'multiple-choice', 'question_count': 2}
        body.update(extra)
        return self.client.post(reverse('api_generate_quiz'), data=json.dumps(body), content_type='application/json')

    @mock.patch('learning.services.requests.post')
    def test_quiz_is_created_in_existing_models(self, post):
        post.return_value = gemini_reply('```json\n' + QUIZ_JSON + '\n```')
        r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        quiz = Quiz.objects.get(id=r.json()['quiz_id'])
        self.assertEqual(quiz.user, self.user)
        self.assertEqual(quiz.note, self.note)
        self.assertEqual(quiz.total_questions, 2)
        self.assertEqual(Question.objects.filter(quiz=quiz).count(), 2)
        q2 = Question.objects.get(quiz=quiz, question='2 + 2 = ?')
        self.assertEqual(q2.difficulty, 'hard')
        self.assertEqual(q2.options.filter(is_correct=True).get().text, '4')
        self.assertEqual(QuizOption.objects.filter(question__quiz=quiz).count(), 7)
        # key goes in a header only (never in the URL), model is part of the URL
        self.assertEqual(post.call_args.kwargs['headers']['x-goog-api-key'], 'k' * 40)
        self.assertNotIn('k' * 40, post.call_args.args[0])
        self.assertIn('gemini-test:generateContent', post.call_args.args[0])
        gen = post.call_args.kwargs['json']['generationConfig']
        self.assertEqual(gen['responseMimeType'], 'application/json')

    @mock.patch('learning.services.requests.post')
    def test_generated_quiz_can_be_taken_and_scored(self, post):
        post.return_value = gemini_reply(QUIZ_JSON)
        quiz_id = self.post().json()['quiz_id']
        quiz = Quiz.objects.get(id=quiz_id)
        data = {}
        for q in quiz.questions.all():
            data[f'question_{q.id}'] = q.options.get(is_correct=True).id
        r = self.client.post(reverse('take_quiz', args=[quiz_id]), data)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, '100.0%')
        self.assertContains(r, 'Review your answers')
        quiz.refresh_from_db()
        self.assertEqual((quiz.attempts, quiz.best_score), (1, 100))
        gp = GameProgress.objects.get(user=self.user, game_type='quiz')
        self.assertEqual((gp.score, gp.total, gp.passed), (2, 2, True))

    def test_bad_option_id_does_not_crash(self):
        quiz = Quiz.objects.create(user=self.user, quiz_type='x', title='t', content='c', total_questions=1)
        q = Question.objects.create(quiz=quiz, question_type='multiple-choice', question='?', correct_answer='a')
        QuizOption.objects.create(question=q, text='a', is_correct=True)
        r = self.client.post(reverse('take_quiz', args=[quiz.id]), {f'question_{q.id}': 'abc'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, '0.0%')

    def test_cannot_use_another_users_note(self):
        r = self.post(note_id=self.other_note.id)
        self.assertEqual(r.status_code, 404)

    @override_settings(GEMINI_API_KEY='')
    def test_missing_key_gives_clear_error(self):
        r = self.post()
        self.assertEqual(r.status_code, 503)
        self.assertIn('GEMINI_API_KEY', r.json()['message'])

    def test_validation(self):
        self.assertEqual(self.post(quiz_type='nope').status_code, 400)
        self.assertEqual(self.post(note_id='abc').status_code, 400)
        empty = Note.objects.create(user=self.user, title='E', content='  ')
        self.assertEqual(self.post(note_id=empty.id).status_code, 400)
        r = self.client.post(reverse('api_generate_quiz'), data='not json', content_type='application/json')
        self.assertEqual(r.status_code, 400)

    @mock.patch('learning.services.requests.post')
    def test_provider_errors_are_reported(self, post):
        post.return_value = fake_response(429)
        self.assertEqual(self.post().status_code, 429)
        post.return_value = fake_response(400)          # Google answers 400 for a wrong key
        r = self.post()
        self.assertEqual(r.status_code, 502)
        self.assertIn('Gemini rejected', r.json()['message'])
        post.return_value = fake_response(404)
        self.assertIn('GEMINI_MODEL', self.post().json()['message'])
        post.return_value = fake_response(200, {'promptFeedback': {'blockReason': 'SAFETY'}})
        self.assertEqual(self.post().status_code, 502)
        post.return_value = gemini_reply('Sorry, I cannot do that.')
        self.assertEqual(self.post().status_code, 502)
        self.assertEqual(Quiz.objects.count(), 0)

    @mock.patch('learning.services.requests.post')
    def test_thought_parts_are_ignored(self, post):
        post.return_value = fake_response(200, {'candidates': [{'content': {'parts': [
            {'text': 'thinking...', 'thought': True}, {'text': QUIZ_JSON}]}}]})
        self.assertEqual(self.post().status_code, 201)


class QuestionParsingTests(TestCase):
    def test_extract_json_with_fences_and_trailing_commas(self):
        out = services.extract_json('Here:\n```json\n[{"a": 1,},]\n```')
        self.assertEqual(out, [{"a": 1}])

    def test_drops_questions_that_cannot_be_graded(self):
        parsed = [
            {"question": "no correct", "options": ["a", "b"]},
            {"question": "one option", "options": [{"text": "a", "isCorrect": True}]},
            {"question": "ok", "options": ["x", "y"], "correctAnswer": "Y"},
            {"question": "two correct", "options": [{"text": "a", "isCorrect": True}, {"text": "b", "isCorrect": True}]},
        ]
        qs = services.normalize_questions(parsed)
        self.assertEqual([q['question'] for q in qs], ['ok', 'two correct'])
        self.assertEqual(qs[0]['correct_answer'], 'y')
        self.assertEqual(sum(o['is_correct'] for o in qs[1]['options']), 1)


class SummarizerTests(BaseCase):
    TEXT = ('Dyslexia is a learning difference. It affects reading and spelling. '
            'Many people with dyslexia are very creative. Reading tools can help a lot. '
            'Audio books are useful for learners. Practice every day makes reading easier.')

    def call(self, text):
        return self.client.post(reverse('api_summarize'), data=json.dumps({'text': text}),
                                content_type='application/json')

    @override_settings(COHERE_API_KEY='')
    def test_local_fallback_without_key(self):
        r = self.call(self.TEXT)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data['source'], 'local')
        self.assertTrue(0 < len(data['summary']) < len(self.TEXT))

    @override_settings(COHERE_API_KEY='c' * 40)
    @mock.patch('learning.services.requests.post')
    def test_cohere_success(self, post):
        post.return_value = fake_response(200, {'text': 'Short AI summary.'})
        data = self.call(self.TEXT).json()
        self.assertEqual((data['source'], data['summary']), ('cohere', 'Short AI summary.'))

    @override_settings(COHERE_API_KEY='c' * 40)
    @mock.patch('learning.services.requests.post')
    def test_cohere_failure_falls_back_and_says_so(self, post):
        post.return_value = fake_response(404)
        data = self.call(self.TEXT).json()
        self.assertEqual(data['source'], 'local')
        self.assertIn('Cohere error', data['warning'])

    def test_validation(self):
        self.assertEqual(self.call('').status_code, 400)
        self.assertEqual(self.call('too short').status_code, 400)


class TranscribeTests(BaseCase):
    def upload(self, content=b'RIFFxxxx', lang='en', name='a.webm'):
        from django.core.files.uploadedfile import SimpleUploadedFile
        f = SimpleUploadedFile(name, content, content_type='audio/webm')
        return self.client.post(reverse('api_transcribe'), {'file': f, 'language': lang})

    @override_settings(DEEPGRAM_API_KEY='', OPENAI_API_KEY='')
    def test_missing_key(self):
        r = self.upload()
        self.assertEqual(r.status_code, 503)
        self.assertIn('DEEPGRAM_API_KEY', r.json()['message'])

    @override_settings(DEEPGRAM_API_KEY='d' * 30, OPENAI_API_KEY='')
    @mock.patch('learning.services.requests.post')
    def test_deepgram_success(self, post):
        post.return_value = fake_response(200, {'results': {'channels': [{'alternatives': [{'transcript': 'hello world'}]}]}})
        r = self.upload()
        self.assertEqual(r.json()['transcript'], 'hello world')
        kwargs = post.call_args.kwargs
        self.assertEqual(kwargs['params']['language'], 'en')
        self.assertEqual(kwargs['headers']['Authorization'], 'Token ' + 'd' * 30)
        self.assertEqual(kwargs['headers']['Content-Type'], 'audio/webm')

    @override_settings(DEEPGRAM_API_KEY='d' * 30, OPENAI_API_KEY='')
    @mock.patch('learning.services.requests.post')
    def test_unknown_language_uses_detection_and_empty_result_is_error(self, post):
        post.return_value = fake_response(200, {'results': {'channels': [{'alternatives': [{'transcript': ''}]}]}})
        r = self.upload(lang='xx')
        self.assertEqual(r.status_code, 422)
        self.assertEqual(post.call_args.kwargs['params'].get('detect_language'), 'true')

    @override_settings(DEEPGRAM_API_KEY='d' * 30)
    def test_input_validation(self):
        self.assertEqual(self.client.post(reverse('api_transcribe'), {}).status_code, 400)
        self.assertEqual(self.upload(content=b'').status_code, 400)
        with mock.patch('learning.views.MAX_AUDIO_BYTES', 4):
            self.assertEqual(self.upload(content=b'123456').status_code, 413)
