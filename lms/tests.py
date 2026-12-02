import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import LessonQuestion, LessonResource, StudentProfile


class LMSPortalTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='admin_test',
            email='admin@example.com',
            password='adminpass123',
        )
        self.student = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='studentpass123',
            first_name='Alice',
        )
        self.profile = StudentProfile.objects.create(
            user=self.student,
            full_name='Alice Learner',
            goal_text='Build AI Agents',
            daily_goal=2,
        )

    def test_student_portal_requires_login(self):
        resp = self.client.get(reverse('student_portal'))
        self.assertRedirects(resp, '/login/?next=/')

    def test_student_login_and_state_persistence(self):
        resp = self.client.post(reverse('student_login'), {
            'username': 'alice',
            'password': 'studentpass123',
        })
        self.assertRedirects(resp, reverse('student_portal'))

        portal_resp = self.client.get(reverse('student_portal'))
        self.assertEqual(portal_resp.status_code, 200)
        self.assertContains(portal_resp, 'Nconix AI Academy Lab')

        payload = {
            'u': {
                'name': 'Alice Updated',
                'role': 'Student',
                'goalTxt': 'Master LLMs',
                'goal': 3,
                'bio': 'AI enthusiast',
                'color': '#0ea5a4',
            },
            'done': {'1': 1733123456789},
            'xp': 80,
            'days': {'2026-12-02': 2},
            'quiz': {'1': 100},
            'log': [{'m': 'Completed Lesson 01', 't': 1733123456789}],
        }
        api_resp = self.client.post(
            reverse('portal_state_api'),
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(api_resp.status_code, 200)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.full_name, 'Alice Updated')
        self.assertEqual(self.profile.xp, 80)
        self.assertEqual(self.profile.lessons_completed_count, 1)
        self.assertEqual(self.profile.quiz_average, 100)

    def test_inactive_student_cannot_login(self):
        self.student.is_active = False
        self.student.save()
        resp = self.client.post(reverse('student_login'), {
            'username': 'alice',
            'password': 'studentpass123',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Invalid username or password.')

    def test_student_cannot_access_admin_portal(self):
        self.client.login(username='alice', password='studentpass123')
        resp = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_create_and_manage_student(self):
        resp = self.client.post(reverse('student_login'), {
            'username': 'admin_test',
            'password': 'adminpass123',
        })
        self.assertRedirects(resp, reverse('admin_dashboard'))
        self.assertFalse(StudentProfile.objects.filter(user=self.admin).exists())

        # Admin previewing student portal does not create a StudentProfile in DB
        self.client.get(reverse('student_portal'))
        self.client.post(reverse('portal_state_api'), data='{"xp": 99}', content_type='application/json')
        self.assertFalse(StudentProfile.objects.filter(user=self.admin).exists())

        # Create student
        create_resp = self.client.post(reverse('admin_create_student'), {
            'username': 'bob',
            'full_name': 'Bob Builder',
            'email': 'bob@example.com',
            'password': 'bobpassword123',
            'goal_text': 'Learn ML',
            'daily_goal': '1',
            'avatar_color': '#4f46e5',
        })
        self.assertRedirects(create_resp, reverse('admin_dashboard'))
        bob = User.objects.get(username='bob')
        self.assertEqual(bob.student_profile.full_name, 'Bob Builder')

        # Edit student and reset password
        edit_resp = self.client.post(reverse('admin_student_detail', args=[bob.id]), {
            'full_name': 'Bob Senior',
            'email': 'bob2@example.com',
            'goal_text': 'Deep Learning',
            'daily_goal': '3',
            'bio': 'Updated bio',
            'avatar_color': '#f59e0b',
            'is_active': 'on',
            'new_password': 'newbobpassword123',
        })
        self.assertRedirects(edit_resp, reverse('admin_student_detail', args=[bob.id]))
        bob.refresh_from_db()
        self.assertEqual(bob.student_profile.full_name, 'Bob Senior')
        self.assertTrue(bob.check_password('newbobpassword123'))

        # Toggle active
        toggle_resp = self.client.post(reverse('admin_toggle_student_active', args=[bob.id]))
        self.assertRedirects(toggle_resp, reverse('admin_dashboard'))
        bob.refresh_from_db()
        self.assertFalse(bob.is_active)

        # Reset progress
        bob.student_profile.xp = 150
        bob.student_profile.completed_lessons = {'1': 123}
        bob.student_profile.save()
        reset_resp = self.client.post(reverse('admin_reset_student_progress', args=[bob.id]))
        self.assertRedirects(reset_resp, reverse('admin_student_detail', args=[bob.id]))
        bob.student_profile.refresh_from_db()
        self.assertEqual(bob.student_profile.xp, 0)
        self.assertEqual(bob.student_profile.completed_lessons, {})

        # Delete student
        del_resp = self.client.post(reverse('admin_delete_student', args=[bob.id]))
        self.assertRedirects(del_resp, reverse('admin_dashboard'))
        self.assertFalse(User.objects.filter(username='bob').exists())

    def test_admin_can_manage_lesson_recording_and_test(self):
        self.client.login(username='admin_test', password='adminpass123')

        lessons_resp = self.client.get(reverse('admin_lessons'))
        self.assertEqual(lessons_resp.status_code, 200)
        self.assertContains(lessons_resp, 'Introduction to Artificial Intelligence')

        # Save recording session (YouTube URL)
        rec_resp = self.client.post(reverse('admin_lesson_detail', args=[2]), {
            'action': 'save_recording',
            'recording_title': 'History of AI Session',
            'recording_url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            'duration': '22 min',
            'session_notes': 'Covers Turing test and AI winters.',
        })
        self.assertRedirects(rec_resp, reverse('admin_lesson_detail', args=[2]))
        res = LessonResource.objects.get(lesson_id=2)
        self.assertEqual(res.playback_payload()['kind'], 'iframe')
        self.assertIn('youtube.com/embed/dQw4w9WgXcQ', res.playback_payload()['embed_url'])

        # Add a custom test question
        q_resp = self.client.post(reverse('admin_lesson_detail', args=[2]), {
            'action': 'add_question',
            'question_text': 'Who proposed the Turing Test?',
            'option_a': 'Alan Turing',
            'option_b': 'Ada Lovelace',
            'option_c': 'Isaac Newton',
            'option_d': 'Grace Hopper',
            'correct_option': '0',
        })
        self.assertRedirects(q_resp, reverse('admin_lesson_detail', args=[2]))
        q = LessonQuestion.objects.get(lesson_id=2)
        self.assertEqual(q.question_text, 'Who proposed the Turing Test?')

        # Student portal includes lesson-media for all 60 lessons
        self.client.login(username='alice', password='studentpass123')
        portal_resp = self.client.get(reverse('student_portal'))
        self.assertEqual(portal_resp.status_code, 200)
        self.assertContains(portal_resp, 'id="lesson-media"')
        self.assertContains(portal_resp, 'Who proposed the Turing Test?')

        # Default AI test has 10 questions per lesson
        from .curriculum import default_questions_for_lesson
        self.assertEqual(len(default_questions_for_lesson(1)), 10)
        self.assertEqual(len(default_questions_for_lesson(60)), 10)

        # Delete question as admin
        self.client.login(username='admin_test', password='adminpass123')
        del_q_resp = self.client.post(reverse('admin_delete_question', args=[2, q.id]))
        self.assertRedirects(del_q_resp, reverse('admin_lesson_detail', args=[2]))
        self.assertFalse(LessonQuestion.objects.filter(pk=q.id).exists())

    def test_admin_can_lock_and_unlock_lessons_for_student(self):
        self.client.login(username='admin_test', password='adminpass123')

        # Lock Lesson 02 for alice
        resp = self.client.post(reverse('admin_toggle_lesson_lock', args=[self.student.id]), {
            'mode': 'single',
            'lesson_id': '2',
        })
        self.assertRedirects(resp, reverse('admin_student_detail', args=[self.student.id]))
        self.profile.refresh_from_db()
        self.assertIn(2, self.profile.locked_lessons)

        # Lock Phase 1
        self.client.post(reverse('admin_toggle_lesson_lock', args=[self.student.id]), {
            'mode': 'phase_lock',
            'phase_index': '0',
        })
        self.profile.refresh_from_db()
        self.assertTrue(all(lid in self.profile.locked_lessons for lid in range(1, 11)))

        # Student API cannot mark locked lesson 2 as done
        self.client.login(username='alice', password='studentpass123')
        self.client.post(
            reverse('portal_state_api'),
            data=json.dumps({
                'u': {'name': 'Alice Learner', 'goal': 2, 'color': '#4f46e5'},
                'done': {'2': 1733123456789},
                'quiz': {'2': 100},
                'xp': 50,
            }),
            content_type='application/json',
        )
        self.profile.refresh_from_db()
        self.assertNotIn('2', self.profile.completed_lessons)
        self.assertNotIn('2', self.profile.quiz_scores)

        # Admin unlocks all
        self.client.login(username='admin_test', password='adminpass123')
        self.client.post(reverse('admin_toggle_lesson_lock', args=[self.student.id]), {
            'mode': 'unlock_all',
        })
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.locked_lessons, [])
