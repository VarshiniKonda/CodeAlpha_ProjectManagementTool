from django.contrib import admin

from .models import Notification, Profile, Project, ProjectMembership, Task, TaskComment


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'start_date', 'deadline', 'updated_at')
    search_fields = ('name', 'description', 'owner__username')
    list_filter = ('start_date', 'deadline')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'assignee', 'priority', 'status', 'due_date')
    list_filter = ('status', 'priority')
    search_fields = ('title', 'description', 'project__name')


admin.site.register(Profile)
admin.site.register(ProjectMembership)
admin.site.register(TaskComment)
admin.site.register(Notification)
