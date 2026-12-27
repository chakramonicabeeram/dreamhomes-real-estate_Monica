# DreamHomes Real Estate CRM

A full-stack real estate CRM and property portal built with a **Flask** backend (JSON APIs, blueprints, session/OAuth auth, SQLAlchemy models, and mailer service) and a **Vite + React** frontend preserving the original `DM Sans` / `Playfair Display` design system (`#0f233c` navy and `#c69a39` gold).

## Features

- **Decoupled React + Flask Architecture**: Vite/React SPA communicating with Flask JSON APIs (`/api/properties`, `/api/projects`, `/api/inquiries`, `/api_auth`, `/api_portal`, `/api_admin`) alongside legacy blueprint support.
- **Authentication & Role Workflows**: Email/password login, Google OAuth flow, profile management, and role-aware routing (`customer` accounts auto-approve; `broker` accounts start `pending` until approved by an admin).
- **Self-Service Password Recovery**: Time-limited signed reset tokens via `itsdangerous` and `myapplication/services/mailer.py`.
- **Property Catalog & CRM Portals**: Featured home view, callback enquiry form, filterable property catalog, detail/create/edit pages, customer & broker dashboards, and admin oversight (users, roles, projects, bookings).
- **Multi-Admin Seeding**: `create_admin.py` supports seeding primary and optional QA/team admin accounts from environment variables without hardcoding secrets into Git.

## Project Structure

```text
dreamhomes-real-estate/
├── .env.example
├── .gitignore
├── config.py
├── create_admin.py
├── extensions.py
├── models.py
├── requirements.txt
├── run.py
├── README.md
├── SRS.md
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── index.css
│       ├── api/
│       ├── components/
│       ├── context/
│       ├── pages/
│       │   ├── admin/
│       │   ├── auth/
│       │   ├── customer/
│       │   ├── broker/
│       │   └── properties/
│       ├── services/
│       └── styles/
└── myapplication/
    ├── __init__.py
    ├── routes/
    │   ├── __init__.py
    │   ├── admin.py
    │   ├── api.py
    │   ├── api_admin.py
    │   ├── api_auth.py
    │   ├── api_portal.py
    │   ├── auth.py
    │   ├── customer.py
    │   └── property.py
    ├── services/
    │   └── mailer.py
    ├── static/
    │   ├── css/
    │   ├── images/
    │   ├── js/
    │   └── uploads/
    └── templates/
        ├── admin/
        ├── auth/
        ├── customer/
        ├── properties/
        └── base.html