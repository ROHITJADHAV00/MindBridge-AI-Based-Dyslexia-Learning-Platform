"""Small helpers shared by the JSON (fetch) endpoints of every app."""
import json
from functools import wraps

from django.http import JsonResponse


def api_login_required(view):
    """Like @login_required, but answers with JSON 401 instead of redirecting.
    JavaScript fetch() calls need a JSON answer, not an HTML login page."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {'ok': False, 'message': 'Please log in to use this feature.'},
                status=401,
            )
        return view(request, *args, **kwargs)
    return wrapper


def parse_json_body(request):
    """Return the JSON body as a dict, or None when it is invalid."""
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None
