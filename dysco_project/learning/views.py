
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.urls import reverse 
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from accounts.decorators import api_login_required, parse_json_body
from notes.models import Note
from progress.models import GameProgress
from . import services
from .models import Quiz, Question, QuizOption, QuizAttempt

MAX_AUDIO_BYTES = 10 * 1024 * 1024   # 10 MB
SUMMARY_MIN_CHARS = 50
SUMMARY_MAX_CHARS = 5000

# Language lists shown in the drop-downs
SPEECH_LANGUAGES = [
    ('en', 'English'), ('hi', 'Hindi'), ('es', 'Spanish'), ('fr', 'French'),
    ('de', 'German'), ('it', 'Italian'), ('pt', 'Portuguese'), ('nl', 'Dutch'),
    ('ru', 'Russian'), ('zh', 'Chinese'), ('ja', 'Japanese'), ('ko', 'Korean'),
    ('ar', 'Arabic'), ('tr', 'Turkish'),
]


# Display All Quizzes
@login_required(login_url='login')
def learning_list(request):

    quizzes = Quiz.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'learning.html', {
        'quizzes': quizzes
    })


# Quiz Details
@login_required(login_url='login')
def quiz_detail(request, id):

    quiz = get_object_or_404(
        Quiz,
        id=id,
        user=request.user
    )

    return render(request, 'quiz_detail.html', {
        'quiz': quiz
    })


# Take Quiz
@login_required(login_url='login')
def take_quiz(request, id):

    quiz = get_object_or_404(
        Quiz,
        id=id,
        user=request.user
    )

    questions = quiz.questions.prefetch_related('options').all()

    if request.method == 'POST':

        total_questions = questions.count()
        correct_answers = 0
        results = []

        for question in questions:

            selected_option = request.POST.get(
                f'question_{question.id}'
            )

            chosen = None
            if selected_option and selected_option.isdigit():
                chosen = question.options.filter(id=selected_option).first()

            is_correct = bool(chosen and chosen.is_correct)
            if is_correct:
                correct_answers += 1

            results.append({
                'question': question.question,
                'your_answer': chosen.text if chosen else '',
                'correct_answer': question.correct_answer,
                'is_correct': is_correct,
                'explanation': question.explanation,
            })

        if total_questions > 0:
            score = (correct_answers / total_questions) * 100
        else:
            score = 0

        passed = score >= quiz.passing_score

        QuizAttempt.objects.create(
            quiz=quiz,
            score=score,
            correct_answers=correct_answers,
            total_questions=total_questions,
            passed=passed
        )

        quiz.attempts = F('attempts') + 1
        quiz.last_score = score

        if score > quiz.best_score:
            quiz.best_score = score

        quiz.save()
        quiz.refresh_from_db()

        # Also show this quiz in "My Progress" (original DysCo did this too)
        if total_questions > 0:
            GameProgress.objects.create(
                user=request.user,
                game_type='quiz',
                score=correct_answers,
                total=total_questions,
                passed=passed,
                metadata={'quiz_id': quiz.id, 'attempts': 1},
            )

        return render(request, 'quiz_result.html', {
            'quiz': quiz,
            'score': round(score, 2),
            'correct_answers': correct_answers,
            'total_questions': total_questions,
            'passed': passed,
            'results': results,
        })

    return render(request, 'take_quiz.html', {
        'quiz': quiz,
        'questions': questions
    })


# Quiz History
@login_required(login_url='login')
def quiz_history(request, id):

    quiz = get_object_or_404(
        Quiz,
        id=id,
        user=request.user
    )

    attempts = quiz.history.order_by('-date')

    return render(request, 'quiz_history.html', {
        'quiz': quiz,
        'attempts': attempts
    })


# ==================================================================
# AI QUIZ GENERATION  (from a note, using Google Gemini)
# ==================================================================
@login_required(login_url='login')
@ensure_csrf_cookie
def generate_quiz(request):

    notes = Note.objects.filter(user=request.user).order_by('-created_at')
    selected = request.GET.get('note', '')

    return render(request, 'generate_quiz.html', {
        'notes': notes,
        'selected_note': selected,
    })


@api_login_required
@require_POST
def api_generate_quiz(request):

    data = parse_json_body(request)
    if data is None:
        return JsonResponse({'ok': False, 'message': 'Invalid JSON.'}, status=400)

    note_id = data.get('note_id')
    quiz_type = data.get('quiz_type', 'multiple-choice')
    try:
        count = int(data.get('question_count', 5))
    except (TypeError, ValueError):
        count = 5
    count = max(1, min(20, count))

    if quiz_type not in services.QUIZ_TYPES:
        return JsonResponse({'ok': False, 'message': 'Unknown quiz type.'}, status=400)
    if not str(note_id or '').isdigit():
        return JsonResponse({'ok': False, 'message': 'Please select a note.'}, status=400)

    # Users can only use their OWN notes
    note = Note.objects.filter(id=int(note_id), user=request.user).first()
    if note is None:
        return JsonResponse({'ok': False, 'message': 'Note not found.'}, status=404)
    if not (note.content or '').strip():
        return JsonResponse(
            {'ok': False, 'message': 'This note is empty. Add some text first.'}, status=400)

    try:
        questions = services.generate_quiz_questions(note.content, count, quiz_type)
    except services.AIServiceError as exc:
        return JsonResponse({'ok': False, 'message': exc.message}, status=exc.status)

    with transaction.atomic():
        quiz = Quiz.objects.create(
            user=request.user,
            note=note,
            quiz_type=quiz_type,
            title=f'{note.title} Quiz',
            description=f'Quiz generated from note: {note.title}',
            content=note.content or '',
            summary=(note.content or '')[:300],
            total_questions=len(questions),
        )
        for q in questions:
            question = Question.objects.create(
                quiz=quiz,
                question_type='multiple-choice',
                question=q['question'],
                correct_answer=q['correct_answer'],
                explanation=q['explanation'],
                difficulty=q['difficulty'],
            )
            QuizOption.objects.bulk_create([
                QuizOption(question=question, text=o['text'], is_correct=o['is_correct'])
                for o in q['options']
            ])

    return JsonResponse({
        'ok': True,
        'message': 'Quiz created successfully',
        'quiz_id': quiz.id,
        'redirect_url': reverse('take_quiz', args=[quiz.id]),
    }, status=201)


# ==================================================================
# SUMMARIZER
# ==================================================================
@login_required(login_url='login')
@ensure_csrf_cookie
def summarizer(request):
    return render(request, 'summarizer.html', {
        'min_chars': SUMMARY_MIN_CHARS,
        'max_chars': SUMMARY_MAX_CHARS,
    })


@api_login_required
@require_POST
def api_summarize(request):

    data = parse_json_body(request)
    if data is None:
        return JsonResponse({'ok': False, 'message': 'Invalid JSON.'}, status=400)

    text = str(data.get('text') or '').strip()
    if not text:
        return JsonResponse({'ok': False, 'message': 'Text content is required'}, status=400)
    if len(text) < SUMMARY_MIN_CHARS:
        return JsonResponse(
            {'ok': False, 'message': f'Text must be at least {SUMMARY_MIN_CHARS} characters long'},
            status=400)

    truncated = text[:SUMMARY_MAX_CHARS]
    summary, source, warning = services.summarize_text(truncated)
    if not summary.strip():
        return JsonResponse({'ok': False, 'message': 'Summarization failed'}, status=500)

    ratio = f'{len(summary) / len(text) * 100:.2f}%'
    return JsonResponse({
        'ok': True,
        'summary': summary.strip(),
        'original_length': len(text),
        'summary_length': len(summary),
        'compression_ratio': ratio,
        'source': source,
        'warning': warning,
    })


# ==================================================================
# TEXT-TO-SPEECH  (uses the browser's built-in voices, no key needed)
# ==================================================================
@login_required(login_url='login')
@ensure_csrf_cookie
def text_to_speech(request):
    return render(request, 'text_to_speech.html')


# ==================================================================
# SPEECH-TO-TEXT  (Deepgram)
# ==================================================================
@login_required(login_url='login')
@ensure_csrf_cookie
def speech_to_text(request):
    return render(request, 'speech_to_text.html', {'languages': SPEECH_LANGUAGES})


@api_login_required
@require_POST
def api_transcribe(request):

    audio = request.FILES.get('file')
    language = (request.POST.get('language') or 'en').strip()[:10]

    if audio is None:
        return JsonResponse({'ok': False, 'message': 'No audio file provided'}, status=400)
    if audio.size > MAX_AUDIO_BYTES:
        return JsonResponse({'ok': False, 'message': 'Audio is too large (max 10 MB).'}, status=413)
    if audio.size == 0:
        return JsonResponse({'ok': False, 'message': 'The recording is empty.'}, status=400)

    try:
        transcript = services.transcribe_audio(
            audio.read(), audio.content_type, audio.name, language)
    except services.AIServiceError as exc:
        return JsonResponse({'ok': False, 'message': exc.message}, status=exc.status)

    return JsonResponse({'ok': True, 'message': 'Speech to text successful', 'transcript': transcript})


# ==================================================================
# GAMES  (the pages use JavaScript; progress is saved via /progress/record/)
# ==================================================================
@login_required(login_url='login')
@ensure_csrf_cookie
def listening_game(request):
    return render(request, 'listening_game.html')


@login_required(login_url='login')
@ensure_csrf_cookie
def pronunciation_game(request):
    return render(request, 'pronunciation_game.html', {'languages': SPEECH_LANGUAGES})
