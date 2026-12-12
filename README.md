# RojgarSetu — Daily Wage Worker & Contractor Platform

**RojgarSetu** is a mobile-first local job marketplace built with **Django**, **HTMX**, **Bootstrap 5.3**, **SQLite / PostgreSQL**, and **MongoDB Atlas**. It connects daily wage workers (electricians, plumbers, painters, masons, housekeeping, helpers) directly with contractors and households—removing middlemen, displaying upfront daily wages, and tracking work history and ratings.

---

## Project Sections & What Each Part Does

| Directory / File | Purpose & Responsibilities |
| :--- | :--- |
| **`project/`** | Core Django configuration (`settings.py` with SQLite/PostgreSQL auto-switching & WhiteNoise static serving, `mongo.py` MongoDB Atlas client for real-time chat & activity logs, `urls.py` routing & media serving). |
| **`accounts/`** | User authentication (`Worker` and `Contractor` login/registration), signed-out profile hint cookie, **Profile & Photo Upload** (`profile_picture`), **Settings** (single **Emerald Green & Crisp White** theme + Dark/Light mode), `WorkerProfile` / `ContractorProfile` (new profiles start with `N/A` rating), plus `seed_data`, `check_mongo`, and `sync_to_mongo` commands. |
| **`dashboard/`** | **Home** live marketplace feeds & Worker Wallet: `worker_dashboard` (browse/filter open nearby jobs by N-km radius, category, and wage), `contractor_dashboard` (browse workers ranked by rating, reliability, and attendance), `worker_wallet_view` (earnings ledger & UPI payout simulation), and `worker_applications_view` (**My Jobs & History** with ratings). |
| **`jobs/`** | Job posting (`post_job_view` with **Site Photo** upload & **N-km Proximity Radius** live analyzer in `utils.py` that alerts nearby workers first), job detail & apply flow, applicant hiring/completion (`update_application_status` auto-credits worker wallet), **Contractor Jobs & History with Ratings**, and 4-factor `Review` submission (auto-updates profile ratings). |
| **`chat/`** | **WhatsApp-style Messaging**: per-user isolated conversations, search, unread counters, sent/received bubbles, `✓✓` read receipts, quote-replies, quick-reply chips, photo attachments with modal preview, and message deletion. |
| **`notifications/`** | Per-user alert feed (priority nearby job alerts, application updates, hiring confirmations, wage credits, reviews, and chat alerts) with open-redirect protection. |
| **`templates/` & `static/`** | Responsive Django templates (`base.html` with centered **Home** bottom nav, top-right **My Profile**, and **Logout** in the hamburger drawer) + unified `theme.css` & `theme-toggle.js`. |
| **`static-demo/`** | Standalone static HTML/CSS/JS preview files for lightweight static hosting. |

---

## Quick Start (Local)

```bash
# 1. Run migrations
python manage.py migrate

# 2. (Optional) Seed demo workers, contractors & jobs
python manage.py seed_data

# 3. Start server
python manage.py runserver
```

- **Demo Worker**: `ramesh_kumar` / `worker123` (or click **1-Tap Demo** on the Worker tab)
- **Demo Contractor**: `buildwell_infra` / `contractor123` (or click **1-Tap Demo** on the Contractor tab)
- **MongoDB Sync**: Set `MONGODB_URI` in `.env` (see `.env.example`), then run `python manage.py check_mongo` and `python manage.py sync_to_mongo`
- **Tests**: `python manage.py test`
