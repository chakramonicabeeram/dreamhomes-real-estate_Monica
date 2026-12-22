# DreamHomes Real Estate CRM

A Flask-based real estate CRM and property portal featuring blueprint routing, role-based access control, token-based self-service password recovery, and dedicated dashboards for admins, brokers, and customers.

## Features

- **Authentication & Role Workflows**: Registration, login, profile management, and role-aware routing (customer accounts are auto-approved; broker accounts remain pending until approved).
- **Self-Service Password Reset**: Tokenized forgot/reset password flows powered by itsdangerous and myapplication/services/mailer.py.
- **Blueprint Architecture**: Modular Flask blueprints for admin, auth, customer, and property routes.
- **Property & Booking Views**: Templates and static assets for property listings, detail pages, bookings, and role-specific dashboards.

## Local Setup

1. Create and activate .venv, then install dependencies:
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
2. Configure .env locally (ignored by Git) with your Flask SECRET_KEY, database credentials, OAuth settings, and SMTP values.
3. Initialize the admin user if needed: python create_admin.py
4. Run the server: python run.py (http://127.0.0.1:5000)
