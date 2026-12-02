import re

from django.contrib.auth.models import User
from django.db import models


AVATAR_COLORS = [
    '#4f46e5',
    '#0ea5a4',
    '#f59e0b',
    '#ec4899',
    '#8b5cf6',
    '#ef4444',
]


class StudentProfile(models.Model):
    """Stores Nconix AI Academy Lab profile and learning progress for a user."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile',
    )
    full_name = models.CharField(max_length=80)
    goal_text = models.CharField(max_length=120, blank=True, default='')
    daily_goal = models.PositiveSmallIntegerField(default=1)
    bio = models.TextField(max_length=300, blank=True, default='')
    avatar_color = models.CharField(max_length=20, default='#4f46e5')
    xp = models.PositiveIntegerField(default=0)
    completed_lessons = models.JSONField(default=dict, blank=True)
    locked_lessons = models.JSONField(default=list, blank=True)
    activity_days = models.JSONField(default=dict, blank=True)
    quiz_scores = models.JSONField(default=dict, blank=True)
    activity_log = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.full_name} ({self.user.username})'

    @property
    def lessons_completed_count(self) -> int:
        return len(self.completed_lessons or {})

    @property
    def quiz_average(self) -> int:
        scores = list((self.quiz_scores or {}).values())
        if not scores:
            return 0
        return round(sum(scores) / len(scores))

    @property
    def level(self) -> int:
        return (self.xp // 200) + 1

    def to_portal_state(self) -> dict:
        """Serialize profile and progress into the student portal's S format."""
        return {
            'u': {
                'name': self.full_name or self.user.get_full_name() or self.user.username,
                'role': 'Student',
                'goalTxt': self.goal_text,
                'goal': self.daily_goal,
                'bio': self.bio,
                'color': self.avatar_color,
            },
            'done': self.completed_lessons or {},
            'locked': self.locked_lessons or [],
            'xp': self.xp,
            'days': self.activity_days or {},
            'quiz': self.quiz_scores or {},
            'log': self.activity_log or [],
        }

    def update_from_portal_state(self, data: dict) -> None:
        """Persist validated state payload from the student portal."""
        u = data.get('u') or {}
        name = str(u.get('name') or self.full_name or self.user.username).strip()[:80]
        if name:
            self.full_name = name
        self.goal_text = str(u.get('goalTxt') or '')[:120]
        try:
            goal = int(u.get('goal', self.daily_goal))
        except (TypeError, ValueError):
            goal = 1
        self.daily_goal = max(1, min(goal, 10))
        self.bio = str(u.get('bio') or '')[:300]
        color = str(u.get('color') or self.avatar_color)
        if color in AVATAR_COLORS:
            self.avatar_color = color

        try:
            self.xp = max(0, int(data.get('xp', self.xp)))
        except (TypeError, ValueError):
            pass

        locked_set = {str(lid) for lid in (self.locked_lessons or [])}
        if isinstance(data.get('done'), dict):
            self.completed_lessons = {
                k: v for k, v in data['done'].items() if str(k) not in locked_set
            }
        if isinstance(data.get('days'), dict):
            self.activity_days = data['days']
        if isinstance(data.get('quiz'), dict):
            self.quiz_scores = {
                k: v for k, v in data['quiz'].items() if str(k) not in locked_set
            }
        if isinstance(data.get('log'), list):
            self.activity_log = data['log'][:20]
        self.save()


def get_or_create_student_profile(user: User) -> StudentProfile:
    """Return the user's StudentProfile, creating one with defaults if missing."""
    profile, _ = StudentProfile.objects.get_or_create(
        user=user,
        defaults={
            'full_name': user.get_full_name() or user.username,
        },
    )
    return profile


class LessonResource(models.Model):
    """Stores the recording session video and notes for a lesson (1-60)."""

    lesson_id = models.PositiveSmallIntegerField(unique=True)
    recording_title = models.CharField(max_length=150, blank=True, default='')
    recording_url = models.URLField(blank=True, default='')
    recording_file = models.FileField(upload_to='recordings/', blank=True, null=True)
    duration = models.CharField(max_length=30, blank=True, default='')
    session_notes = models.TextField(blank=True, default='')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['lesson_id']

    def __str__(self) -> str:
        return f'Lesson {self.lesson_id:02d} Recording'

    def playback_payload(self) -> dict:
        """Return normalized video playback metadata for YouTube links and uploaded videos."""
        file_url = self.recording_file.url if self.recording_file else ''
        ext_url = (self.recording_url or '').strip()
        embed_url = ''
        ext_video_url = ''

        if ext_url:
            yt = re.search(
                r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/|live/)|youtu\.be/)([A-Za-z0-9_-]{6,})',
                ext_url,
            )
            vm = re.search(r'vimeo\.com/(?:video/)?(\d+)', ext_url)
            if yt:
                embed_url = f'https://www.youtube.com/embed/{yt.group(1)}'
            elif vm:
                embed_url = f'https://player.vimeo.com/video/{vm.group(1)}'
            elif ext_url.lower().endswith(('.mp4', '.webm', '.ogg', '.mov')):
                ext_video_url = ext_url
            else:
                embed_url = ext_url

        video_url = file_url or ext_video_url
        if video_url and embed_url:
            kind = 'both'
        elif video_url:
            kind = 'video'
        elif embed_url:
            kind = 'iframe'
        else:
            kind = 'none'

        return {
            'title': self.recording_title,
            'duration': self.duration,
            'notes': self.session_notes,
            'kind': kind,
            'video_url': video_url,
            'embed_url': embed_url,
            'raw_url': ext_url,
        }


class LessonQuestion(models.Model):
    """Stores a multiple-choice test question for a lesson (1-60)."""

    OPTION_CHOICES = [(0, 'Option A'), (1, 'Option B'), (2, 'Option C'), (3, 'Option D')]

    lesson_id = models.PositiveSmallIntegerField(db_index=True)
    question_text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_option = models.PositiveSmallIntegerField(choices=OPTION_CHOICES, default=0)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['lesson_id', 'order', 'id']

    def __str__(self) -> str:
        return f'L{self.lesson_id:02d}: {self.question_text[:50]}'

    def to_quiz_tuple(self) -> list:
        """Return [question_text, [optA, optB, optC, optD], correct_index]."""
        return [
            self.question_text,
            [self.option_a, self.option_b, self.option_c, self.option_d],
            self.correct_option,
        ]

