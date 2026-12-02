import json
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import Http404, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .curriculum import LESSONS, LESSONS_BY_ID, PHASES as CURRICULUM_PHASES, default_questions_for_lesson
from .forms import LessonQuestionForm, LessonResourceForm, StudentCreateForm, StudentEditForm
from .models import AVATAR_COLORS, LessonQuestion, LessonResource, StudentProfile, get_or_create_student_profile


PHASES = [
    {'name': 'Phase 1 – AI Fundamentals', 'level': 'Beginner', 'color': '#6366f1', 'start': 1, 'end': 10},
    {'name': 'Phase 2 – Mathematics and Data', 'level': 'Beginner to Intermediate', 'color': '#0ea5a4', 'start': 11, 'end': 18},
    {'name': 'Phase 3 – Machine Learning', 'level': 'Intermediate', 'color': '#f59e0b', 'start': 19, 'end': 30},
    {'name': 'Phase 4 – Deep Learning', 'level': 'Intermediate to Advanced', 'color': '#ec4899', 'start': 31, 'end': 38},
    {'name': 'Phase 5 – Generative AI and LLMs', 'level': 'Advanced', 'color': '#8b5cf6', 'start': 39, 'end': 48},
    {'name': 'Phase 6 – AI Agent Development', 'level': 'Advanced', 'color': '#ef4444', 'start': 49, 'end': 60},
]


def staff_required(view_func):
    """Require an authenticated staff/superuser; otherwise redirect to common login."""
    @wraps(view_func)
    @login_required(login_url='/login/')
    def _wrapped(request, *args, **kwargs):
        if not (request.user.is_staff or request.user.is_superuser):
            return HttpResponseForbidden('Admin access required.')
        return view_func(request, *args, **kwargs)
    return _wrapped


def _get_student_or_404(user_id: int) -> tuple[User, StudentProfile]:
    student = get_object_or_404(User, pk=user_id, is_staff=False, is_superuser=False)
    profile = get_or_create_student_profile(student)
    return student, profile


@require_http_methods(['GET', 'POST'])
def student_login_view(request):
    if request.user.is_authenticated:
        if request.user.is_staff or request.user.is_superuser:
            return redirect('admin_dashboard')
        return redirect('student_portal')

    error = ''
    username_val = ''
    if request.method == 'POST':
        username_val = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username_val, password=password)
        if user is None:
            error = 'Invalid username or password.'
        elif not user.is_active:
            error = 'This student account has been deactivated. Contact your administrator.'
        else:
            login(request, user)
            if user.is_staff or user.is_superuser:
                return redirect('admin_dashboard')
            return redirect(request.POST.get('next') or 'student_portal')

    return render(request, 'lms/student_login.html', {
        'error': error,
        'username': username_val,
        'next': request.GET.get('next', ''),
    })


@require_http_methods(['GET', 'POST'])
def admin_login_view(request):
    return redirect('student_login')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('student_login')


def _build_lesson_media() -> dict:
    """Build per-lesson recording and test quiz payloads for lessons 1-60."""
    resources = {r.lesson_id: r for r in LessonResource.objects.all()}
    questions_by_lesson: dict[int, list] = {}
    for q in LessonQuestion.objects.all():
        questions_by_lesson.setdefault(q.lesson_id, []).append(q.to_quiz_tuple())

    payload = {}
    for lid in range(1, 61):
        res = resources.get(lid)
        rec = res.playback_payload() if res else {
            'title': '',
            'duration': '',
            'notes': '',
            'kind': 'none',
            'video_url': '',
            'embed_url': '',
            'raw_url': '',
        }
        quiz = questions_by_lesson.get(lid)
        if not quiz:
            quiz = [
                [item['question_text'], item['options'], item['correct_option']]
                for item in default_questions_for_lesson(lid)
            ]
        payload[str(lid)] = {'rec': rec, 'quiz': quiz}
    return payload


def _admin_preview_state(user: User) -> dict:
    """In-memory portal state for admin preview (no StudentProfile stored in DB)."""
    return {
        'u': {
            'name': f'{user.username} (Admin Preview)',
            'role': 'Admin Preview',
            'goalTxt': '',
            'goal': 1,
            'bio': '',
            'color': '#4f46e5',
        },
        'done': {},
        'locked': [],
        'xp': 0,
        'days': {},
        'quiz': {},
        'log': [],
    }


@login_required(login_url='/login/')
def student_portal_view(request):
    is_admin = request.user.is_staff or request.user.is_superuser
    if is_admin:
        initial_state = _admin_preview_state(request.user)
    else:
        initial_state = get_or_create_student_profile(request.user).to_portal_state()
    return render(request, 'lms/student_portal.html', {
        'initial_state': initial_state,
        'lesson_media': _build_lesson_media(),
        'username': request.user.username,
        'is_admin': is_admin,
    })


@login_required(login_url='/login/')
@require_http_methods(['GET', 'POST'])
def portal_state_api(request):
    if request.user.is_staff or request.user.is_superuser:
        if request.method == 'GET':
            return JsonResponse(_admin_preview_state(request.user))
        return JsonResponse({'ok': True, 'preview': True})

    profile = get_or_create_student_profile(request.user)
    if request.method == 'GET':
        return JsonResponse(profile.to_portal_state())

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({'error': 'JSON object expected.'}, status=400)

    profile.update_from_portal_state(payload)
    return JsonResponse({'ok': True, 'state': profile.to_portal_state()})


@staff_required
def admin_dashboard_view(request):
    query = request.GET.get('q', '').strip()
    students_qs = User.objects.filter(is_staff=False, is_superuser=False).select_related('student_profile')
    if query:
        students_qs = students_qs.filter(
            Q(username__icontains=query)
            | Q(email__icontains=query)
            | Q(student_profile__full_name__icontains=query)
        )
    students_qs = students_qs.order_by('-date_joined')

    student_rows = []
    total_xp = 0
    total_lessons = 0
    active_count = 0
    quiz_avgs = []

    all_students = User.objects.filter(is_staff=False, is_superuser=False).select_related('student_profile')
    for u in all_students:
        prof = get_or_create_student_profile(u)
        if u.is_active:
            active_count += 1
        total_xp += prof.xp
        total_lessons += prof.lessons_completed_count
        if prof.quiz_scores:
            quiz_avgs.append(prof.quiz_average)

    for u in students_qs:
        prof = get_or_create_student_profile(u)
        student_rows.append({'user': u, 'profile': prof})

    return render(request, 'lms/admin_dashboard.html', {
        'students': student_rows,
        'query': query,
        'total_students': all_students.count(),
        'active_students': active_count,
        'total_lessons': total_lessons,
        'total_xp': total_xp,
        'avg_quiz': round(sum(quiz_avgs) / len(quiz_avgs)) if quiz_avgs else 0,
    })


@staff_required
@require_http_methods(['GET', 'POST'])
def admin_create_student_view(request):
    if request.method == 'POST':
        form = StudentCreateForm(request.POST)
        if form.is_valid():
            profile = form.save()
            messages.success(request, f'Student "{profile.full_name}" ({profile.user.username}) created.')
            return redirect('admin_dashboard')
    else:
        form = StudentCreateForm()

    return render(request, 'lms/admin_student_create.html', {
        'form': form,
        'colors': AVATAR_COLORS,
    })


@staff_required
@require_http_methods(['GET', 'POST'])
def admin_student_detail_view(request, user_id: int):
    student, profile = _get_student_or_404(user_id)

    if request.method == 'POST':
        form = StudentEditForm(request.POST)
        if form.is_valid():
            form.save(profile)
            messages.success(request, f'Updated student "{profile.full_name}".')
            return redirect('admin_student_detail', user_id=student.id)
    else:
        form = StudentEditForm(initial={
            'full_name': profile.full_name,
            'email': student.email,
            'goal_text': profile.goal_text,
            'daily_goal': profile.daily_goal,
            'bio': profile.bio,
            'avatar_color': profile.avatar_color,
            'is_active': student.is_active,
        })

    done_ids = {int(k) for k in (profile.completed_lessons or {}).keys() if str(k).isdigit()}
    locked_ids = {int(k) for k in (profile.locked_lessons or []) if str(k).isdigit()}
    quiz_map = profile.quiz_scores or {}
    phase_progress = []
    lesson_locks_by_phase = []
    for p_idx, ph in enumerate(CURRICULUM_PHASES):
        total = ph['end'] - ph['start'] + 1
        completed = sum(1 for lid in range(ph['start'], ph['end'] + 1) if lid in done_ids)
        pct = round((completed / total) * 100)
        phase_progress.append({
            'name': ph['name'],
            'level': ph['level'],
            'color': ph['color'],
            'completed': completed,
            'total': total,
            'pct': pct,
        })
        ph_lessons = []
        for lid in range(ph['start'], ph['end'] + 1):
            ph_lessons.append({
                'id': lid,
                'title': LESSONS_BY_ID[lid]['title'],
                'is_locked': lid in locked_ids,
                'is_done': lid in done_ids,
                'quiz_score': quiz_map.get(str(lid)),
            })
        lesson_locks_by_phase.append({
            'index': p_idx,
            'name': ph['name'],
            'color': ph['color'],
            'lessons': ph_lessons,
        })

    return render(request, 'lms/admin_student_detail.html', {
        'student': student,
        'profile': profile,
        'form': form,
        'colors': AVATAR_COLORS,
        'phase_progress': phase_progress,
        'lesson_locks_by_phase': lesson_locks_by_phase,
        'locked_count': len(locked_ids),
    })


@staff_required
@require_POST
def admin_toggle_student_active_view(request, user_id: int):
    student, profile = _get_student_or_404(user_id)
    student.is_active = not student.is_active
    student.save(update_fields=['is_active'])
    state_label = 'activated' if student.is_active else 'deactivated'
    messages.success(request, f'Student "{profile.full_name}" {state_label}.')
    return redirect(request.POST.get('next') or 'admin_dashboard')


@staff_required
@require_POST
def admin_reset_student_progress_view(request, user_id: int):
    student, profile = _get_student_or_404(user_id)
    profile.xp = 0
    profile.completed_lessons = {}
    profile.activity_days = {}
    profile.quiz_scores = {}
    profile.activity_log = []
    profile.save()
    messages.success(request, f'Progress reset for "{profile.full_name}".')
    return redirect('admin_student_detail', user_id=student.id)


@staff_required
@require_POST
def admin_delete_student_view(request, user_id: int):
    student, profile = _get_student_or_404(user_id)
    name = profile.full_name
    student.delete()
    messages.success(request, f'Student "{name}" deleted.')
    return redirect('admin_dashboard')


@staff_required
def admin_lessons_view(request):
    resources = {r.lesson_id: r for r in LessonResource.objects.all()}
    q_counts = {
        row['lesson_id']: row['total']
        for row in LessonQuestion.objects.values('lesson_id').annotate(total=Count('id'))
    }

    phases_data = []
    for ph in CURRICULUM_PHASES:
        rows = []
        for lid in range(ph['start'], ph['end'] + 1):
            meta = LESSONS_BY_ID[lid]
            res = resources.get(lid)
            has_rec = bool(res and (res.recording_file or res.recording_url))
            rows.append({
                'id': lid,
                'title': meta['title'],
                'has_recording': has_rec,
                'recording_title': res.recording_title if res else '',
                'duration': res.duration if res else '',
                'question_count': q_counts.get(lid, 0),
            })
        phases_data.append({
            'name': ph['name'],
            'level': ph['level'],
            'color': ph['color'],
            'lessons': rows,
        })

    return render(request, 'lms/admin_lessons.html', {
        'phases': phases_data,
        'total_lessons': len(LESSONS),
        'recordings_count': sum(
            1 for r in resources.values() if r.recording_file or r.recording_url
        ),
    })


@staff_required
@require_http_methods(['GET', 'POST'])
def admin_lesson_detail_view(request, lesson_id: int):
    if lesson_id not in LESSONS_BY_ID:
        raise Http404('Lesson not found.')
    meta = LESSONS_BY_ID[lesson_id]
    resource, _ = LessonResource.objects.get_or_create(lesson_id=lesson_id)

    if request.method == 'POST':
        action = request.POST.get('action', 'save_recording')
        if action == 'save_recording':
            rec_form = LessonResourceForm(request.POST, request.FILES, instance=resource)
            q_form = LessonQuestionForm()
            if rec_form.is_valid():
                obj = rec_form.save(commit=False)
                if rec_form.cleaned_data.get('clear_file') and obj.recording_file:
                    obj.recording_file.delete(save=False)
                    obj.recording_file = None
                obj.save()
                messages.success(request, f'Saved recording session for Lesson {lesson_id:02d}.')
                return redirect('admin_lesson_detail', lesson_id=lesson_id)
        elif action == 'add_question':
            rec_form = LessonResourceForm(instance=resource)
            q_form = LessonQuestionForm(request.POST)
            if q_form.is_valid():
                q = q_form.save(commit=False)
                q.lesson_id = lesson_id
                q.order = LessonQuestion.objects.filter(lesson_id=lesson_id).count() + 1
                q.save()
                messages.success(request, f'Added test question to Lesson {lesson_id:02d}.')
                return redirect('admin_lesson_detail', lesson_id=lesson_id)
        else:
            rec_form = LessonResourceForm(instance=resource)
            q_form = LessonQuestionForm()
    else:
        rec_form = LessonResourceForm(instance=resource)
        q_form = LessonQuestionForm()

    questions = LessonQuestion.objects.filter(lesson_id=lesson_id)
    return render(request, 'lms/admin_lesson_detail.html', {
        'lesson': meta,
        'resource': resource,
        'playback': resource.playback_payload(),
        'rec_form': rec_form,
        'q_form': q_form,
        'questions': questions,
    })


@staff_required
@require_POST
def admin_toggle_lesson_lock_view(request, user_id: int):
    student, profile = _get_student_or_404(user_id)
    locked = {int(k) for k in (profile.locked_lessons or []) if str(k).isdigit()}
    mode = request.POST.get('mode', 'single')

    if mode == 'single':
        try:
            lid = int(request.POST.get('lesson_id', 0))
        except (TypeError, ValueError):
            lid = 0
        if lid in LESSONS_BY_ID:
            if lid in locked:
                locked.remove(lid)
                messages.success(request, f'Unlocked Lesson {lid:02d} for "{profile.full_name}".')
            else:
                locked.add(lid)
                messages.success(request, f'Locked Lesson {lid:02d} for "{profile.full_name}".')
    elif mode in ('phase_lock', 'phase_unlock'):
        try:
            p_idx = int(request.POST.get('phase_index', -1))
        except (TypeError, ValueError):
            p_idx = -1
        if 0 <= p_idx < len(CURRICULUM_PHASES):
            ph = CURRICULUM_PHASES[p_idx]
            ids = set(range(ph['start'], ph['end'] + 1))
            if mode == 'phase_lock':
                locked |= ids
                messages.success(request, f'Locked {ph["name"]} for "{profile.full_name}".')
            else:
                locked -= ids
                messages.success(request, f'Unlocked {ph["name"]} for "{profile.full_name}".')
    elif mode == 'unlock_all':
        locked = set()
        messages.success(request, f'Unlocked all 60 lessons for "{profile.full_name}".')
    elif mode == 'lock_all_except_first':
        locked = set(range(2, 61))
        messages.success(request, f'Locked Lessons 02–60 (Lesson 01 unlocked) for "{profile.full_name}".')
    elif mode == 'lock_all':
        locked = set(range(1, 61))
        messages.success(request, f'Locked all 60 lessons for "{profile.full_name}".')

    profile.locked_lessons = sorted(locked)
    profile.save(update_fields=['locked_lessons', 'updated_at'])
    return redirect('admin_student_detail', user_id=student.id)


@staff_required
@require_POST
def admin_delete_question_view(request, lesson_id: int, question_id: int):
    q = get_object_or_404(LessonQuestion, pk=question_id, lesson_id=lesson_id)
    q.delete()
    messages.success(request, 'Test question deleted.')
    return redirect('admin_lesson_detail', lesson_id=lesson_id)
