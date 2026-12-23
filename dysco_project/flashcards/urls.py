from django.urls import path
from . import views

urlpatterns = [
    path('', views.flashcards_list, name='flashcards_list'),
    path('add/', views.add_flashcard, name='add_flashcard'),
    path('edit/<int:id>/', views.edit_flashcard, name='edit_flashcard'),
    path('delete/<int:id>/', views.delete_flashcard, name='delete_flashcard'),

    path('games/', views.flashcard_games, name='flashcard_games'),
    path('detector/', views.object_detector, name='object_detector'),
    path('image/<str:word>/', views.card_image, name='card_image'),
    path('api/add/', views.api_add_card, name='api_add_card'),
]