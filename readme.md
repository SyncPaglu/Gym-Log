# 🏋️ Sync Gym — Member Log

A clean, staff-only membership dashboard for keeping gym member details, plan dates, and payments in one place. Search the directory, spot memberships that are about to expire, and export the member log to Excel.

> **Built with:** Django · Python · PostgreSQL or SQLite

## What you can do

| Area | What it does |
| --- | --- |
| Member directory | Search by name, email, or phone; filter by expiring, unpaid, and paid memberships |
| Memberships | Add and edit member details, plans, payment method, and amount paid |
| Dashboard | Review member counts, outstanding balances, memberships taken, and plans expiring within 7 days |
| Excel export | Download the member log as `gym-members.xlsx` |
| Staff access | Sign in through Django's admin login; the dashboard is restricted to staff |

Available plans are **3 months (Rs 4,900)**, **6 months (Rs 8,000)**, and **1 year (Rs 14,000)**. The selected plan sets the membership end date. A payment cannot exceed the plan fee, and a payment greater than zero needs a payment method.

## Run it locally

### 1. Install Python

Install **Python 3.12 or newer**. PostgreSQL is optional for local development; without a `DATABASE_URL`, the app uses the `db.sqlite3` file in the project root.

### 2. Get the code and create a virtual environment

```bash
git clone https://github.com/SyncPaglu/Gym-Log.git
cd Gym-Log
```

**macOS / Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Create the database tables

For the default SQLite setup:

```bash
python manage.py migrate
```

To use PostgreSQL instead, create a database and user in PostgreSQL, then set `DATABASE_URL` **before** running migrations or starting Django. Connect with a PostgreSQL admin account (for example, `psql -U postgres -d postgres`) and run:

```sql
CREATE USER gym_log_user WITH PASSWORD 'choose-a-strong-password';
CREATE DATABASE gym_log OWNER gym_log_user;
```

Set the connection URL in your current terminal session:

**macOS / Linux**

```bash
export DATABASE_URL="postgresql://gym_log_user:choose-a-strong-password@localhost:5432/gym_log"
```

**Windows PowerShell**

```powershell
$env:DATABASE_URL = "postgresql://gym_log_user:choose-a-strong-password@localhost:5432/gym_log"
```

Then create the tables:

```bash
python manage.py migrate
```

> Replace the example password with your PostgreSQL user's password. The project reads environment variables directly; it does not load a `.env` file.

### 5. Create a staff login and start the server

```bash
python manage.py createsuperuser
python manage.py runserver
```

Open **http://127.0.0.1:8000/** and sign in with the staff account you created. The login page is at **http://127.0.0.1:8000/admin/login/**. Use **Add member** on the dashboard to create your first member.

### 6. Run checks and tests

```bash
python manage.py check
python manage.py test members
```

## Configuration

| Environment variable | Purpose | Default |
| --- | --- | --- |
| `DATABASE_URL` | Database connection URL; PostgreSQL is selected when this is set | Local SQLite database at `db.sqlite3` |
| `SECRET_KEY` | Django cryptographic signing key | Development-only placeholder |
| `DEBUG` | Enables Django debug mode only when set to `True` | `True` |
| `ALLOWED_HOSTS` | Comma-separated hostnames accepted by Django | `localhost,127.0.0.1` |

For deployment, set a private `SECRET_KEY`, set `DEBUG=False`, and set `ALLOWED_HOSTS` to your actual hostnames. Do not use the development defaults on a public server. Run the server using a production-ready WSGI/ASGI host rather than Django's development server.

Switching `DATABASE_URL` to PostgreSQL changes where Django connects; it does **not** copy existing records from SQLite. Back up and migrate existing data separately if needed.

## How the code is organized

| Path | Responsibility |
| --- | --- |
| [`gym_log/settings.py`](gym_log/settings.py) | Django configuration, environment variables, installed apps, and database selection |
| [`gym_log/urls.py`](gym_log/urls.py) | Routes the dashboard, Excel export, and admin pages |
| [`members/models.py`](members/models.py) | `Member` data model, payment constraint, and membership status calculations |
| [`members/forms.py`](members/forms.py) | Member form, plan pricing, date updates, and payment validation |
| [`members/plans.py`](members/plans.py) | Plan durations, fees, and payment method choices |
| [`members/admin.py`](members/admin.py) | Staff member management through Django admin |
| [`members/views.py`](members/views.py) | Staff-only dashboard, search and filters, summary metrics, and Excel export |
| [`members/templates/members/dashboard.html`](members/templates/members/dashboard.html) | Dashboard page structure |
| [`members/static/members/`](members/static/members/) | Dashboard styles, form behavior, and visual assets |
| [`members/tests.py`](members/tests.py) | Model, dashboard, member form, and export tests |

The dashboard is available at `/`. Member records are managed through the Django admin forms, while `/members/export/` downloads an Excel workbook. Both actions require a staff account.
