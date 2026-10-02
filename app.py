from flask import Flask, render_template, request, jsonify
import sqlite3
import json
import re
import os
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None


# ============================================================
# APP CONFIG
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "coordina.db"

app = Flask(__name__)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434/api/chat"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "gemma3:4b"
)


# ============================================================
# AI SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are Co-ordina, an event-operations assistant.

Your job is to turn messy event-team messages into structured,
actionable event information.

IMPORTANT RULES:
- Never invent facts.
- Never invent people, deadlines, times, responsibilities or availability.
- If information is unknown, use null.
- Preserve the original wording of deadlines when useful.
- Only create a deadline_iso value when an exact date and time can
  be safely determined from the supplied message/context.
- If a relative deadline such as "tomorrow" cannot be safely resolved
  to an exact calendar date, keep deadline_iso as null.
- Distinguish between a person's availability and their assigned task.
- Identify possible uncertainties rather than guessing.
- Keep task titles concise and action-oriented.
- Return ONLY valid JSON. Do not use Markdown.

OUTPUT SCHEMA:

{
  "tasks": [
    {
      "title": "string",
      "assignee": "string|null",
      "deadline_text": "string|null",
      "deadline_iso": "YYYY-MM-DD HH:MM|null",
      "priority": "low|medium|high",
      "status": "pending"
    }
  ],
  "people": [
    {
      "name": "string",
      "availability": "string|null"
    }
  ],
  "notes": [
    "string"
  ],
  "uncertainties": [
    "string"
  ]
}
"""


# ============================================================
# DATABASE
# ============================================================

def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = db()

    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            source_text TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            assignee TEXT,
            deadline_text TEXT,
            deadline_iso TEXT,
            priority TEXT NOT NULL DEFAULT 'medium',
            status TEXT NOT NULL DEFAULT 'pending',
            FOREIGN KEY(event_id)
                REFERENCES events(id)
                ON DELETE CASCADE
        );
        """
    )

    connection.commit()
    connection.close()


# ============================================================
# JSON HELPERS
# ============================================================

def clean_json(text):
    """
    Removes accidental Markdown code fences from model output
    and parses the resulting JSON.
    """

    if not isinstance(text, str):
        raise ValueError("AI returned an invalid response.")

    cleaned = text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(
        r"\s*```$",
        "",
        cleaned
    )

    return json.loads(cleaned)


def valid_deadline(value):
    """
    Only accept the exact format expected by the application.
    """

    if not value:
        return None

    value = str(value).strip()

    try:
        datetime.strptime(
            value,
            "%Y-%m-%d %H:%M"
        )
        return value
    except ValueError:
        return None


def normalize(data):
    """
    Sanitizes and normalizes AI output before it reaches
    the frontend or database.
    """

    if not isinstance(data, dict):
        data = {}

    # --------------------------------------------------------
    # TASKS
    # --------------------------------------------------------

    tasks = []

    raw_tasks = data.get("tasks", [])

    if not isinstance(raw_tasks, list):
        raw_tasks = []

    for task in raw_tasks:

        if not isinstance(task, dict):
            continue

        title = str(
            task.get("title") or ""
        ).strip()

        if not title:
            continue

        priority = str(
            task.get("priority") or "medium"
        ).lower().strip()

        if priority not in {
            "low",
            "medium",
            "high"
        }:
            priority = "medium"

        assignee = task.get("assignee")

        if assignee:
            assignee = str(assignee).strip()
        else:
            assignee = None

        deadline_text = task.get("deadline_text")

        if deadline_text:
            deadline_text = str(
                deadline_text
            ).strip()
        else:
            deadline_text = None

        deadline_iso = valid_deadline(
            task.get("deadline_iso")
        )

        tasks.append(
            {
                "title": title,
                "assignee": assignee,
                "deadline_text": deadline_text,
                "deadline_iso": deadline_iso,
                "priority": priority,
                "status": "pending"
            }
        )

    # --------------------------------------------------------
    # PEOPLE
    # --------------------------------------------------------

    people = []

    raw_people = data.get("people", [])

    if not isinstance(raw_people, list):
        raw_people = []

    seen_people = set()

    for person in raw_people:

        if not isinstance(person, dict):
            continue

        name = str(
            person.get("name") or ""
        ).strip()

        if not name:
            continue

        key = name.lower()

        if key in seen_people:
            continue

        seen_people.add(key)

        availability = person.get(
            "availability"
        )

        if availability:
            availability = str(
                availability
            ).strip()
        else:
            availability = None

        people.append(
            {
                "name": name,
                "availability": availability
            }
        )

    # --------------------------------------------------------
    # NOTES
    # --------------------------------------------------------

    notes = data.get("notes", [])

    if not isinstance(notes, list):
        notes = []

    notes = [
        str(note).strip()
        for note in notes
        if str(note).strip()
    ]

    # --------------------------------------------------------
    # UNCERTAINTIES
    # --------------------------------------------------------

    uncertainties = data.get(
        "uncertainties",
        []
    )

    if not isinstance(uncertainties, list):
        uncertainties = []

    uncertainties = [
        str(item).strip()
        for item in uncertainties
        if str(item).strip()
    ]

    return {
        "tasks": tasks,
        "people": people,
        "notes": notes,
        "uncertainties": uncertainties
    }


# ============================================================
# LOCAL AI
# ============================================================

def ai_extract(message):
    """
    Sends the event conversation to the locally running
    Ollama model.
    """

    if requests is None:
        raise RuntimeError(
            "The requests package is missing. "
            "Run: pip install -r requirements.txt"
        )

    payload = {
        "model": OLLAMA_MODEL,

        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": message
            }
        ],

        "stream": False,

        "options": {
            "temperature": 0.0
        }
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=180
    )

    response.raise_for_status()

    body = response.json()

    if "message" not in body:
        raise RuntimeError(
            "Ollama returned an unexpected response."
        )

    content = body["message"].get(
        "content",
        ""
    )

    if not content:
        raise RuntimeError(
            "The AI model returned an empty response."
        )

    return normalize(
        clean_json(content)
    )


# ============================================================
# DEMO FALLBACK
# ============================================================

def fallback_extract(message):
    """
    Lightweight fallback used only when Ollama is unavailable.

    This keeps the website demonstrable while clearly telling
    the user that the real local AI path is not active.
    """

    tasks = []
    names = []

    patterns = [
        r"\b([A-Z][a-z]+)\s+(?:will\s+)?(?:handle|manage|take care of)\s+([^\.\n]+)",

        r"\b([A-Z][a-z]+)[, ]+(?:please\s+)?"
        r"(?:get|bring|prepare|arrange|book|finish|send|make)\s+"
        r"([^\.\n]+)"
    ]

    for pattern in patterns:

        for match in re.finditer(
            pattern,
            message
        ):

            name = match.group(1)
            title = match.group(2).strip()

            names.append(name)

            if title:

                tasks.append(
                    {
                        "title": (
                            title[0].upper()
                            + title[1:]
                        ),

                        "assignee": name,
                        "deadline_text": None,
                        "deadline_iso": None,
                        "priority": "medium",
                        "status": "pending"
                    }
                )

    # Detect volunteer requests.

    if re.search(
        r"\bvolunteers?\b",
        message,
        re.IGNORECASE
    ):

        tasks.append(
            {
                "title": "Find volunteers for the event",
                "assignee": None,
                "deadline_text": None,
                "deadline_iso": None,
                "priority": "medium",
                "status": "pending"
            }
        )

    # Detect simple person names.

    for name in re.findall(
        r"\b[A-Z][a-z]{2,}\b",
        message
    ):

        names.append(name)

    people = []

    for name in sorted(
        set(names),
        key=str.lower
    ):

        people.append(
            {
                "name": name,
                "availability": None
            }
        )

    return {
        "tasks": tasks,
        "people": people,
        "notes": [],
        "uncertainties": [
            "Demo fallback is active. Start Ollama to use the real local AI model."
        ]
    }


# ============================================================
# AVAILABILITY PARSER
# ============================================================

def parse_available_after(text):
    """
    Understands phrases such as:

    after 3 PM
    after 15:00
    after 3
    """

    if not text:
        return None

    match = re.search(
        r"\bafter\s+"
        r"(\d{1,2})"
        r"(?::(\d{2}))?"
        r"\s*(am|pm)?",
        str(text),
        re.IGNORECASE
    )

    if not match:
        return None

    hour = int(match.group(1))

    minute = int(
        match.group(2) or 0
    )

    period = (
        match.group(3) or ""
    ).lower()

    if period == "pm" and hour < 12:
        hour += 12

    if period == "am" and hour == 12:
        hour = 0

    if hour > 23 or minute > 59:
        return None

    return hour * 60 + minute


# ============================================================
# CONFLICT ENGINE
# ============================================================

def conflicts(data):
    """
    Deterministic rule engine.

    AI extracts information.
    Rules decide whether extracted information creates
    a concrete conflict.
    """

    output = []

    by_person = {}

    # --------------------------------------------------------
    # Group tasks by assignee
    # --------------------------------------------------------

    for task in data.get("tasks", []):

        assignee = task.get("assignee")

        if not assignee:
            continue

        key = assignee.lower().strip()

        by_person.setdefault(
            key,
            {
                "name": assignee,
                "tasks": []
            }
        )

        by_person[key]["tasks"].append(task)

    # --------------------------------------------------------
    # Person-level checks
    # --------------------------------------------------------

    for person_key, person_data in by_person.items():

        person_name = person_data["name"]
        tasks = person_data["tasks"]

        # --------------------------------------------
        # Duplicate exact deadline
        # --------------------------------------------

        deadlines = {}

        for task in tasks:

            deadline = task.get(
                "deadline_iso"
            )

            if not deadline:
                continue

            if deadline in deadlines:

                previous = deadlines[deadline]

                output.append(
                    {
                        "severity": "high",
                        "type": "deadline collision",
                        "person": person_name,
                        "message": (
                            f"{person_name} has two tasks "
                            f"scheduled for {deadline}."
                        ),
                        "tasks": [
                            previous["title"],
                            task["title"]
                        ]
                    }
                )

            else:
                deadlines[deadline] = task

        # --------------------------------------------
        # Availability check
        # --------------------------------------------

        person = next(
            (
                p
                for p in data.get("people", [])
                if p.get("name", "").lower()
                == person_name.lower()
            ),
            None
        )

        if not person:
            continue

        availability = person.get(
            "availability"
        )

        available_after = parse_available_after(
            availability
        )

        if available_after is None:
            continue

        for task in tasks:

            deadline = task.get(
                "deadline_iso"
            )

            if not deadline:
                continue

            try:

                dt = datetime.strptime(
                    deadline,
                    "%Y-%m-%d %H:%M"
                )

            except ValueError:
                continue

            task_minutes = (
                dt.hour * 60
                + dt.minute
            )

            if task_minutes < available_after:

                output.append(
                    {
                        "severity": "high",
                        "type": "availability conflict",
                        "person": person_name,
                        "message": (
                            f"{person_name} may be unavailable "
                            f"for “{task['title']}”."
                        ),
                        "tasks": [
                            task["title"]
                        ]
                    }
                )

    # --------------------------------------------------------
    # Unassigned high-priority tasks
    # --------------------------------------------------------

    for task in data.get("tasks", []):

        if (
            not task.get("assignee")
            and task.get("priority") == "high"
        ):

            output.append(
                {
                    "severity": "medium",
                    "type": "unassigned priority task",
                    "person": None,
                    "message": (
                        f"High-priority task “{task['title']}” "
                        "does not have an assignee."
                    ),
                    "tasks": [
                        task["title"]
                    ]
                }
            )

    return output


# ============================================================
# DASHBOARD SUMMARY
# ============================================================

def dashboard_summary(data):
    tasks = data.get("tasks", [])
    people = data.get("people", [])
    conflict_list = data.get(
        "conflicts",
        []
    )

    deadlines = [
        task
        for task in tasks
        if task.get("deadline_iso")
    ]

    high_priority = [
        task
        for task in tasks
        if task.get("priority") == "high"
    ]

    unassigned = [
        task
        for task in tasks
        if not task.get("assignee")
    ]

    return {
        "tasks": len(tasks),
        "people": len(people),
        "deadlines": len(deadlines),
        "conflicts": len(conflict_list),
        "high_priority": len(high_priority),
        "unassigned": len(unassigned)
    }


# ============================================================
# ROUTES
# ============================================================

@app.get("/")
def home():
    return render_template(
        "index.html"
    )


@app.post("/api/analyze")
def analyze():

    payload = (
        request.get_json(
            silent=True
        )
        or {}
    )

    message = (
        payload.get("message")
        or ""
    ).strip()

    if not message:

        return jsonify(
            error="Paste some event messages first."
        ), 400

    try:

        # --------------------------------------------
        # Try real local AI first
        # --------------------------------------------

        try:

            data = ai_extract(message)
            mode = "local-ai"

        except Exception as error:

            # ----------------------------------------
            # Fallback
            # ----------------------------------------

            data = fallback_extract(
                message
            )

            mode = "demo"

            data["uncertainties"].append(
                f"Local AI unavailable: {error}"
            )

        # --------------------------------------------
        # Deterministic conflict detection
        # --------------------------------------------

        data["conflicts"] = conflicts(
            data
        )

        # --------------------------------------------
        # Dashboard numbers
        # --------------------------------------------

        data["summary"] = dashboard_summary(
            data
        )

        return jsonify(
            mode=mode,
            model=OLLAMA_MODEL,
            data=data
        )

    except Exception as error:

        return jsonify(
            error=str(error)
        ), 500


# ============================================================
# SAVE EVENT
# ============================================================

@app.post("/api/events")
def save_event():

    payload = (
        request.get_json(
            silent=True
        )
        or {}
    )

    name = (
        payload.get("name")
        or "Untitled event"
    ).strip()

    source = (
        payload.get("source")
        or ""
    )

    data = (
        payload.get("data")
        or {}
    )

    connection = db()

    cursor = connection.execute(
        """
        INSERT INTO events
        (
            name,
            source_text,
            created_at
        )
        VALUES (?, ?, ?)
        """,
        (
            name,
            source,
            datetime.now().isoformat(
                timespec="seconds"
            )
        )
    )

    event_id = cursor.lastrowid

    for task in data.get(
        "tasks",
        []
    ):

        connection.execute(
            """
            INSERT INTO tasks
            (
                event_id,
                title,
                assignee,
                deadline_text,
                deadline_iso,
                priority,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                task.get("title"),
                task.get("assignee"),
                task.get("deadline_text"),
                task.get("deadline_iso"),
                task.get("priority", "medium"),
                "pending"
            )
        )

    connection.commit()
    connection.close()

    return jsonify(
        id=event_id,
        message="Event saved successfully."
    )


# ============================================================
# LIST SAVED EVENTS
# ============================================================

@app.get("/api/events")
def list_events():

    connection = db()

    events = connection.execute(
        """
        SELECT *
        FROM events
        ORDER BY id DESC
        """
    ).fetchall()

    output = []

    for event in events:

        tasks = connection.execute(
            """
            SELECT *
            FROM tasks
            WHERE event_id = ?
            ORDER BY id
            """,
            (
                event["id"],
            )
        ).fetchall()

        output.append(
            {
                "id": event["id"],
                "name": event["name"],
                "created_at": event["created_at"],
                "tasks": [
                    dict(task)
                    for task in tasks
                ]
            }
        )

    connection.close()

    return jsonify(output)


# ============================================================
# STARTUP
# ============================================================

init_db()


if __name__ == "__main__":
    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )