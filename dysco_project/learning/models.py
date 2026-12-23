from django.db import models
from django.conf import settings


class Quiz(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quizzes'
    )

    note = models.ForeignKey(
        'notes.Note',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quizzes'
    )

    quiz_type = models.CharField(max_length=50)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    content = models.TextField()
    summary = models.TextField(blank=True)

    total_questions = models.PositiveIntegerField(default=0)
    passing_score = models.PositiveIntegerField(default=70)
    attempts = models.PositiveIntegerField(default=0)
    best_score = models.FloatField(default=0)
    last_score = models.FloatField(default=0)

    time_limit = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class Question(models.Model):

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='questions'
    )

    question_type = models.CharField(max_length=30)
    question = models.TextField()
    correct_answer = models.TextField()
    explanation = models.TextField(blank=True)
    difficulty = models.CharField(max_length=10, default='medium')
    category = models.CharField(
        max_length=100,
        default='General Knowledge'
    )

    def __str__(self):
        return self.question


class QuizOption(models.Model):

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options'
    )

    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class QuizAttempt(models.Model):

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='history'
    )

    score = models.FloatField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    passed = models.BooleanField(default=False)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.quiz.title} - {self.score}"