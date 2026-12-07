from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('accounts/register/', views.register, name='register'),
    path('accounts/login/', views.TeamFlowLoginView.as_view(), name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    path('profile/', views.profile, name='profile'),
    path('profile/delete/', views.account_delete, name='account_delete'),
    path('projects/', views.project_list, name='project_list'),
    path('projects/new/', views.project_create, name='project_create'),
    path('projects/<int:project_id>/', views.project_detail, name='project_detail'),
    path('projects/<int:project_id>/edit/', views.project_edit, name='project_edit'),
    path('projects/<int:project_id>/delete/', views.project_delete, name='project_delete'),
    path('projects/<int:project_id>/members/', views.project_add_members, name='project_add_members'),
    path('projects/<int:project_id>/members/<int:member_id>/remove/', views.project_remove_member, name='project_remove_member'),
    path('projects/<int:project_id>/transfer-ownership/', views.project_transfer_ownership, name='project_transfer_ownership'),
    path('projects/<int:project_id>/tasks/new/', views.task_create, name='task_create'),
    path('tasks/<int:task_id>/', views.task_detail, name='task_detail'),
    path('tasks/<int:task_id>/edit/', views.task_edit, name='task_edit'),
    path('tasks/<int:task_id>/delete/', views.task_delete, name='task_delete'),
    path('tasks/<int:task_id>/status/', views.task_update_status, name='task_update_status'),
    path('tasks/<int:task_id>/comments/', views.comment_create, name='comment_create'),
    path('comments/<int:comment_id>/delete/', views.comment_delete, name='comment_delete'),
    path('notifications/', views.notification_list, name='notifications'),
    path('notifications/read/', views.notification_mark_read, name='notifications_mark_read'),
    path('notifications/<int:notification_id>/read/', views.notification_mark_read, name='notification_mark_read'),
]
