# TeamFlow – Project Management Tool

TeamFlow is a Django-based project management application developed as part of the CodeAlpha Full Stack Development Internship.

It helps teams organize projects, assign tasks, track progress, and collaborate efficiently.

## Features

- User registration, login, and profile management.
- Create, edit, and delete projects.
- Add and remove project team members.
- Create and assign tasks with priorities and deadlines.
- Track task progress using a Kanban board.
- Search and filter tasks.
- Add comments and receive notifications.
- Responsive user interface.
- Secure access control and CSRF protection.

## Technology Stack

- Python
- Django
- HTML, CSS, JavaScript
- SQLite
- Bootstrap / CSS (use the actual styling framework in the project)

## Installation and Setup

**1. Clone the repository**

```bash
git clone https://github.com/VarshiniKonda/CodeAlpha_ProjectManagementTool.git
cd CodeAlpha_ProjectManagementTool
```

**2. Create and activate a virtual environment**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Apply migrations**

```bash
python manage.py migrate
```

**5. Run the application**

```bash
python manage.py runserver
```

Open: http://127.0.0.1:8000/

## Tests and Checks

```bash
python manage.py test core
python manage.py check
python manage.py makemigrations --check --dry-run
```

## Project Information

- **Internship:** CodeAlpha Full Stack Development
- **Task:** Task 3 – Project Management Tool
- **Project:** TeamFlow
- **GitHub:** https://github.com/VarshiniKonda/CodeAlpha_ProjectManagementTool
