# QuickNotes

QuickNotes is a Django application for keeping personal notes organized by category and tags. Users can register, sign in, manage their own notes, search and filter their collection, and optionally share a note through a public read-only link.

## Features

- User registration, login, and logout using Django authentication.
- Private dashboard that lists only the signed-in user's notes.
- Search across note titles, content, and tags, with category filters.
- Built-in categories plus personal categories that users can create, rename, and delete.
- Custom categories are isolated per user; notes are reassigned to General Note when a custom category is deleted.
- Create, view, edit, and delete notes with owner-only access.
- Optional public share links; private notes return a 404 when opened through a share URL.
- Django admin support for managing notes.
- Responsive HTML and custom CSS interface with copy-to-clipboard controls.

## Tech stack

- Python
- Django
- SQLite
- PostgreSQL support through `dj-database-url`
- Django templates (HTML)
- Custom CSS and lightweight JavaScript
- Gunicorn and WhiteNoise for production serving

## Project structure

```text
Quick Notes/
├── .gitignore
├── build.sh                   # Render build steps
├── manage.py
├── requirements.txt
├── db.sqlite3                 # Created when migrations are applied
├── quick_notes/               # Django project configuration and root URLs
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
└── notes/                     # Notes app
    ├── admin.py
    ├── forms.py
    ├── models.py
    ├── migrations/             # Database schema history
    ├── tests.py
    ├── urls.py
    ├── views.py
    ├── static/notes/           # Custom CSS and JavaScript
    └── templates/notes/        # Note, auth, and category pages
```

Category management is available at `/categories/`. The note editor always includes the built-in categories and adds only the signed-in user's custom categories.

## Local setup

The commands below use PowerShell on Windows. Run them from the project folder.

1. **Create and activate a virtual environment:**

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. **Apply database migrations:**

   ```powershell
   python manage.py migrate
   ```

4. **Start the development server:**

   ```powershell
   python manage.py runserver
   ```

5. **Open the app** at <http://127.0.0.1:8000/> and create an account.

Optionally, create a Django admin account with `python manage.py createsuperuser`, then visit <http://127.0.0.1:8000/admin/>.

## Deploying to Render

The repository includes `build.sh`, which installs the pinned dependencies, collects static files, and applies database migrations. Configure a Render Web Service with:

- **Build command:** `bash build.sh`
- **Start command:** `gunicorn quick_notes.wsgi:application`

Set these environment variables in Render:

- `SECRET_KEY`: a unique secret generated for the service.
- `DEBUG`: `false`.
- `ALLOWED_HOSTS`: the service hostname, for example `quick-notes.onrender.com`.
- `DATABASE_URL`: the connection string for a persistent Render PostgreSQL database.

WhiteNoise serves the collected files from `staticfiles/`. Locally, if these variables are omitted, QuickNotes uses development defaults and SQLite.

## Tests

Run the full Django test suite from the project folder:

```powershell
python manage.py test
```
