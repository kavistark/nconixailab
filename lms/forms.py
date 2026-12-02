from django import forms
from django.contrib.auth.models import User

from .models import AVATAR_COLORS, LessonQuestion, LessonResource, StudentProfile


COLOR_CHOICES = [(c, c) for c in AVATAR_COLORS]


class StudentCreateForm(forms.Form):
    """Form for admins to create a new student user and profile."""

    username = forms.CharField(max_length=150)
    full_name = forms.CharField(max_length=80)
    email = forms.EmailField(required=False)
    password = forms.CharField(widget=forms.PasswordInput, min_length=6)
    goal_text = forms.CharField(max_length=120, required=False, label='Learning goal')
    daily_goal = forms.ChoiceField(choices=[(1, '1'), (2, '2'), (3, '3')], initial=1)
    avatar_color = forms.ChoiceField(choices=COLOR_CHOICES, initial=AVATAR_COLORS[0])

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('A user with this username already exists.')
        return username

    def save(self) -> StudentProfile:
        data = self.cleaned_data
        user = User.objects.create_user(
            username=data['username'],
            email=data.get('email', ''),
            password=data['password'],
            first_name=data['full_name'][:30],
            is_staff=False,
            is_superuser=False,
            is_active=True,
        )
        return StudentProfile.objects.create(
            user=user,
            full_name=data['full_name'].strip(),
            goal_text=data.get('goal_text', '').strip(),
            daily_goal=int(data['daily_goal']),
            avatar_color=data['avatar_color'],
        )


class StudentEditForm(forms.Form):
    """Form for admins to update a student's details, status, or password."""

    full_name = forms.CharField(max_length=80)
    email = forms.EmailField(required=False)
    goal_text = forms.CharField(max_length=120, required=False, label='Learning goal')
    daily_goal = forms.ChoiceField(choices=[(1, '1'), (2, '2'), (3, '3')])
    bio = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), max_length=300, required=False)
    avatar_color = forms.ChoiceField(choices=COLOR_CHOICES)
    is_active = forms.BooleanField(required=False, label='Account active')
    new_password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        min_length=6,
        help_text='Leave blank to keep the current password.',
    )

    def save(self, profile: StudentProfile) -> StudentProfile:
        data = self.cleaned_data
        user = profile.user
        user.email = data.get('email', '')
        user.first_name = data['full_name'][:30]
        user.is_active = bool(data.get('is_active'))
        if data.get('new_password'):
            user.set_password(data['new_password'])
        user.save()

        profile.full_name = data['full_name'].strip()
        profile.goal_text = data.get('goal_text', '').strip()
        profile.daily_goal = int(data['daily_goal'])
        profile.bio = data.get('bio', '').strip()
        profile.avatar_color = data['avatar_color']
        profile.save()
        return profile


class LessonResourceForm(forms.ModelForm):
    """Form for admins to attach a recording session URL/file and notes to a lesson."""

    clear_file = forms.BooleanField(required=False, label='Remove uploaded video file')

    class Meta:
        model = LessonResource
        fields = ['recording_title', 'recording_url', 'recording_file', 'duration', 'session_notes']
        widgets = {
            'session_notes': forms.Textarea(attrs={'rows': 4}),
        }


class LessonQuestionForm(forms.ModelForm):
    """Form for admins to add a multiple-choice test question to a lesson."""

    class Meta:
        model = LessonQuestion
        fields = ['question_text', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_option']
        widgets = {
            'question_text': forms.Textarea(attrs={'rows': 2}),
        }
