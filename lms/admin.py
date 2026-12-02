from django.contrib import admin

from .models import LessonQuestion, LessonResource, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'xp', 'lessons_completed_count', 'daily_goal', 'updated_at')
    search_fields = ('full_name', 'user__username', 'user__email')
    list_filter = ('daily_goal', 'avatar_color')


@admin.register(LessonResource)
class LessonResourceAdmin(admin.ModelAdmin):
    list_display = ('lesson_id', 'recording_title', 'duration', 'recording_url', 'updated_at')
    search_fields = ('recording_title', 'session_notes')


@admin.register(LessonQuestion)
class LessonQuestionAdmin(admin.ModelAdmin):
    list_display = ('lesson_id', 'question_text', 'correct_option', 'order')
    list_filter = ('lesson_id',)
    search_fields = ('question_text',)
