from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from accounts.decorators import api_login_required, parse_json_body
from .models import Card


# Display All Flashcards
@login_required(login_url='login')
def flashcards_list(request):
    cards = Card.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'flashcards.html', {'cards': cards})


# Add Flashcard
@login_required(login_url='login')
def add_flashcard(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        image_url = request.POST.get('image_url')

        if name and image_url:
            Card.objects.create(
                name=name,
                description=description,
                image_url=image_url,
                user=request.user
            )

            return redirect('flashcards_list')

    return render(request, 'add_flashcard.html')


# Edit Flashcard
@login_required(login_url='login')
def edit_flashcard(request, id):
    card = get_object_or_404(
        Card,
        id=id,
        user=request.user
    )

    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        image_url = request.POST.get('image_url')

        if name and image_url:
            card.name = name
            card.description = description
            card.image_url = image_url
            card.save()

            return redirect('flashcards_list')

    return render(request, 'edit_flashcard.html', {'card': card})


# Delete Flashcard
@login_required(login_url='login')
def delete_flashcard(request, id):
    card = get_object_or_404(
        Card,
        id=id,
        user=request.user
    )

    if request.method == 'POST':
        card.delete()

    return redirect('flashcards_list')

# ------------------------------------------------------------------
# Flashcard games (Memory Match, Multiple Choice, Word Builder, Category Sort)
# ------------------------------------------------------------------
@login_required(login_url='login')
@ensure_csrf_cookie
def flashcard_games(request):
    cards = list(
        Card.objects.filter(user=request.user).values('id', 'name', 'description', 'image_url')
    )
    return render(request, 'flashcard_games.html', {'cards': cards})


# ------------------------------------------------------------------
# Object detector page (webcam, runs in the browser)
# ------------------------------------------------------------------
@login_required(login_url='login')
@ensure_csrf_cookie
def object_detector(request):
    return render(request, 'object_detector.html')


# ------------------------------------------------------------------
# Picture for a word (Unsplash). The key stays on the server.
# ------------------------------------------------------------------
@api_login_required
def card_image(request, word):

    word = (word or '').strip()[:100]
    if not word:
        return JsonResponse({'ok': False, 'message': 'A word is required.'}, status=400)

    key = getattr(settings, 'UNSPLASH_ID', '')
    if not key:
        return JsonResponse(
            {'ok': False, 'message': 'Image search is not set up. Add UNSPLASH_ID to your .env file.'},
            status=503)

    try:
        resp = requests.get(
            'https://api.unsplash.com/search/photos',
            params={'query': word, 'per_page': 1},
            headers={'Authorization': f'Client-ID {key}'},
            timeout=15,
        )
    except requests.RequestException:
        return JsonResponse({'ok': False, 'message': 'Could not reach the image service.'}, status=502)

    if resp.status_code in (401, 403):
        return JsonResponse({'ok': False, 'message': 'The Unsplash key is invalid or over its limit.'}, status=502)
    if not resp.ok:
        return JsonResponse({'ok': False, 'message': 'Image service error.'}, status=502)

    try:
        results = resp.json().get('results') or []
        url = results[0]['urls']['regular'] if results else ''
    except (ValueError, KeyError, IndexError, TypeError):
        url = ''

    if not url:
        return JsonResponse({'ok': False, 'message': 'No picture found for this word.'}, status=404)
    return JsonResponse({'ok': True, 'url': url})


# ------------------------------------------------------------------
# Save a flashcard from JavaScript (interactive words, object detector)
# ------------------------------------------------------------------
@api_login_required
@require_POST
def api_add_card(request):

    data = parse_json_body(request)
    if data is None:
        return JsonResponse({'ok': False, 'message': 'Invalid JSON.'}, status=400)

    name = str(data.get('name') or '').strip()[:255]
    description = str(data.get('description') or '').strip()
    image_url = str(data.get('image_url') or '').strip()

    if not name or not image_url:
        return JsonResponse({'ok': False, 'message': 'Name and image are required.'}, status=400)
    if not image_url.lower().startswith(('http://', 'https://')):
        return JsonResponse({'ok': False, 'message': 'Image URL must start with http or https.'}, status=400)
    try:
        URLValidator()(image_url)
    except ValidationError:
        return JsonResponse({'ok': False, 'message': 'Image URL is not valid.'}, status=400)

    card = Card.objects.create(
        name=name, description=description, image_url=image_url, user=request.user)
    return JsonResponse({'ok': True, 'message': 'Flashcard saved.', 'id': card.id}, status=201)
