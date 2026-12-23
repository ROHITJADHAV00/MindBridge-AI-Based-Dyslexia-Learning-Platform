
from django.urls import path
from . import views

urlpatterns = [
    path('', views.progress_dashboard, name='progress_dashboard'),
    path('history/', views.game_history, name='game_history'),
    path('record/', views.record_progress, name='record_progress'),
]
