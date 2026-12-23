
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from accounts.decorators import api_login_required, parse_json_body
from .models import Note


# Display All Notes
@login_required(login_url='login')
def notes_list(request):

    notes = Note.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'notes.html', {
        'notes': notes
    })


# Add New Note
@login_required(login_url='login')
def add_note(request):

    if request.method == 'POST':

        title = request.POST.get('title')
        content = request.POST.get('content')

        if title:
            Note.objects.create(
                title=title,
                content=content,
                user=request.user
            )

        return redirect('notes_list')

    return render(request, 'add_note.html')


# Edit Note
@login_required(login_url='login')
def edit_note(request, id):

    note = get_object_or_404(
        Note,
        id=id,
        user=request.user
    )

    if request.method == 'POST':

        title = request.POST.get('title')
        content = request.POST.get('content')

        if title:
            note.title = title
            note.content = content
            note.save()

            return redirect('notes_list')

    return render(request, 'edit_note.html', {
        'note': note
    })


# Delete Note
@login_required(login_url='login')
def delete_note(request, id):

    note = get_object_or_404(
        Note,
        id=id,
        user=request.user
    )

    if request.method == 'POST':
        note.delete()

    return redirect('notes_list')


# Save a note from JavaScript (used by the Summarizer "Save as Note" button)
@api_login_required
@require_POST
def api_add_note(request):

    data = parse_json_body(request)
    if data is None:
        return JsonResponse({'ok': False, 'message': 'Invalid JSON.'}, status=400)

    title = str(data.get('title') or '').strip()[:255]
    content = str(data.get('content') or '').strip()

    if not title:
        return JsonResponse({'ok': False, 'message': 'A title is required.'}, status=400)

    note = Note.objects.create(title=title, content=content, user=request.user)
    return JsonResponse({'ok': True, 'message': 'Note saved.', 'id': note.id}, status=201)
