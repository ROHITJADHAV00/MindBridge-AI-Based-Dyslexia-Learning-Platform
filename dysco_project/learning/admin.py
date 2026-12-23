from django.contrib import admin
from .models import Quiz, Question, QuizOption, QuizAttempt


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'quiz_type', 'user', 'total_questions', 'best_score', 'created_at')
    search_fields = ('title', 'quiz_type', 'user__username')
    list_filter = ('quiz_type', 'created_at')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'question', 'quiz', 'question_type', 'difficulty', 'category')
    search_fields = ('question', 'category')
    list_filter = ('question_type', 'difficulty', 'category')


@admin.register(QuizOption)
class QuizOptionAdmin(admin.ModelAdmin):
    list_display = ('id', 'text', 'question', 'is_correct')
    search_fields = ('text',)
    list_filter = ('is_correct',)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('id', 'quiz', 'score', 'correct_answers', 'total_questions', 'passed', 'date')
    list_filter = ('passed', 'date')