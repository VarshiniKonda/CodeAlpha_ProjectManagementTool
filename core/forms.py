from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q

from .models import Profile, Project, ProjectMembership, Task, TaskComment

User = get_user_model()


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)

    class Meta:
        model = Profile
        fields = ('job_title', 'location', 'bio')

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['first_name'].initial = user.first_name
        self.fields['last_name'].initial = user.last_name
        self.fields['email'].initial = user.email

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError('This email is already in use.')
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        self.user.first_name = self.cleaned_data['first_name']
        self.user.last_name = self.cleaned_data['last_name']
        self.user.email = self.cleaned_data['email']
        if commit:
            self.user.save()
            profile.save()
        return profile


class DeleteAccountForm(forms.Form):
    password = forms.CharField(
        label='Current password',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )
    confirm_deletion = forms.BooleanField(
        label='I understand that deleting my account is permanent.',
        required=True,
    )


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ('name', 'description', 'start_date', 'deadline')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('start_date')
        deadline = cleaned_data.get('deadline')
        if start and deadline and deadline < start:
            self.add_error('deadline', 'The deadline cannot be before the start date.')
        return cleaned_data


class AddMembersForm(forms.Form):
    members = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={'size': 5}),
        help_text='Hold Ctrl (Windows) or Command (Mac) to select multiple people.',
    )

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        existing_ids = project.memberships.values_list('user_id', flat=True)
        self.fields['members'].queryset = User.objects.exclude(pk=project.owner_id).exclude(pk__in=existing_ids).order_by('first_name', 'username')


class TransferProjectOwnershipForm(forms.Form):
    new_owner = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label='Transfer to',
        empty_label='Choose a project member',
    )

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_owner'].queryset = User.objects.filter(
            project_memberships__project=project,
        ).exclude(pk=project.owner_id).order_by('first_name', 'username')


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ('title', 'description', 'assignee', 'priority', 'status', 'due_date')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        self.project = project
        member_filter = Q(pk=project.owner_id) | Q(project_memberships__project=project)
        self.fields['assignee'].queryset = User.objects.filter(member_filter).distinct().order_by('first_name', 'username')
        self.fields['assignee'].required = False

    def clean(self):
        cleaned_data = super().clean()
        assignee = cleaned_data.get('assignee')
        if assignee and not (self.project.owner_id == assignee.pk or ProjectMembership.objects.filter(project=self.project, user=assignee).exists()):
            self.add_error('assignee', 'Choose a member of this project.')
        return cleaned_data

    def save(self, commit=True):
        task = super().save(commit=False)
        task.project = self.project
        if commit:
            task.full_clean()
            task.save()
        return task


class CommentForm(forms.ModelForm):
    class Meta:
        model = TaskComment
        fields = ('body',)
        widgets = {'body': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Share an update with your team…'})}
