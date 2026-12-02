from django.contrib import admin

from .models import Achievement, QuizAttempt, StudySession, UserAchievement


@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'activity_type', 'subject', 'started_at', 'duration_minutes')
    list_filter = ('activity_type',)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('subject', 'correct_count', 'total_count', 'taken_at')


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('icon', 'title', 'code', 'description')


@admin.register(UserAchievement)
class UserAchievementAdmin(admin.ModelAdmin):
    list_display = ('user', 'achievement', 'earned_at')
