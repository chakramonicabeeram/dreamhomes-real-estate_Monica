# DreamHomes Real Estate CRM

A Flask-based real estate CRM and property portal featuring blueprint routing, role-based access control, token-based self-service password recovery, and dedicated dashboards for admins, brokers, and customers.

## Features

- **Authentication & Role Workflows**: Registration, login, profile management, and role-aware routing (`customer` accounts are auto-approved; `broker` accounts remain `pending` until approved).
- **Self-Service Password Reset**: Tokenized forgot/reset password flows powered by `itsdangerous` and `myapplication/services/mailer.py`.
- **Blueprint Architecture**: Modular Flask blueprints for `admin`, `auth`, `customer`, and `property` routes.
- **Property & Booking Views**: Templates and static assets for property listings, detail pages, bookings, and role-specific dashboards.

## Project Structure

```text
dreamhomes-real-estate/
├── config.py
├── create_admin.py
├── extensions.py
├── models.py
├── requirements.txt
├── run.py
└── myapplication/
    ├── __init__.py
    ├── routes/
    │   ├── __init__.py
    │   ├── admin.py
    │   ├── auth.py
    │   ├── customer.py
    │   └── property.py
    ├── services/
    │   └── mailer.py
    ├── static/
    │   ├── css/
    │   └── js/
    └── templates/
        ├── admin/
        ├── auth/
        ├── customer/
        ├── properties/
        └── base.html