"""Progress statistics and achievements (ported from the original DysCo dashboard)."""
from .models import GameProgress


def _percent(score, total):
    total = total if total and total > 0 else 1
    return max(0, min(100, round((score / total) * 100)))


def progress_summary(user):
    rows = list(GameProgress.objects.filter(user=user).values(
        'game_type', 'score', 'total', 'passed'))

    total_games = len(rows)
    percents = [_percent(r['score'], r['total']) for r in rows]
    average = round(sum(percents) / total_games) if total_games else 0
    best = max(percents) if percents else 0
    passed = sum(1 for r in rows if r['passed'])

    by_type = {}
    for r, pct in zip(rows, percents):
        t = by_type.setdefault(r['game_type'], {'games': 0, 'sum': 0, 'best': 0, 'passed': 0})
        t['games'] += 1
        t['sum'] += pct
        t['best'] = max(t['best'], pct)
        t['passed'] += 1 if r['passed'] else 0
    type_stats = [
        {'game_type': k, 'games': v['games'], 'average': round(v['sum'] / v['games']),
         'best': v['best'], 'passed': v['passed']}
        for k, v in sorted(by_type.items())
    ]

    def games_of(kind):
        return by_type.get(kind, {}).get('games', 0)

    achievements = []
    if total_games >= 1:
        achievements.append({'name': 'First Step', 'icon': '🎬', 'desc': 'Complete your first game'})
    if total_games >= 5:
        achievements.append({'name': 'Learner', 'icon': '📚', 'desc': 'Play 5 games'})
    if total_games >= 10:
        achievements.append({'name': 'Dedicated', 'icon': '🏅', 'desc': 'Play 10 games'})
    if total_games and average >= 80:
        achievements.append({'name': 'Star Performer', 'icon': '⭐', 'desc': 'Maintain 80% average score'})
    if best == 100:
        achievements.append({'name': 'Perfect Score', 'icon': '🏆', 'desc': 'Get 100% in a game'})
    if games_of('quiz') >= 3:
        achievements.append({'name': 'Quiz Master', 'icon': '🎯', 'desc': 'Complete 3 quizzes'})
    if games_of('listening') >= 3:
        achievements.append({'name': 'Good Listener', 'icon': '🎧', 'desc': 'Complete 3 listening games'})
    if games_of('flashcards') >= 5:
        achievements.append({'name': 'Card Expert', 'icon': '🃏', 'desc': 'Complete 5 flashcard games'})

    return {
        'total_games': total_games,
        'passed_games': passed,
        'failed_games': total_games - passed,
        'average_score': average,
        'best_score': best,
        'type_stats': type_stats,
        'achievements': achievements,
    }
