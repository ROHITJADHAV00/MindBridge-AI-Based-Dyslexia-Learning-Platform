from django.contrib import admin
from .models import GameProgress


@admin.register(GameProgress)
class GameProgressAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'game_type', 'score', 'total', 'passed', 'created_at')
    search_fields = ('game_type', 'user__username')
    list_filter = ('game_type', 'passed', 'created_at')