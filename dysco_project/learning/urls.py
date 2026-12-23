
from django.urls import path
from . import views

urlpatterns = [

    path('', views.learning_list, name='learning_list'),

    path('detail/<int:id>/', views.quiz_detail, name='quiz_detail'),

    path('take/<int:id>/', views.take_quiz, name='take_quiz'),

    path('history/<int:id>/', views.quiz_history, name='quiz_history'),

    # AI quiz generation
    path('generate/', views.generate_quiz, name='generate_quiz'),
    path('api/generate-quiz/', views.api_generate_quiz, name='api_generate_quiz'),

    # Summarizer
    path('summarizer/', views.summarizer, name='summarizer'),
    path('api/summarize/', views.api_summarize, name='api_summarize'),

    # Text to speech / Speech to text
    path('text-to-speech/', views.text_to_speech, name='text_to_speech'),
    path('speech-to-text/', views.speech_to_text, name='speech_to_text'),
    path('api/transcribe/', views.api_transcribe, name='api_transcribe'),

    # Games
    path('listening-game/', views.listening_game, name='listening_game'),
    path('pronunciation-game/', views.pronunciation_game, name='pronunciation_game'),

]
