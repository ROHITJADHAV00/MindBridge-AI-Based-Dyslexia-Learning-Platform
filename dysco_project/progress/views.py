
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from accounts.decorators import api_login_required, parse_json_body
from .models import GameProgress
from .stats import progress_summary

# Same game types the original DysCo project allowed
ALLOWED_GAME_TYPES = {'listening', 'pronunciation', 'flashcards', 'quiz', 'other'}


@login_required(login_url='login')
def progress_dashboard(request):

    progress = GameProgress.objects.filter(
        user=request.user
    ).order_by('-created_at')

    summary = progress_summary(request.user)

    context = {
        'progress': progress,
        'total_games': summary['total_games'],
        'passed_games': summary['passed_games'],
        'failed_games': summary['failed_games'],
        'summary': summary,
    }

    return render(request, 'progress.html', context)


@login_required(login_url='login')
def game_history(request):

    history = GameProgress.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'game_history.html', {
        'history': history
    })


# Save the result of a game (called from JavaScript with fetch)
@api_login_required
@require_POST
def record_progress(request):

    data = parse_json_body(request)
    if data is None:
        return JsonResponse({'ok': False, 'message': 'Invalid JSON.'}, status=400)

    game_type = data.get('game_type')
    score = data.get('score')
    total = data.get('total')

    if game_type not in ALLOWED_GAME_TYPES:
        return JsonResponse({'ok': False, 'message': 'Unknown game type.'}, status=400)

    # bool is a subclass of int in Python, so reject it explicitly
    for value in (score, total):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return JsonResponse(
                {'ok': False, 'message': 'score and total must be numbers.'}, status=400)
    if score < 0 or total <= 0 or score > 1e9 or total > 1e9:
        return JsonResponse({'ok': False, 'message': 'score/total out of range.'}, status=400)

    passed = data.get('passed')
    if not isinstance(passed, bool):
        passed = (score / total) >= 0.6   # same 60% rule the original games used

    metadata = data.get('metadata')
    if not isinstance(metadata, dict):
        metadata = {}

    record = GameProgress.objects.create(
        user=request.user,
        game_type=game_type,
        score=score,
        total=total,
        passed=passed,
        metadata=metadata,
    )

    return JsonResponse({
        'ok': True,
        'message': 'Game progress recorded',
        'progress': {
            'id': record.id,
            'game_type': record.game_type,
            'score': record.score,
            'total': record.total,
            'passed': record.passed,
        },
    }, status=201)
