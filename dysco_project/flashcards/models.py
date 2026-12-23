from django.db import models
from django.conf import settings


class Card(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    image_url = models.URLField()

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='flashcards'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name