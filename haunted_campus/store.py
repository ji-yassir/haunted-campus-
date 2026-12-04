"""SQLite persistence, schema upgrades, audit history and deterministic demo data."""
import datetime as dt
import os
import random
import sqlite3
import sys
from campus import BUILDINGS, to_latlon
from monsters import CATEGORIES


def _data_dir():
    """Frozen (PyInstaller) builds keep the database next to the executable."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


DB = os.environ.get("HAUNTED_DB", os.path.join(_data_dir(), "haunted.db"))
STATUSES = ("open", "in_progress", "resolved")
CATEGORY_SQL = ",".join("'{}'".format(c) for c in CATEGORIES)
SCHEMA = f"""CREATE TABLE IF NOT EXISTS incidents(
 id INTEGER PRIMARY KEY,
 title TEXT NOT NULL,
 category TEXT NOT NULL CHECK(category IN ({CATEGORY_SQL})),
 severity INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 3),
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','in_progress','resolved')),
 building TEXT NOT NULL,
 lat REAL NOT NULL,
 lon REAL NOT NULL,
 created TEXT NOT NULL,
 description TEXT NOT NULL DEFAULT '',
 reporter TEXT NOT NULL DEFAULT 'Anonymous',
 updated TEXT NOT NULL DEFAULT ''
)"""
EVENT_SCHEMA = """CREATE TABLE IF NOT EXISTS incident_events(
 id INTEGER PRIMARY KEY,
 incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
 event_type TEXT NOT NULL,
 message TEXT NOT NULL,
 actor TEXT NOT NULL DEFAULT 'System',
 created TEXT NOT NULL
)"""
TITLES = {
    "electricity": "Power outage", "wifi": "Wi-Fi keeps dropping", "equipment": "Broken equipment",
    "structure": "Cracked wall or door", "plumbing": "Water leak", "lighting": "Lights out",
    "security": "Door lock failure", "cleanliness": "Overflowing bins", "mixed": "Unidentified presence",
    "unclassified": "Unclassified problem",
}
DESCRIPTIONS = {
    "electricity": "Power is intermittent and the nearby sockets should be inspected.",
    "wifi": "The connection drops repeatedly in this area.",
    "equipment": "The equipment is not working as expected and needs inspection.",
    "structure": "A damaged surface or fixture may need maintenance.",
    "plumbing": "There are signs of a leak or drainage problem.",
    "lighting": "The area is darker than usual because the lighting is not working.",
    "security": "The access point does not appear to secure properly.",
    "cleanliness": "The area needs cleaning or waste collection.",
    "mixed": "The cause or type of the incident is not yet clear.",
    "unclassified": "The problem type is unknown and needs assessment.",
}


def _now():
    return dt.datetime.now().isoformat(timespec="seconds")


def connect(path=None):
    db_path = path or DB
    if db_path != ":memory:":
        parent = os.path.dirname(os.path.abspath(db_path))
        os.makedirs(parent, exist_ok=True)
    c = sqlite3.connect(db_path, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    c.execute("PRAGMA busy_timeout = 10000")
    c.execute(SCHEMA)
    # Lightweight, backwards-compatible migration for databases created by v1.
    columns = {row[1] for row in c.execute("PRAGMA table_info(incidents)")}
    migrations = {
        "description": "ALTER TABLE incidents ADD COLUMN description TEXT NOT NULL DEFAULT ''",
        "reporter": "ALTER TABLE incidents ADD COLUMN reporter TEXT NOT NULL DEFAULT 'Anonymous'",
        "updated": "ALTER TABLE incidents ADD COLUMN updated TEXT NOT NULL DEFAULT ''",
    }
    for name, sql in migrations.items():
        if name not in columns:
            c.execute(sql)
    c.execute("UPDATE incidents SET updated = created WHERE updated = '' OR updated IS NULL")
    category_schema = c.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='incidents'"
    ).fetchone()["sql"]
    if not all(f"'{category}'" in category_schema for category in CATEGORIES):
        c.commit()
        c.execute("PRAGMA foreign_keys = OFF")
        try:
            c.execute("BEGIN")
            c.execute(SCHEMA.replace("incidents(", "incidents_v2(", 1))
            fields = "id,title,category,severity,status,building,lat,lon,created,description,reporter,updated"
            c.execute(f"INSERT INTO incidents_v2 ({fields}) SELECT {fields} FROM incidents")
            c.execute("DROP TABLE incidents")
            c.execute("ALTER TABLE incidents_v2 RENAME TO incidents")
            c.commit()
        except sqlite3.Error:
            c.rollback()
            raise
        finally:
            c.execute("PRAGMA foreign_keys = ON")
    c.execute(EVENT_SCHEMA)
    c.execute("CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_incidents_created ON incidents(created)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_events_incident ON incident_events(incident_id, id)")
    c.commit()
    return c


def all_incidents(c):
    return [dict(r) for r in c.execute("SELECT * FROM incidents ORDER BY id DESC")]


def get_incident(c, incident_id):
    row = c.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    return dict(row) if row else None


def add(c, title, category, severity, building, x, y, created=None, status="open",
        description="", reporter="Anonymous", actor="Student", updated=None):
    lat, lon = to_latlon(x, y)
    stamp = created or _now()
    cur = c.execute(
        "INSERT INTO incidents(title,category,severity,status,building,lat,lon,created,description,reporter,updated) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (title, category, severity, status, building, lat, lon, stamp, description, reporter, updated or stamp),
    )
    incident_id = cur.lastrowid
    add_event(c, incident_id, "reported", "Incident reported", actor, stamp)
    return incident_id


def add_event(c, incident_id, event_type, message, actor="System", created=None):
    c.execute(
        "INSERT INTO incident_events(incident_id,event_type,message,actor,created) VALUES(?,?,?,?,?)",
        (incident_id, event_type, message, actor, created or _now()),
    )


def set_status(c, incident_id, status, actor="Administrator"):
    if status not in STATUSES:
        raise ValueError("Invalid incident status")
    incident = get_incident(c, incident_id)
    if not incident:
        return False
    previous = incident["status"]
    if previous == status:
        return True
    stamp = _now()
    c.execute("UPDATE incidents SET status=?, updated=? WHERE id=?", (status, stamp, incident_id))
    labels = {"open": "Open", "in_progress": "In progress", "resolved": "Resolved"}
    add_event(c, incident_id, "status_changed", f"Status changed: {labels[previous]} → {labels[status]}", actor, stamp)
    return True


def events_for(c, incident_id):
    return [dict(r) for r in c.execute(
        "SELECT * FROM incident_events WHERE incident_id=? ORDER BY id DESC", (incident_id,)
    )]


def around(name, rng, spread=9):
    b = next(b for b in BUILDINGS if b[0] == name)
    return b[1] + b[3] / 2 + rng.gauss(0, spread), b[2] + b[4] / 2 + rng.gauss(0, spread)


def seed(c, n=150, seed_=13):
    """Create repeatable demo records; never duplicates an existing dataset."""
    rng, now = random.Random(seed_), dt.datetime.now()
    hot = {
        "Training Ground (TG)": "equipment",
        "Amphis 1-3": "security",
        "Girls' Dorms": "plumbing",
        "Boys' Dorms 2": "plumbing",
        "Bâtiment D (BD)": "electricity",
        "Refectory (R)": "cleanliness",
        "Boys' Dorms 1": "plumbing",
        "Bâtiment C (BC)": "wifi",
        "Main Amphi (Zlafa)": "lighting",
        "Library": "wifi",
        "Bâtiment A (BA)": "structure",
        "Bâtiment B (BB)": "wifi",
    }
    names, cats = [b[0] for b in BUILDINGS], list(CATEGORIES)
    for _ in range(n):
        if rng.random() < 0.7:
            name = rng.choice(list(hot))
            cat = hot[name] if rng.random() < 0.8 else rng.choice(cats)
        else:
            name, cat = rng.choice(names), rng.choice(cats)
        x, y = around(name, rng)
        status = rng.choices(STATUSES, [6, 2, 3])[0]
        created_dt = now - dt.timedelta(days=rng.randint(1 if status == "resolved" else 0, 20))
        created = created_dt.isoformat(timespec="seconds")
        updated_dt = created_dt
        if status == "resolved":
            max_hours = max(1, int((now - created_dt).total_seconds() // 3600))
            updated_dt = created_dt + dt.timedelta(hours=rng.randint(1, min(48, max_hours)))
        incident_id = add(c, f"{TITLES[cat]} near {name}", cat, rng.randint(1, 3), name, x, y, created,
                          status, DESCRIPTIONS[cat], "Campus demo data", "Demo generator",
                          updated_dt.isoformat(timespec="seconds"))
        if status != "open":
            label = "in progress" if status == "in_progress" else "resolved"
            add_event(c, incident_id, "status_changed", f"Demo incident initially marked {label}",
                      "Demo generator", updated_dt.isoformat(timespec="seconds"))
    c.commit()
