# TeamFlow – Project Management Tool

TeamFlow is a full-stack project management application developed using Django for the CodeAlpha Full Stack Development Internship – Task 3.

It provides a shared workspace where teams can create projects, manage tasks, track deadlines, assign responsibilities, and communicate through task discussions.

## Features

- User registration, login, logout, and profile management.
- Secure account deletion with password confirmation.
- Project creation, editing, and deletion.
- Project owners can add and remove team members.
- Project owners cannot remove themselves from their projects.
- Membership-based project and task access.
- Dashboard with project summaries, assigned tasks, and upcoming deadlines.
- Task creation and editing with assignees, priorities, due dates, and status.
- Search and filter tasks by text, status, priority, and assignee.
- Three-column Kanban board for task status management.
- Task comments with author information and timestamps.
- Users can delete their own comments.
- Notifications for task assignments, task updates, and comments on assigned work.
- Mark notifications as read.
- Responsive interface for desktop, tablet, and mobile.
- CSRF protection for state-changing forms.
- Django password validation and admin management.
- SQLite database for data persistence.

## Technology Stack

- **Backend:** Python 3.13, Django 5.2
- **Frontend:** HTML, CSS, JavaScript
- **Database:** SQLite
- **UI Icons:** Font Awesome
- **Development Tools:** Visual Studio Code, Git, GitHub

## Project Structure

```text
TeamFlow/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── core/
│   ├── migrations/
│   ├── static/
│   │   └── core/
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── tests.py
│   └── admin.py
│
├── templates/
│   ├── core/
│   └── registration/
│
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/VarshiniKonda/CodeAlpha_ProjectManagementTool.git
```

### 2. Navigate to the Project Folder

```bash
cd CodeAlpha_ProjectManagementTool
```

### 3. Create a Virtual Environment

```bash
py -m venv .venv
```

### 4. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 6. Configure Environment Variables

The application reads environment variables directly from the system environment. A `.env` file is not loaded automatically.

For local development, configure the variables in PowerShell:

```powershell
$env:DJANGO_SECRET_KEY = "your-private-secret-key"
$env:DJANGO_DEBUG = "True"
$env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost"
```

Use a private, securely generated secret key for your own environment. Never publish secret keys or credentials on GitHub.

### 7. Apply Database Migrations

```bash
python manage.py migrate
```

### 8. Create an Admin Account (Optional)

```bash
python manage.py createsuperuser
```

### 9. Start the Development Server

```bash
python manage.py runserver
```

Open the application in your browser:

http://127.0.0.1:8000/

Registration page:

http://127.0.0.1:8000/accounts/register/

Django Admin:

http://127.0.0.1:8000/admin/

## Tests and Checks

Run the automated application tests:

```bash
python manage.py test core
```

Run Django system checks:

```bash
python manage.py check
```

Check whether model changes require new migrations:

```bash
python manage.py makemigrations --check --dry-run
```

These commands help verify application functionality, Django configuration, and migration consistency.

## Known Limitations

- Team members must already have a TeamFlow account before an owner can add them to a project.
- Email invitations and password-reset email delivery are not configured.
- The Kanban board supports status changes through task controls; drag-and-drop functionality is not included.
- Notifications are database-backed. Real-time notification delivery and outbound email are not configured.
- Font Awesome and web fonts are loaded from external CDNs and require an internet connection.
- SQLite is used for this project. A production deployment should use a suitable production database and HTTPS-aware security settings.

## Internship Project

**Program:** CodeAlpha Full Stack Development Internship

**Task:** Task 3 – Project Management Tool

**Project Name:** TeamFlow

**GitHub Repository:** https://github.com/VarshiniKonda/CodeAlpha_ProjectManagementTool
