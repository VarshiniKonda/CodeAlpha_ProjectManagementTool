from django.contrib.auth import get_user_model
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Notification, Project, ProjectMembership, Task, TaskComment

User = get_user_model()


class TeamFlowTestCase(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', email='owner@example.com', password='StrongPassword!123')
        self.member = User.objects.create_user(username='member', email='member@example.com', password='StrongPassword!123')
        self.outsider = User.objects.create_user(username='outsider', email='outsider@example.com', password='StrongPassword!123')
        self.project = Project.objects.create(name='Launch plan', owner=self.owner)
        ProjectMembership.objects.create(project=self.project, user=self.member)
        self.task = Task.objects.create(project=self.project, title='Prepare roadmap', creator=self.owner, assignee=self.member)

    def test_registration_creates_hashed_user_and_profile_and_logs_in(self):
        response = self.client.post(reverse('register'), {
            'first_name': 'New', 'last_name': 'Member', 'username': 'newuser',
            'email': 'new@example.com', 'password1': 'VeryStrongPass!246',
            'password2': 'VeryStrongPass!246',
        })
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='newuser')
        self.assertTrue(user.check_password('VeryStrongPass!246'))
        self.assertNotEqual(user.password, 'VeryStrongPass!246')
        self.assertTrue(hasattr(user, 'profile'))
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_login_accepts_valid_credentials(self):
        response = self.client.post(reverse('login'), {'username': 'owner', 'password': 'StrongPassword!123'})
        self.assertRedirects(response, reverse('dashboard'))

    def test_project_creation_and_owner_edit(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('project_create'), {
            'name': 'New initiative', 'description': 'A real project',
            'start_date': '2026-01-01', 'deadline': '2026-02-01',
        })
        project = Project.objects.get(name='New initiative')
        self.assertEqual(project.owner, self.owner)
        self.assertRedirects(response, reverse('project_detail', args=[project.pk]))
        response = self.client.post(reverse('project_edit', args=[project.pk]), {
            'name': 'Updated initiative', 'description': 'Updated',
            'start_date': '2026-01-01', 'deadline': '2026-03-01',
        })
        project.refresh_from_db()
        self.assertEqual(project.name, 'Updated initiative')
        self.assertRedirects(response, reverse('project_detail', args=[project.pk]))

    def test_invalid_project_dates_are_rejected(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('project_create'), {
            'name': 'Bad dates', 'description': '', 'start_date': '2026-02-01', 'deadline': '2026-01-01',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Project.objects.filter(name='Bad dates').exists())

    def test_members_can_view_project_but_outsiders_cannot(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse('project_detail', args=[self.project.pk])).status_code, 200)
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(reverse('project_detail', args=[self.project.pk])).status_code, 404)

    def test_dashboard_statistics_are_database_backed_and_scoped(self):
        Task.objects.create(
            project=self.project, title='Completed item', creator=self.owner,
            status=Task.Status.COMPLETED,
        )
        private_project = Project.objects.create(name='Private', owner=self.outsider)
        Task.objects.create(project=private_project, title='Private task', creator=self.outsider)
        self.client.force_login(self.member)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['project_count'], 1)
        self.assertEqual(response.context['task_count'], 2)
        self.assertEqual(response.context['pending_count'], 1)
        self.assertEqual(response.context['completed_count'], 1)

    def test_only_owner_can_edit_project_or_add_members(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse('project_edit', args=[self.project.pk])).status_code, 404)
        response = self.client.post(reverse('project_add_members', args=[self.project.pk]), {'members': [self.outsider.pk]})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(ProjectMembership.objects.filter(project=self.project, user=self.outsider).exists())

    def test_owner_can_add_members(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('project_add_members', args=[self.project.pk]), {'members': [self.outsider.pk]})
        self.assertRedirects(response, reverse('project_detail', args=[self.project.pk]))
        self.assertTrue(ProjectMembership.objects.filter(project=self.project, user=self.outsider).exists())

    def test_owner_can_remove_member_and_only_the_membership_and_assignments_change(self):
        member_comment = TaskComment.objects.create(task=self.task, author=self.member, body='Member discussion')
        owner_comment = TaskComment.objects.create(task=self.task, author=self.owner, body='Owner discussion')
        Notification.objects.create(recipient=self.owner, actor=self.member, task=self.task, message='Member activity')
        other_project = Project.objects.create(name='Other project', owner=self.owner)
        ProjectMembership.objects.create(project=other_project, user=self.member)
        other_task = Task.objects.create(
            project=other_project, title='Keep my other assignment',
            creator=self.owner, assignee=self.member,
        )
        self.client.force_login(self.owner)
        project_page = self.client.get(reverse('project_detail', args=[self.project.pk]))
        remove_url = reverse('project_remove_member', args=[self.project.pk, self.member.pk])
        self.assertContains(project_page, f'action="{remove_url}"')
        self.assertEqual(project_page.content.count(b'fa-user-minus'), 1)

        response = self.client.post(remove_url, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Project member removed')
        self.assertFalse(ProjectMembership.objects.filter(project=self.project, user=self.member).exists())
        self.assertTrue(ProjectMembership.objects.filter(project=other_project, user=self.member).exists())
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())
        self.task.refresh_from_db()
        other_task.refresh_from_db()
        self.assertIsNone(self.task.assignee_id)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())
        self.assertEqual(other_task.assignee_id, self.member.pk)
        self.assertTrue(TaskComment.objects.filter(pk=member_comment.pk, author=self.member).exists())
        self.assertTrue(TaskComment.objects.filter(pk=owner_comment.pk, author=self.owner).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.owner, actor=self.member).exists())

    def test_project_member_cannot_remove_another_member(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('project_remove_member', args=[self.project.pk, self.member.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(ProjectMembership.objects.filter(project=self.project, user=self.member).exists())
        self.task.refresh_from_db()
        self.assertEqual(self.task.assignee_id, self.member.pk)

    def test_project_owner_cannot_be_removed_as_a_member(self):
        ProjectMembership.objects.create(project=self.project, user=self.owner)
        self.client.force_login(self.owner)
        response = self.client.post(reverse('project_remove_member', args=[self.project.pk, self.owner.pk]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'The project owner cannot be removed')
        self.assertTrue(ProjectMembership.objects.filter(project=self.project, user=self.owner).exists())
        self.assertTrue(Project.objects.filter(pk=self.project.pk, owner=self.owner).exists())

    def test_get_request_cannot_remove_project_member(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('project_remove_member', args=[self.project.pk, self.member.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(ProjectMembership.objects.filter(project=self.project, user=self.member).exists())
        self.task.refresh_from_db()
        self.assertEqual(self.task.assignee_id, self.member.pk)

    def test_member_removal_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)
        page = csrf_client.get(reverse('project_detail', args=[self.project.pk]))
        self.assertEqual(page.status_code, 200)
        response = csrf_client.post(reverse('project_remove_member', args=[self.project.pk, self.member.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(ProjectMembership.objects.filter(project=self.project, user=self.member).exists())

    def test_removed_member_loses_access_to_project_and_its_tasks(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('project_remove_member', args=[self.project.pk, self.member.pk]))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse('project_detail', args=[self.project.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('task_detail', args=[self.task.pk])).status_code, 404)
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_member_can_create_task_assigned_to_project_member(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('task_create', args=[self.project.pk]), {
            'title': 'Ship the plan', 'description': 'Get it done', 'assignee': self.owner.pk,
            'priority': Task.Priority.HIGH, 'status': Task.Status.TODO, 'due_date': '2026-12-20',
        })
        created = Task.objects.get(title='Ship the plan')
        self.assertEqual(created.creator, self.member)
        self.assertEqual(created.assignee, self.owner)
        self.assertRedirects(response, reverse('task_detail', args=[created.pk]))

    def test_task_assignment_notifies_assignee(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('task_create', args=[self.project.pk]), {
            'title': 'A fresh assignment', 'description': '', 'assignee': self.owner.pk,
            'priority': Task.Priority.MEDIUM, 'status': Task.Status.TODO, 'due_date': '',
        })
        task = Task.objects.get(title='A fresh assignment')
        self.assertRedirects(response, reverse('task_detail', args=[task.pk]))
        self.assertTrue(Notification.objects.filter(recipient=self.owner, task=task, message__icontains='assigned').exists())

    def test_task_cannot_be_assigned_to_non_member(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('task_create', args=[self.project.pk]), {
            'title': 'Invalid assignment', 'description': '', 'assignee': self.outsider.pk,
            'priority': Task.Priority.MEDIUM, 'status': Task.Status.TODO, 'due_date': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Task.objects.filter(title='Invalid assignment').exists())

    def test_task_status_update_persists_and_notifies_assignee(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('task_update_status', args=[self.task.pk]), {'status': Task.Status.IN_PROGRESS})
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.IN_PROGRESS)
        self.assertRedirects(response, reverse('project_detail', args=[self.project.pk]))
        self.assertTrue(Notification.objects.filter(recipient=self.member, task=self.task, message__icontains='updated').exists())

    def test_invalid_task_status_does_not_change_task(self):
        self.client.force_login(self.owner)
        self.client.post(reverse('task_update_status', args=[self.task.pk]), {'status': 'unknown'})
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.TODO)

    def test_task_filters_search_status_priority_and_assignee(self):
        second = Task.objects.create(
            project=self.project, title='Write release notes', creator=self.owner,
            assignee=self.owner, priority=Task.Priority.HIGH, status=Task.Status.COMPLETED,
        )
        self.client.force_login(self.member)
        response = self.client.get(reverse('project_detail', args=[self.project.pk]), {
            'q': 'release', 'status': Task.Status.COMPLETED, 'priority': Task.Priority.HIGH, 'assignee': self.owner.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, second.title)
        self.assertNotContains(response, self.task.title)

    def test_comments_create_notify_and_only_author_can_delete(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('comment_create', args=[self.task.pk]), {'body': 'I added the draft.'})
        comment = TaskComment.objects.get(body='I added the draft.')
        self.assertEqual(comment.author, self.owner)
        self.assertRedirects(response, reverse('task_detail', args=[self.task.pk]))
        self.assertTrue(Notification.objects.filter(recipient=self.member, task=self.task, message__icontains='commented').exists())
        self.client.force_login(self.member)
        response = self.client.post(reverse('comment_delete', args=[comment.pk]))
        self.assertRedirects(response, reverse('task_detail', args=[self.task.pk]))
        self.assertTrue(TaskComment.objects.filter(pk=comment.pk).exists())
        self.client.force_login(self.owner)
        self.client.post(reverse('comment_delete', args=[comment.pk]))
        self.assertFalse(TaskComment.objects.filter(pk=comment.pk).exists())

    def test_non_member_cannot_comment(self):
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.post(reverse('comment_create', args=[self.task.pk]), {'body': 'No access'}).status_code, 404)
        self.assertFalse(TaskComment.objects.filter(body='No access').exists())

    def test_notifications_are_private_and_can_be_marked_read(self):
        notification = Notification.objects.create(recipient=self.member, actor=self.owner, task=self.task, message='Please review.')
        self.client.force_login(self.member)
        response = self.client.post(reverse('notification_mark_read', args=[notification.pk]))
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)
        self.assertRedirects(response, reverse('notifications'))
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.post(reverse('notification_mark_read', args=[notification.pk])).status_code, 404)

    def test_mark_all_notifications_read_is_scoped_to_user(self):
        own = Notification.objects.create(recipient=self.member, task=self.task, message='Mine')
        other = Notification.objects.create(recipient=self.owner, task=self.task, message='Owner')
        self.client.force_login(self.member)
        self.client.post(reverse('notifications_mark_read'))
        own.refresh_from_db()
        other.refresh_from_db()
        self.assertTrue(own.is_read)
        self.assertFalse(other.is_read)

    def test_private_pages_require_authentication(self):
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('dashboard')}")

    def test_invalid_project_and_task_ids_return_404(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('project_detail', args=[999999])).status_code, 404)
        self.assertEqual(self.client.get(reverse('task_detail', args=[999999])).status_code, 404)

    def test_project_deletion_requires_post(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('project_delete', args=[self.project.pk])).status_code, 405)
        response = self.client.post(reverse('project_delete', args=[self.project.pk]))
        self.assertRedirects(response, reverse('project_list'))
        self.assertFalse(Project.objects.filter(pk=self.project.pk).exists())

    def test_member_can_delete_task_with_post(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('task_delete', args=[self.task.pk]))
        self.assertRedirects(response, reverse('project_detail', args=[self.project.pk]))
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_profile_updates_user_and_profile_fields(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('profile'), {
            'first_name': 'Updated', 'last_name': 'Teammate', 'email': 'updated@example.com',
            'job_title': 'Designer', 'location': 'Pune', 'bio': 'Building thoughtful products.',
        })
        self.assertRedirects(response, reverse('profile'))
        self.member.refresh_from_db()
        self.member.profile.refresh_from_db()
        self.assertEqual(self.member.first_name, 'Updated')
        self.assertEqual(self.member.email, 'updated@example.com')
        self.assertEqual(self.member.profile.job_title, 'Designer')

    def test_profile_shows_delete_account_option(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'Delete account')
        self.assertContains(response, reverse('account_delete'))

    def test_authenticated_user_can_open_account_deletion_page(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse('account_delete'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This action is permanent')
        self.assertContains(response, 'Current password')

    def test_unauthenticated_user_cannot_open_account_deletion_page(self):
        response = self.client.get(reverse('account_delete'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('account_delete')}")
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())

    def test_incorrect_password_does_not_delete_account(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('account_delete'), {
            'password': 'not-the-current-password',
            'confirm_deletion': 'on',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'password you entered is incorrect')
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())
        self.assertTrue(ProjectMembership.objects.filter(project=self.project, user=self.member).exists())

    def test_account_deletion_requires_the_confirmation_checkbox(self):
        self.client.force_login(self.member)
        response = self.client.post(reverse('account_delete'), {
            'password': 'StrongPassword!123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())
        self.assertContains(response, 'This field is required')

    def test_get_request_never_deletes_account(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse('account_delete'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())

    def test_account_deletion_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.member)
        page = csrf_client.get(reverse('account_delete'))
        self.assertEqual(page.status_code, 200)
        response = csrf_client.post(reverse('account_delete'), {
            'password': 'StrongPassword!123',
            'confirm_deletion': 'on',
        })
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())

    def test_owned_projects_block_account_deletion_and_are_protected_by_model(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('account_delete'), {
            'password': 'StrongPassword!123',
            'confirm_deletion': 'on',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'You must transfer ownership of or separately delete every project you own')
        self.assertContains(response, self.project.name)
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(Project.objects.filter(pk=self.project.pk, owner=self.owner).exists())
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())
        with self.assertRaises(ProtectedError):
            self.owner.delete()

    def test_owner_can_transfer_project_to_existing_member(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('project_transfer_ownership', args=[self.project.pk]), {
            'new_owner': self.member.pk,
        })
        self.assertRedirects(response, reverse('account_delete'))
        self.project.refresh_from_db()
        self.assertEqual(self.project.owner, self.member)
        self.assertFalse(ProjectMembership.objects.filter(project=self.project, user=self.member).exists())
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('project_detail', args=[self.project.pk])).status_code, 404)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse('project_detail', args=[self.project.pk])).status_code, 200)

    def test_project_ownership_cannot_be_transferred_to_non_member(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('project_transfer_ownership', args=[self.project.pk]), {
            'new_owner': self.outsider.pk,
        })
        self.assertRedirects(response, reverse('account_delete'))
        self.project.refresh_from_db()
        self.assertEqual(self.project.owner, self.owner)
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

    def test_owner_can_delete_account_after_transferring_project(self):
        project_id = self.project.pk
        task_id = self.task.pk
        owner_id = self.owner.pk
        self.client.force_login(self.owner)
        transfer_response = self.client.post(reverse('project_transfer_ownership', args=[project_id]), {
            'new_owner': self.member.pk,
        })
        self.assertRedirects(transfer_response, reverse('account_delete'))
        delete_response = self.client.post(reverse('account_delete'), {
            'password': 'StrongPassword!123',
            'confirm_deletion': 'on',
        }, follow=True)

        self.assertEqual(delete_response.request['PATH_INFO'], reverse('login'))
        self.assertFalse(User.objects.filter(pk=owner_id).exists())
        self.assertTrue(Project.objects.filter(pk=project_id, owner=self.member).exists())
        self.assertTrue(Task.objects.filter(pk=task_id).exists())

    def test_valid_deletion_logs_out_and_preserves_other_members_data(self):
        own_comment = TaskComment.objects.create(task=self.task, author=self.member, body='My note')
        other_comment = TaskComment.objects.create(task=self.task, author=self.owner, body='Owner note')
        actor_notification = Notification.objects.create(
            recipient=self.owner, actor=self.member, task=self.task, message='Member activity',
        )
        recipient_notification = Notification.objects.create(
            recipient=self.member, actor=self.owner, task=self.task, message='Assigned work',
        )
        member_id = self.member.pk
        project_id = self.project.pk
        task_id = self.task.pk
        self.client.force_login(self.member)
        response = self.client.post(reverse('account_delete'), {
            'password': 'StrongPassword!123',
            'confirm_deletion': 'on',
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.request['PATH_INFO'], reverse('login'))
        self.assertContains(response, 'Your TeamFlow account has been permanently deleted')
        self.assertFalse(User.objects.filter(pk=member_id).exists())
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertFalse(ProjectMembership.objects.filter(project_id=project_id, user_id=member_id).exists())
        self.assertTrue(Project.objects.filter(pk=project_id, owner=self.owner).exists())
        task = Task.objects.get(pk=task_id)
        self.assertIsNone(task.assignee_id)
        self.assertEqual(task.creator_id, self.owner.pk)
        self.assertFalse(TaskComment.objects.filter(pk=own_comment.pk).exists())
        self.assertTrue(TaskComment.objects.filter(pk=other_comment.pk, author=self.owner).exists())
        actor_notification.refresh_from_db()
        self.assertIsNone(actor_notification.actor_id)
        self.assertFalse(Notification.objects.filter(pk=recipient_notification.pk).exists())
