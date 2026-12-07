# TeamFlow

TeamFlow is a full-stack project management application built for the CodeAlpha Full Stack Development Internship — Task 3. It gives small teams a shared workspace for projects, tasks, deadlines, ownership, and task discussions.

## Features

- Secure Django registration, login, logout, and editable user profiles.
- Account deletion requires the current password and an explicit confirmation; owned projects must first be transferred to a member or separately deleted.
- Project ownership uses Django's `PROTECT` behavior, preventing account removal from cascading into owned projects.
- Deleting a non-owner account removes its memberships and authored comments while preserving shared projects and tasks; assignment/creator references are cleared.
- Database-backed dashboard with project and task counts, assigned work, recent projects, and upcoming deadlines.
- Create, edit, and delete projects; project owners can add or remove team members. Removing a member clears only that project's task assignments and preserves their account, tasks, and discussion history.
- Project and task access is scoped to the owner and project members.
- Task creation and editing with assignee, due date, priority, and status.
- Search and filter project tasks by text, status, priority, and assignee.
- Three-column Kanban board with status updates saved through permission-checked POST requests.
- Task discussions with author and timestamp; only the comment author may delete their own comment.
- Database notifications for task assignments, task updates, and comments on assigned work; notifications can be marked read.
- Responsive layouts for desktop, tablet, and mobile.
- CSRF-protected state-changing forms, Django password validation, admin management, and SQLite persistence.

## Technology

- Python 3.13 (Django 5.2)
- Django templates and views
- SQLite
- HTML, responsive CSS, and vanilla JavaScript
- Font Awesome icons

## Project structure

```text
TeamFlow/
├── config/                  # Django project settings and URL configuration
├── core/                    # Models, forms, views, tests, and admin
│   ├── migrations/
│   └── static/core/          # TeamFlow styles and small UI interactions
├── templates/
│   ├── core/                 # Dashboard, project, task, profile, notification pages
│   └── registration/         # Login and registration
├── .env.example
├── manage.py
└── requirements.txt
```

## Run locally on Windows

Open PowerShell in the project folder:

```powershell
cd D:\Projects\ProjectManagementTool
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Copy `.env.example` to `.env` if you use an environment-variable loader or set its values in your PowerShell session. Django reads `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS` directly from the process environment; `.env` files are intentionally not loaded automatically.

For a local PowerShell session, configure the settings (use a private random secret for any non-local deployment):

```powershell
$env:DJANGO_SECRET_KEY = "replace-with-a-private-random-secret"
$env:DJANGO_DEBUG = "True"
$env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost"
```

Apply migrations, optionally create an administrator, and run the development server:

```powershell
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`. You can register a regular account at `/accounts/register/`; the Django admin is available at `/admin/`.

## Tests and checks

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py collectstatic --noinput
python -m compileall .
pip check
```

The test suite covers authentication and account deletion safeguards, project ownership transfers and membership permissions, member removal, task assignment and filtering, task status updates, discussions, notification privacy/read operations, invalid identifiers, and POST-only destructive actions.

## Screenshots

Screenshots have not yet been captured for this repository. No broken image links are included.

## Known limitations

- Team members must already have a TeamFlow account before an owner can add them to a project. No email invitation or password-reset delivery service is configured.
- The Kanban board persists status changes from each task card's status control; drag-and-drop is not included.
- Notifications are database-backed and shown in the application; real-time delivery and outbound email are not configured.
- Font Awesome and web fonts are loaded from CDNs, so those decorative assets require an internet connection.
- SQLite is suitable for local development and this internship submission; a production deployment should use a production database and HTTPS-aware security settings.
