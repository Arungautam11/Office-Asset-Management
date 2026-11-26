# Office Asset Management

A server-rendered Django application for office asset records, employee allocations, physical verification, maintenance, and reports. The project uses Django's built-in SQLite database at `db.sqlite3` in the project root.

## Requirements

- Python 3.10 or newer
- pip

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo        # optional sample assets and employees
python manage.py runserver
```

Open http://127.0.0.1:8000 and sign in with the superuser email and password. Administrators can open **Users** in Django Admin (`/admin/`) to create accounts and assign roles. Staff members can create and edit operational records. Standard users can view records but cannot change them. Administrator accounts can also access Django Admin at `/admin/`.

## Included workflows

- Email and password authentication, logout, password changes, and administrator, staff member, and read-only standard user roles. Administrators can create staff accounts and change roles from Django Admin → Users.
- Live dashboard metrics, category and department distribution, recent asset and activity lists, and expiring warranty reminders.
- Asset and employee creation and editing; department management with employee department assignment and department filter tabs; searchable/filterable/sortable asset register with pagination.
- Availability-checked assignment, return history, printable handover receipts, QR code download, and asset details.
- Department scoped physical verification rounds with pending, verified, not found, damaged, and location mismatch outcomes.
- Repair history and status tracking.
- Asset register reports with CSV, XLSX and PDF downloads; report filters include available, assigned, damaged, missing and warranty.
- Company uploads for asset images and invoices, and a per-account Light, Dark, and Jet Purple, Cyan, Rose, and Emerald appearance selector that persists across sign-out and sign-in, including on forms and report tables.

## Configuration and deployment

Copy `.env.example` to `.env`. Set a long random `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=False`, and configure `DJANGO_ALLOWED_HOSTS` for production. Keep `.env`, `db.sqlite3`, and uploaded files private. For a production deployment, serve behind HTTPS, configure secure cookies and a reverse proxy, run `python manage.py collectstatic`, and serve `MEDIA_ROOT` from protected persistent storage. SQLite is intended for a single application host with modest write concurrency.

Do not use Django's development server in production. Set up an application server such as Gunicorn or uWSGI in your deployment environment, and review Django's deployment checklist for the selected hosting platform.

## Backups

Stop writes or use SQLite's online backup API for a consistent database snapshot. A basic offline backup is:

```bash
cp db.sqlite3 backups/assets-$(date +%F).sqlite3
cp -a media backups/media-$(date +%F)
```

Back up the database and `media/` together, store copies away from the application host, and periodically test restoring them. Never commit `.env`, database backups, or private invoices/images to source control.

## Notes

The demo command creates sample asset and employee records only when the asset table is empty. It does not create login credentials; use `createsuperuser` to create the first administrator. `requirements.txt` includes Pillow for uploaded images, qrcode for QR labels, openpyxl for Excel, and ReportLab for PDF output.
