
from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required

# Home page (public): hero, features and About
def home(request):

    # Logged-in users open the real pages; visitors are sent to Login first
    def link(name):
        return reverse(name) if request.user.is_authenticated else reverse('login')

    features = [
        {'icon': 'fa-wand-magic-sparkles', 'title': 'AI Quiz Maker', 'href': link('generate_quiz'),
         'text': 'Turn any of your notes into a quiz in seconds.'},
        {'icon': 'fa-file-lines', 'title': 'Summarizer', 'href': link('summarizer'),
         'text': 'Shrink long text into short, clear points.'},
        {'icon': 'fa-volume-high', 'title': 'Text to Speech', 'href': link('text_to_speech'),
         'text': 'Listen to text and tap any word for its meaning.'},
        {'icon': 'fa-microphone-lines', 'title': 'Speech to Text', 'href': link('speech_to_text'),
         'text': 'Speak and let your words appear as text.'},
        {'icon': 'fa-headphones', 'title': 'Listening Game', 'href': link('listening_game'),
         'text': 'Listen carefully and type what you hear.'},
        {'icon': 'fa-microphone', 'title': 'Pronunciation Game', 'href': link('pronunciation_game'),
         'text': 'Say it out loud and see how close you are.'},
        {'icon': 'fa-layer-group', 'title': 'Flashcards & Games', 'href': link('flashcard_games'),
         'text': 'Learn words with pictures and fun games.'},
        {'icon': 'fa-chart-line', 'title': 'My Progress', 'href': link('progress_dashboard'),
         'text': 'Scores, history and badges in one place.'},
    ]

    return render(request, 'home.html', {'features': features})


# Register
def register(request):

    if request.method == 'POST':

        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists')
            return redirect('register')

        User.objects.create_user(
            first_name=first_name,
            last_name=last_name,
            username=username,
            email=email,
            password=password
        )

        messages.success(request, 'Registration successful!')
        return redirect('login')

    return render(request, 'register.html')


# Login
def user_login(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')

        messages.error(request, 'Invalid Username or Password')
        return redirect('login')

    return render(request, 'login.html')


# Dashboard
@login_required(login_url='login')
def dashboard(request):

    from progress.stats import progress_summary

    return render(request, 'dashboard.html', {
        'summary': progress_summary(request.user),
    })


# Logout
def user_logout(request): 

    logout(request)
    return redirect('login')
