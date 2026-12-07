# Mergington High School Activities

A FastAPI application for discovering extracurricular activities, submitting applications, and managing activities as an organizer.

## Features

- Browse, search, and filter published activities by category.
- View schedules, capacity, age guidance, location, price, and learning format.
- Submit enrollment applications, join full-activity waitlists, and check status by email.
- Review applications and create, edit, publish, archive, or unregister participants as an organizer.
- Persist activities, participants, applications, and waitlists in SQLite.

## Getting Started

Install dependencies and configure an organizer token:

```sh
pip install -r requirements.txt
export ORGANIZER_TOKEN="choose-a-long-random-secret"
uvicorn src.app:app --reload
```

By default, the SQLite database is created at `src/activities.sqlite` and seeded with the sample activities on first launch. Set `ACTIVITY_DB_PATH` to use a different database file. The database is intentionally excluded from Git.

Open the site at <http://localhost:8000/>. API documentation is available at <http://localhost:8000/docs>.

## Student API

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/activities` | List published activities, approved participants, and waitlist counts. |
| `GET` | `/categories` | List categories used by published activities. |
| `POST` | `/activities/{activity_name}/signup?email=student@mergington.edu` | Submit an enrollment application or join the waitlist when full. |
| `GET` | `/applications?email=student@mergington.edu` | Check application statuses for an email address. |

Applications for activities with space start as `pending`; students join a FIFO waitlist when an activity is full. Duplicate applications and waitlist entries are rejected. When an organizer unregisters a participant, the first student on the waitlist is automatically promoted to the participant list with an `approved` status. The signup response reports `pending` or `waitlisted`, and the application-status endpoint includes waitlisted entries.

## Organizer API

Organizer endpoints require the `X-Organizer-Token` header to match the server's `ORGANIZER_TOKEN`. If the token is unset, organizer operations return `503 Service Unavailable`; a missing or incorrect token returns `401 Unauthorized`.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/organizer/activities` | List activities in every publication state. |
| `POST` | `/organizer/activities` | Create an activity (draft by default). |
| `PUT` | `/organizer/activities/{activity_name}` | Edit an activity's information. |
| `PATCH` | `/organizer/activities/{activity_name}/status?status=published` | Change status to `draft`, `published`, or `archived`. |
| `GET` | `/organizer/applications?status=pending` | List applications, optionally filtered by status. |
| `PATCH` | `/organizer/applications/{application_id}` | Approve or reject a pending application. |
| `DELETE` | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Remove a participant and promote the next waitlisted student, if present. |

The browser's Organizer tools accept the configured token and keep it in session storage for the current browser session. Use HTTPS when exposing the app outside a trusted local network.
