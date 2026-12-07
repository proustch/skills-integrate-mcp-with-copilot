"""
FastAPI application for Mergington High School extracurricular activities.
"""

from contextlib import asynccontextmanager, contextmanager
import hmac
import os
from pathlib import Path
import re
import sqlite3
from typing import Iterator, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


ACTIVITY_DB_PATH = Path(
    os.environ.get("ACTIVITY_DB_PATH", Path(__file__).with_name("activities.sqlite"))
)
SEED_ACTIVITIES = (
    {
        "name": "Chess Club",
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "category": "Games",
        "participants": ("michael@mergington.edu", "daniel@mergington.edu"),
    },
    {
        "name": "Programming Class",
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "category": "Technology",
        "participants": ("emma@mergington.edu", "sophia@mergington.edu"),
    },
    {
        "name": "GitHub Skills",
        "description": "Learn practical coding and collaboration skills through GitHub Certifications",
        "schedule": "Mondays and Wednesdays, 3:30 PM - 5:00 PM",
        "max_participants": 25,
        "category": "Technology",
        "participants": (),
    },
    {
        "name": "Gym Class",
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "category": "Sports",
        "participants": ("john@mergington.edu", "olivia@mergington.edu"),
    },
    {
        "name": "Soccer Team",
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "category": "Sports",
        "participants": ("liam@mergington.edu", "noah@mergington.edu"),
    },
    {
        "name": "Basketball Team",
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "category": "Sports",
        "participants": ("ava@mergington.edu", "mia@mergington.edu"),
    },
    {
        "name": "Art Club",
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "category": "Arts",
        "participants": ("amelia@mergington.edu", "harper@mergington.edu"),
    },
    {
        "name": "Drama Club",
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "category": "Arts",
        "participants": ("ella@mergington.edu", "scarlett@mergington.edu"),
    },
    {
        "name": "Math Club",
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "category": "Academics",
        "participants": ("james@mergington.edu", "benjamin@mergington.edu"),
    },
    {
        "name": "Debate Team",
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "category": "Academics",
        "participants": ("charlotte@mergington.edu", "henry@mergington.edu"),
    },
)


class ActivityInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=2000)
    schedule: str = Field(min_length=1, max_length=200)
    max_participants: int = Field(ge=1, le=500)
    category: str = Field(min_length=1, max_length=100)
    subcategory: str | None = Field(default=None, max_length=100)
    min_age: int | None = Field(default=None, ge=0, le=18)
    max_age: int | None = Field(default=None, ge=0, le=18)
    location: str | None = Field(default=None, max_length=200)
    price: float | None = Field(default=None, ge=0, le=100000, allow_inf_nan=False)
    learning_format: str | None = Field(default=None, max_length=100)
    status: Literal["draft", "published", "archived"] = "draft"


class ApplicationStatusInput(BaseModel):
    status: Literal["approved", "rejected"]


@contextmanager
def connect_database() -> Iterator[sqlite3.Connection]:
    ACTIVITY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(ACTIVITY_DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Mergington High School API",
    description="API for viewing and signing up for extracurricular activities",
    lifespan=lifespan,
)

current_dir = Path(__file__).parent
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(current_dir, "static")),
    name="static",
)


def initialize_database() -> None:
    with connect_database() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS activities (
                name TEXT PRIMARY KEY,
                description TEXT NOT NULL,
                schedule TEXT NOT NULL,
                max_participants INTEGER NOT NULL CHECK (max_participants > 0),
                category TEXT NOT NULL DEFAULT 'Other',
                subcategory TEXT,
                min_age INTEGER,
                max_age INTEGER,
                location TEXT,
                price REAL,
                learning_format TEXT,
                status TEXT NOT NULL DEFAULT 'published'
                    CHECK (status IN ('draft', 'published', 'archived'))
            );
            CREATE TABLE IF NOT EXISTS participants (
                activity_name TEXT NOT NULL REFERENCES activities(name) ON DELETE CASCADE,
                email TEXT NOT NULL,
                PRIMARY KEY (activity_name, email)
            );
            CREATE TABLE IF NOT EXISTS waitlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_name TEXT NOT NULL REFERENCES activities(name) ON DELETE CASCADE,
                email TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (activity_name, email)
            );
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_name TEXT NOT NULL REFERENCES activities(name) ON DELETE CASCADE,
                email TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'canceled')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS applications_email_idx ON applications(email);
            CREATE INDEX IF NOT EXISTS applications_status_idx ON applications(status);
            CREATE INDEX IF NOT EXISTS waitlist_activity_order_idx
                ON waitlist(activity_name, created_at, id);
            """
        )
        for activity in SEED_ACTIVITIES:
            connection.execute(
                """
                INSERT OR IGNORE INTO activities (
                    name, description, schedule, max_participants, category, status
                ) VALUES (?, ?, ?, ?, ?, 'published')
                """,
                (
                    activity["name"],
                    activity["description"],
                    activity["schedule"],
                    activity["max_participants"],
                    activity["category"],
                ),
            )
            connection.executemany(
                "INSERT OR IGNORE INTO participants (activity_name, email) VALUES (?, ?)",
                ((activity["name"], email) for email in activity["participants"]),
            )


def require_organizer(x_organizer_token: str | None = Header(default=None)) -> None:
    configured_token = os.environ.get("ORGANIZER_TOKEN")
    if not configured_token:
        raise HTTPException(
            status_code=503,
            detail="Organizer access is not configured on this server",
        )
    if not x_organizer_token or not hmac.compare_digest(
        x_organizer_token, configured_token
    ):
        raise HTTPException(status_code=401, detail="Invalid or missing organizer token")


def clean_activity_data(activity: ActivityInput) -> dict:
    data = activity.model_dump() if hasattr(activity, "model_dump") else activity.dict()
    for field in ("name", "description", "schedule", "category"):
        data[field] = data[field].strip()
        if not data[field]:
            raise HTTPException(status_code=422, detail=f"{field} cannot be blank")
    if data["subcategory"] is not None:
        data["subcategory"] = data["subcategory"].strip() or None
    if data["location"] is not None:
        data["location"] = data["location"].strip() or None
    if data["learning_format"] is not None:
        data["learning_format"] = data["learning_format"].strip() or None
    if (
        data["min_age"] is not None
        and data["max_age"] is not None
        and data["min_age"] > data["max_age"]
    ):
        raise HTTPException(
            status_code=422, detail="min_age cannot be greater than max_age"
        )
    return data


def activity_response(connection: sqlite3.Connection, row: sqlite3.Row) -> dict:
    activity = dict(row)
    activity["participants"] = [
        participant["email"]
        for participant in connection.execute(
            "SELECT email FROM participants WHERE activity_name = ? ORDER BY email",
            (activity["name"],),
        )
    ]
    activity["waitlist_count"] = connection.execute(
        "SELECT COUNT(*) FROM waitlist WHERE activity_name = ?",
        (activity["name"],),
    ).fetchone()[0]
    return activity


def get_activity_or_404(
    connection: sqlite3.Connection, activity_name: str
) -> sqlite3.Row:
    activity = connection.execute(
        "SELECT * FROM activities WHERE name = ?", (activity_name,)
    ).fetchone()
    if activity is None:
        raise HTTPException(status_code=404, detail="Activity not found")
    return activity


def validate_email(email: str) -> str:
    normalized_email = email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized_email):
        raise HTTPException(status_code=422, detail="A valid email address is required")
    return normalized_email


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    with connect_database() as connection:
        rows = connection.execute(
            "SELECT * FROM activities WHERE status = 'published' ORDER BY name"
        ).fetchall()
        return {
            row["name"]: activity_response(connection, row)
            for row in rows
        }


@app.get("/categories")
def get_categories():
    with connect_database() as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT category FROM activities
            WHERE status = 'published'
            ORDER BY category COLLATE NOCASE
            """
        ).fetchall()
        return [row["category"] for row in rows]


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    email = validate_email(email)

    with connect_database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        activity = get_activity_or_404(connection, activity_name)
        if activity["status"] != "published":
            raise HTTPException(status_code=404, detail="Activity not found")
        existing_participant = connection.execute(
            "SELECT 1 FROM participants WHERE activity_name = ? AND email = ?",
            (activity_name, email),
        ).fetchone()
        pending_application = connection.execute(
            """
            SELECT 1 FROM applications
            WHERE activity_name = ? AND email = ? AND status = 'pending'
            """,
            (activity_name, email),
        ).fetchone()
        existing_waitlist_entry = connection.execute(
            "SELECT 1 FROM waitlist WHERE activity_name = ? AND email = ?",
            (activity_name, email),
        ).fetchone()
        if existing_participant or pending_application or existing_waitlist_entry:
            raise HTTPException(
                status_code=400,
                detail="Student already has an application or waitlist entry",
            )

        participant_count = connection.execute(
            "SELECT COUNT(*) FROM participants WHERE activity_name = ?",
            (activity_name,),
        ).fetchone()[0]
        if participant_count >= activity["max_participants"]:
            connection.execute(
                "INSERT INTO waitlist (activity_name, email) VALUES (?, ?)",
                (activity_name, email),
            )
            position = connection.execute(
                """
                SELECT COUNT(*) FROM waitlist
                WHERE activity_name = ? AND (created_at, id) <= (
                    SELECT created_at, id FROM waitlist
                    WHERE activity_name = ? AND email = ?
                )
                """,
                (activity_name, activity_name, email),
            ).fetchone()[0]
            result = {
                "message": (
                    f"{activity_name} is full; added to the waitlist at position {position}"
                ),
                "status": "waitlisted",
                "position": position,
            }
        else:
            connection.execute(
                """
                INSERT INTO applications (activity_name, email, status)
                VALUES (?, ?, 'pending')
                """,
                (activity_name, email),
            )
            result = {
                "message": f"Application submitted for {activity_name}",
                "status": "pending",
            }
    return result


@app.get("/applications")
def get_student_applications(email: str):
    email = validate_email(email)
    with connect_database() as connection:
        applications = connection.execute(
            """
            SELECT id, activity_name, email, status, created_at, updated_at
            FROM applications WHERE email = ? ORDER BY created_at DESC, id DESC
            """,
            (email,),
        ).fetchall()
        waitlist_entries = connection.execute(
            """
            SELECT activity_name, email, created_at
            FROM waitlist WHERE email = ?
            """,
            (email,),
        ).fetchall()
        results = [dict(application) for application in applications]
        results.extend(
            {
                "id": None,
                "activity_name": entry["activity_name"],
                "email": entry["email"],
                "status": "waitlisted",
                "created_at": entry["created_at"],
                "updated_at": None,
            }
            for entry in waitlist_entries
        )
        return sorted(
            results,
            key=lambda item: (item["created_at"], item["id"] or 0),
            reverse=True,
        )


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    x_organizer_token: str | None = Header(default=None),
):
    # Kept for API compatibility; organizer authorization is checked below.
    require_organizer(x_organizer_token)
    email = validate_email(email)
    with connect_database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        get_activity_or_404(connection, activity_name)
        cursor = connection.execute(
            "DELETE FROM participants WHERE activity_name = ? AND email = ?",
            (activity_name, email),
        )
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=400,
                detail="Student is not signed up for this activity",
            )
        connection.execute(
            """
            UPDATE applications
            SET status = 'canceled', updated_at = CURRENT_TIMESTAMP
            WHERE id = (
                SELECT id FROM applications
                WHERE activity_name = ? AND email = ? AND status = 'approved'
                ORDER BY id DESC LIMIT 1
            )
            """,
            (activity_name, email),
        )
        next_waitlisted = connection.execute(
            """
            SELECT id, email FROM waitlist
            WHERE activity_name = ?
            ORDER BY created_at, id
            LIMIT 1
            """,
            (activity_name,),
        ).fetchone()
        if next_waitlisted is not None:
            connection.execute(
                "INSERT INTO participants (activity_name, email) VALUES (?, ?)",
                (activity_name, next_waitlisted["email"]),
            )
            connection.execute(
                """
                INSERT INTO applications (activity_name, email, status)
                VALUES (?, ?, 'approved')
                """,
                (activity_name, next_waitlisted["email"]),
            )
            connection.execute(
                "DELETE FROM waitlist WHERE id = ?", (next_waitlisted["id"],)
            )
            result = {
                "message": (
                    f"Unregistered {email} from {activity_name}; "
                    f"promoted {next_waitlisted['email']} from the waitlist"
                ),
                "promoted_email": next_waitlisted["email"],
            }
        else:
            result = {"message": f"Unregistered {email} from {activity_name}"}
    return result


@app.get("/organizer/activities", dependencies=[Depends(require_organizer)])
def get_organizer_activities():
    with connect_database() as connection:
        rows = connection.execute(
            "SELECT * FROM activities ORDER BY status, name COLLATE NOCASE"
        ).fetchall()
        return [activity_response(connection, row) for row in rows]


@app.post("/organizer/activities", dependencies=[Depends(require_organizer)])
def create_activity(activity: ActivityInput):
    data = clean_activity_data(activity)
    with connect_database() as connection:
        try:
            connection.execute(
                """
                INSERT INTO activities (
                    name, description, schedule, max_participants, category,
                    subcategory, min_age, max_age, location, price,
                    learning_format, status
                ) VALUES (
                    :name, :description, :schedule, :max_participants, :category,
                    :subcategory, :min_age, :max_age, :location, :price,
                    :learning_format, :status
                )
                """,
                data,
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="Activity name already exists") from exc
        row = get_activity_or_404(connection, data["name"])
        return activity_response(connection, row)


@app.put(
    "/organizer/activities/{activity_name}",
    dependencies=[Depends(require_organizer)],
)
def update_activity(activity_name: str, activity: ActivityInput):
    data = clean_activity_data(activity)
    if data["name"] != activity_name:
        raise HTTPException(
            status_code=422,
            detail="Activity name cannot be changed; create a new activity instead",
        )
    with connect_database() as connection:
        get_activity_or_404(connection, activity_name)
        participant_count = connection.execute(
            "SELECT COUNT(*) FROM participants WHERE activity_name = ?",
            (activity_name,),
        ).fetchone()[0]
        if data["max_participants"] < participant_count:
            raise HTTPException(
                status_code=422,
                detail="Maximum participants cannot be lower than current enrollment",
            )
        connection.execute(
            """
            UPDATE activities SET
                description = :description,
                schedule = :schedule,
                max_participants = :max_participants,
                category = :category,
                subcategory = :subcategory,
                min_age = :min_age,
                max_age = :max_age,
                location = :location,
                price = :price,
                learning_format = :learning_format,
                status = :status
            WHERE name = :name
            """,
            data,
        )
        row = get_activity_or_404(connection, activity_name)
        return activity_response(connection, row)


@app.patch(
    "/organizer/activities/{activity_name}/status",
    dependencies=[Depends(require_organizer)],
)
def update_activity_status(
    activity_name: str, status: Literal["draft", "published", "archived"]
):
    with connect_database() as connection:
        get_activity_or_404(connection, activity_name)
        connection.execute(
            "UPDATE activities SET status = ? WHERE name = ?",
            (status, activity_name),
        )
    return {"message": f"Activity status set to {status}"}


@app.get("/organizer/applications", dependencies=[Depends(require_organizer)])
def get_applications(status: Literal["pending", "approved", "rejected", "canceled"] | None = None):
    with connect_database() as connection:
        if status:
            rows = connection.execute(
                """
                SELECT id, activity_name, email, status, created_at, updated_at
                FROM applications WHERE status = ?
                ORDER BY created_at, id
                """,
                (status,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, activity_name, email, status, created_at, updated_at
                FROM applications ORDER BY created_at, id
                """
            ).fetchall()
        return [dict(row) for row in rows]


@app.patch(
    "/organizer/applications/{application_id}",
    dependencies=[Depends(require_organizer)],
)
def update_application(application_id: int, update: ApplicationStatusInput):
    with connect_database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        application = connection.execute(
            "SELECT * FROM applications WHERE id = ?", (application_id,)
        ).fetchone()
        if application is None:
            raise HTTPException(status_code=404, detail="Application not found")
        if application["status"] != "pending":
            raise HTTPException(
                status_code=400,
                detail="Only pending applications can be reviewed",
            )

        if update.status == "approved":
            activity = get_activity_or_404(connection, application["activity_name"])
            participant_count = connection.execute(
                "SELECT COUNT(*) FROM participants WHERE activity_name = ?",
                (application["activity_name"],),
            ).fetchone()[0]
            if participant_count >= activity["max_participants"]:
                raise HTTPException(status_code=409, detail="Activity is full")
            connection.execute(
                "INSERT INTO participants (activity_name, email) VALUES (?, ?)",
                (application["activity_name"], application["email"]),
            )

        connection.execute(
            """
            UPDATE applications
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (update.status, application_id),
        )
    return {"message": f"Application {update.status}", "status": update.status}


if __name__ == "__main__":
    initialize_database()
