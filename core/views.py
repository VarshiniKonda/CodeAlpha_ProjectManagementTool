from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AddMembersForm, CommentForm, DeleteAccountForm, ProfileForm, ProjectForm, RegistrationForm, TaskForm, TransferProjectOwnershipForm
from .models import Notification, Project, ProjectMembership, Task, TaskComment


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Welcome to TeamFlow. Your account is ready.')
        return redirect('dashboard')
    return render(request, 'registration/register.html', {'form': form})


class TeamFlowLoginView(LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = True


def accessible_projects(user):
    return Project.objects.filter(Q(owner=user) | Q(memberships__user=user)).distinct()


def get_project_for_user(user, project_id):
    return get_object_or_404(accessible_projects(user).prefetch_related('memberships__user'), pk=project_id)


def is_project_owner(project, user):
    return project.owner_id == user.pk


def notify_user(recipient, actor, task, message):
    if recipient and recipient.pk != actor.pk:
        Notification.objects.create(recipient=recipient, actor=actor, task=task, message=message)


def touch_project(project):
    project.updated_at = timezone.now()
    Project.objects.filter(pk=project.pk).update(updated_at=project.updated_at)


@login_required
def dashboard(request):
    projects = accessible_projects(request.user)
    tasks = Task.objects.filter(project__in=projects).select_related('project', 'assignee')
    today = timezone.localdate()
    context = {
        'project_count': projects.count(),
        'task_count': tasks.count(),
        'pending_count': tasks.filter(status=Task.Status.TODO).count(),
        'in_progress_count': tasks.filter(status=Task.Status.IN_PROGRESS).count(),
        'completed_count': tasks.filter(status=Task.Status.COMPLETED).count(),
        'recent_projects': projects.annotate(task_count=Count('tasks')).order_by('-updated_at')[:5],
        'my_tasks': tasks.filter(assignee=request.user).exclude(status=Task.Status.COMPLETED).order_by('due_date', '-updated_at')[:6],
        'upcoming_tasks': tasks.filter(due_date__gte=today, due_date__lte=today + timedelta(days=14)).exclude(status=Task.Status.COMPLETED).order_by('due_date')[:6],
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def project_list(request):
    projects = list(accessible_projects(request.user).annotate(
        task_count=Count('tasks', distinct=True),
        completed_count=Count('tasks', filter=Q(tasks__status=Task.Status.COMPLETED), distinct=True),
        member_count=Count('memberships', distinct=True),
    ))
    for project in projects:
        project.completion_percent = round(project.completed_count * 100 / project.task_count) if project.task_count else 0
    return render(request, 'core/project_list.html', {'projects': projects})


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        messages.success(request, 'Project created. Invite your team to get started.')
        return redirect('project_detail', project_id=project.pk)
    return render(request, 'core/project_form.html', {'form': form, 'page_title': 'Create project'})


@login_required
def project_detail(request, project_id):
    project = get_project_for_user(request.user, project_id)
    tasks = project.tasks.select_related('assignee', 'creator')
    status = request.GET.get('status', '')
    priority = request.GET.get('priority', '')
    assignee = request.GET.get('assignee', '')
    search = request.GET.get('q', '').strip()
    if status in Task.Status.values:
        tasks = tasks.filter(status=status)
    if priority in Task.Priority.values:
        tasks = tasks.filter(priority=priority)
    if assignee.isdigit():
        tasks = tasks.filter(assignee_id=assignee)
    if search:
        tasks = tasks.filter(Q(title__icontains=search) | Q(description__icontains=search))
    all_tasks = list(tasks)
    columns = [
        (Task.Status.TODO, 'To Do'),
        (Task.Status.IN_PROGRESS, 'In Progress'),
        (Task.Status.COMPLETED, 'Completed'),
    ]
    member_users = [project.owner] + [membership.user for membership in project.memberships.select_related('user')]
    return render(request, 'core/project_detail.html', {
        'project': project,
        'tasks': all_tasks,
        'columns': [(value, label, [task for task in all_tasks if task.status == value]) for value, label in columns],
        'members': member_users,
        'member_form': AddMembersForm(project=project),
        'status_choices': Task.Status.choices,
        'priority_choices': Task.Priority.choices,
        'filters': {'status': status, 'priority': priority, 'assignee': assignee, 'q': search},
        'can_manage': is_project_owner(project, request.user),
        'today': timezone.localdate(),
    })


@login_required
def project_edit(request, project_id):
    project = get_object_or_404(Project, pk=project_id, owner=request.user)
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Project details updated.')
        return redirect('project_detail', project_id=project.pk)
    return render(request, 'core/project_form.html', {'form': form, 'project': project, 'page_title': 'Edit project'})


@login_required
@require_POST
def project_delete(request, project_id):
    project = get_object_or_404(Project, pk=project_id, owner=request.user)
    project.delete()
    messages.success(request, 'Project and its tasks were deleted.')
    return redirect('project_list')


@login_required
@require_POST
def project_add_members(request, project_id):
    project = get_object_or_404(Project, pk=project_id, owner=request.user)
    form = AddMembersForm(request.POST, project=project)
    if form.is_valid():
        ProjectMembership.objects.bulk_create(
            [ProjectMembership(project=project, user=user) for user in form.cleaned_data['members']],
            ignore_conflicts=True,
        )
        touch_project(project)
        messages.success(request, 'Project members updated.')
    else:
        messages.error(request, 'Please choose valid team members.')
    return redirect('project_detail', project_id=project.pk)


@login_required
@require_POST
def project_remove_member(request, project_id, member_id):
    project = get_object_or_404(Project, pk=project_id, owner=request.user)
    if member_id == project.owner_id:
        messages.error(request, 'The project owner cannot be removed from the project.')
        return redirect('project_detail', project_id=project.pk)

    membership = get_object_or_404(ProjectMembership, project=project, user_id=member_id)
    with transaction.atomic():
        membership.delete()
        Task.objects.filter(project=project, assignee_id=member_id).update(
            assignee=None,
            updated_at=timezone.now(),
        )
        touch_project(project)

    messages.success(request, 'Project member removed. Their tasks remain and are now unassigned.')
    return redirect('project_detail', project_id=project.pk)


@login_required
def task_create(request, project_id):
    project = get_project_for_user(request.user, project_id)
    form = TaskForm(request.POST or None, project=project)
    if request.method == 'POST' and form.is_valid():
        task = form.save(commit=False)
        task.creator = request.user
        task.full_clean()
        task.save()
        touch_project(project)
        if task.assignee:
            notify_user(task.assignee, request.user, task, f'{request.user.get_full_name() or request.user.username} assigned you “{task.title}”.')
        messages.success(request, 'Task created successfully.')
        return redirect('task_detail', task_id=task.pk)
    return render(request, 'core/task_form.html', {'form': form, 'project': project, 'page_title': 'Create task'})


@login_required
def task_detail(request, task_id):
    task = get_object_or_404(Task.objects.select_related('project', 'assignee', 'creator'), pk=task_id)
    project = get_project_for_user(request.user, task.project_id)
    return render(request, 'core/task_detail.html', {
        'task': task,
        'project': project,
        'comment_form': CommentForm(),
        'comments': task.comments.select_related('author'),
        'can_manage': is_project_owner(project, request.user),
        'status_choices': Task.Status.choices,
    })


@login_required
def task_edit(request, task_id):
    task = get_object_or_404(Task.objects.select_related('project'), pk=task_id)
    project = get_project_for_user(request.user, task.project_id)
    previous_assignee_id = task.assignee_id
    form = TaskForm(request.POST or None, instance=task, project=project)
    if request.method == 'POST' and form.is_valid():
        old_status = task.status
        updated = form.save(commit=False)
        updated.full_clean()
        updated.save()
        touch_project(project)
        if updated.assignee and updated.assignee_id != previous_assignee_id:
            notify_user(updated.assignee, request.user, updated, f'{request.user.get_full_name() or request.user.username} assigned you “{updated.title}”.')
        elif updated.assignee and (old_status != updated.status or form.has_changed()):
            notify_user(updated.assignee, request.user, updated, f'{request.user.get_full_name() or request.user.username} updated “{updated.title}”.')
        messages.success(request, 'Task updated successfully.')
        return redirect('task_detail', task_id=updated.pk)
    return render(request, 'core/task_form.html', {'form': form, 'project': project, 'task': task, 'page_title': 'Edit task'})


@login_required
@require_POST
def task_delete(request, task_id):
    task = get_object_or_404(Task.objects.select_related('project'), pk=task_id)
    project = get_project_for_user(request.user, task.project_id)
    task.delete()
    touch_project(project)
    messages.success(request, 'Task deleted.')
    return redirect('project_detail', project_id=project.pk)


@login_required
@require_POST
def task_update_status(request, task_id):
    task = get_object_or_404(Task.objects.select_related('project', 'assignee'), pk=task_id)
    get_project_for_user(request.user, task.project_id)
    status = request.POST.get('status')
    if status not in Task.Status.values:
        messages.error(request, 'Choose a valid task status.')
        return redirect('task_detail', task_id=task.pk)
    if task.status != status:
        task.status = status
        task.save(update_fields=['status', 'updated_at'])
        touch_project(task.project)
        notify_user(task.assignee, request.user, task, f'{request.user.get_full_name() or request.user.username} updated “{task.title}”.')
        messages.success(request, 'Task status updated.')
    return redirect('project_detail', project_id=task.project_id)


@login_required
@require_POST
def comment_create(request, task_id):
    task = get_object_or_404(Task.objects.select_related('project', 'assignee'), pk=task_id)
    get_project_for_user(request.user, task.project_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.task = task
        comment.author = request.user
        comment.save()
        touch_project(task.project)
        notify_user(task.assignee, request.user, task, f'{request.user.get_full_name() or request.user.username} commented on “{task.title}”.')
        messages.success(request, 'Comment added to the discussion.')
    else:
        messages.error(request, 'Write a comment before posting.')
    return redirect('task_detail', task_id=task.pk)


@login_required
@require_POST
def comment_delete(request, comment_id):
    comment = get_object_or_404(TaskComment.objects.select_related('task__project'), pk=comment_id)
    get_project_for_user(request.user, comment.task.project_id)
    if comment.author_id != request.user.pk:
        messages.error(request, 'You can only delete your own comments.')
        return redirect('task_detail', task_id=comment.task_id)
    task_id = comment.task_id
    project = comment.task.project
    comment.delete()
    touch_project(project)
    messages.success(request, 'Comment deleted.')
    return redirect('task_detail', task_id=task_id)


@login_required
def notification_list(request):
    notifications = request.user.notifications.select_related('actor', 'task')
    return render(request, 'core/notifications.html', {'notifications': notifications})


@login_required
@require_POST
def notification_mark_read(request, notification_id=None):
    if notification_id is None:
        request.user.notifications.filter(is_read=False).update(is_read=True)
    else:
        notification = get_object_or_404(Notification, pk=notification_id, recipient=request.user)
        notification.is_read = True
        notification.save(update_fields=['is_read'])
    return redirect('notifications')


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user.profile, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your profile has been updated.')
        return redirect('profile')
    return render(request, 'core/profile.html', {'form': form})


@login_required
def account_delete(request):
    user = request.user
    owned_projects = list(Project.objects.filter(owner=user).prefetch_related('memberships__user').order_by('name'))
    for project in owned_projects:
        project.transfer_form = TransferProjectOwnershipForm(project=project)
    form = DeleteAccountForm(request.POST or None)

    if request.method == 'POST':
        if owned_projects:
            form.add_error(
                None,
                'You must transfer ownership of or separately delete every project you own before deleting your account.',
            )
        elif form.is_valid():
            credentials = {
                user.USERNAME_FIELD: user.get_username(),
                'password': form.cleaned_data['password'],
            }
            authenticated_user = authenticate(request, **credentials)
            if authenticated_user is None or authenticated_user.pk != user.pk:
                form.add_error('password', 'The password you entered is incorrect.')
            else:
                try:
                    with transaction.atomic():
                        user.delete()
                except ProtectedError:
                    owned_projects = list(Project.objects.filter(owner_id=user.pk).prefetch_related('memberships__user').order_by('name'))
                    for project in owned_projects:
                        project.transfer_form = TransferProjectOwnershipForm(project=project)
                    form.add_error(
                        None,
                        'Your account still owns projects. Transfer ownership or separately delete those projects first.',
                    )
                else:
                    logout(request)
                    messages.success(request, 'Your TeamFlow account has been permanently deleted.')
                    return redirect('login')

    return render(request, 'core/account_delete.html', {
        'form': form,
        'owned_projects': owned_projects,
    })


@login_required
@require_POST
def project_transfer_ownership(request, project_id):
    visible_project = get_object_or_404(Project, pk=project_id, owner=request.user)
    form = TransferProjectOwnershipForm(request.POST, project=visible_project)
    if not form.is_valid():
        messages.error(request, 'Choose an existing member of this project to receive ownership.')
        return redirect('account_delete')

    new_owner = form.cleaned_data['new_owner']
    with transaction.atomic():
        project = get_object_or_404(
            Project.objects.select_for_update(),
            pk=project_id,
            owner=request.user,
        )
        membership = get_object_or_404(
            ProjectMembership.objects.select_for_update(),
            project=project,
            user=new_owner,
        )
        project.owner = membership.user
        project.save(update_fields=['owner', 'updated_at'])
        membership.delete()

    messages.success(request, f'Ownership of “{project.name}” was transferred.')
    return redirect('account_delete')
