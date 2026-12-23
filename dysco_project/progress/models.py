from django.db import models
from django.conf import settings


class GameProgress(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='game_progress'
    )

    game_type = models.CharField(max_length=50)

    score = models.FloatField()
    total = models.FloatField()

    passed = models.BooleanField(default=False)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.game_type} - {self.score}"