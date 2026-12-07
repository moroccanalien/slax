#!/usr/bin/env python3
import argparse
import datetime
import json
import os
import re
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

DB_LOCKS = {}
LOCKS_GUARD = threading.Lock()


def get_lock(db_path: str) -> threading.Lock:
    with LOCKS_GUARD:
        if db_path not in DB_LOCKS:
            DB_LOCKS[db_path] = threading.Lock()
        return DB_LOCKS[db_path]


def slugify(value: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower())
    s = s.strip("-")
    return s or "workspace"


def today_str(offset_days: int = 0) -> str:
    dt = datetime.date.today() + datetime.timedelta(days=offset_days)
    return dt.isoformat()


def init_database(db_path: str, ws_name: str = "Workspace", ws_desc: str = "") -> None:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    lock = get_lock(db_path)
    with lock:
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        cur = conn.cursor()

        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS workspace_meta (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chain_nodes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                x REAL NOT NULL,
                y REAL NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS chain_links (
                id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                target TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS schedule_entries (
                id TEXT PRIMARY KEY,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                title TEXT NOT NULL,
                tag TEXT NOT NULL,
                status TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );
            """
        )

        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        meta_row = cur.execute("SELECT id FROM workspace_meta WHERE id = 1").fetchone()
        if not meta_row:
            cur.execute(
                "INSERT INTO workspace_meta (id, name, description, created_at, updated_at) VALUES (1, ?, ?, ?, ?)",
                (ws_name, ws_desc, now, now),
            )

        # Seed starter data only if all tables are completely empty
        node_count = cur.execute("SELECT COUNT(*) FROM chain_nodes").fetchone()[0]
        note_count = cur.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        sched_count = cur.execute("SELECT COUNT(*) FROM schedule_entries").fetchone()[0]

        if node_count == 0 and note_count == 0 and sched_count == 0:
            starter_nodes = [
                ("node_1", "Data Source", "Initial input record entering the chain.", -240, -30, 1),
                ("node_2", "Processing Node", "Transforms and verifies incoming data fields.", 0, 45, 2),
                ("node_3", "Final Output", "Stores linked result at the end of the chain.", 240, -30, 3),
            ]
            cur.executemany(
                "INSERT INTO chain_nodes (id, title, description, x, y, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
                starter_nodes,
            )
            cur.executemany(
                "INSERT INTO chain_links (id, source, target) VALUES (?, ?, ?)",
                [("link_1", "node_1", "node_2"), ("link_2", "node_2", "node_3")],
            )
            cur.executemany(
                "INSERT INTO notes (id, title, body, updated_at) VALUES (?, ?, ?, ?)",
                [
                    (
                        "note_1",
                        "Workspace Checklist",
                        "Stored in SQLite on Debian. Switch workspaces in the header to isolate projects.",
                        now,
                    ),
                    (
                        "note_2",
                        "Bash & SQLite Tip",
                        "Run 'workspace-app list' or 'workspace-app backup' from terminal anytime.",
                        now,
                    ),
                ],
            )
            cur.executemany(
                "INSERT INTO schedule_entries (id, date, time, title, tag, status, description) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        "entry_1",
                        today_str(0),
                        "09:00",
                        "Morning System & Task Review",
                        "Work",
                        "Done",
                        "Verify daily priorities, check SQLite logs, and outline key milestones.",
                    ),
                    (
                        "entry_2",
                        today_str(0),
                        "13:30",
                        "Workspace Architecture Session",
                        "Study",
                        "In Progress",
                        "Organize nodes, notes, and milestones inside the active workspace.",
                    ),
                    (
                        "entry_3",
                        today_str(1),
                        "10:00",
                        "Checkpoint & SQLite Backup",
                        "Task",
                        "Planned",
                        "Run workspace-app backup to snapshot the current database.",
                    ),
                ],
            )

        conn.commit()
        conn.close()


def read_workspace_bundle(db_path: str) -> dict:
    lock = get_lock(db_path)
    with lock:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        meta_row = cur.execute("SELECT name, description, created_at, updated_at FROM workspace_meta WHERE id = 1").fetchone()
        slug = os.path.splitext(os.path.basename(db_path))[0]
        meta = {
            "slug": slug,
            "name": meta_row["name"] if meta_row else slug,
            "description": meta_row["description"] if meta_row else "",
            "createdAt": meta_row["created_at"] if meta_row else "",
            "updatedAt": meta_row["updated_at"] if meta_row else "",
        }

        nodes = [
            dict(r)
            for r in cur.execute(
                "SELECT id, title, description, x, y FROM chain_nodes ORDER BY sort_order ASC, rowid ASC"
            ).fetchall()
        ]
        links = [
            dict(r)
            for r in cur.execute("SELECT id, source, target FROM chain_links ORDER BY rowid ASC").fetchall()
        ]
        notes = [
            {
                "id": r["id"],
                "title": r["title"],
                "body": r["body"],
                "updatedAt": r["updated_at"],
            }
            for r in cur.execute("SELECT id, title, body, updated_at FROM notes ORDER BY updated_at DESC, rowid DESC").fetchall()
        ]
        entries = [
            dict(r)
            for r in cur.execute(
                "SELECT id, date, time, title, tag, status, description FROM schedule_entries ORDER BY date ASC, time ASC, rowid ASC"
            ).fetchall()
        ]
        conn.close()

    return {
        "workspace": meta,
        "chain": {"nodes": nodes, "links": links},
        "notes": notes,
        "schedule": entries,
    }


def write_workspace_bundle(db_path: str, payload: dict, replace_all: bool = True) -> dict:
    lock = get_lock(db_path)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with lock:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        if "workspace" in payload and isinstance(payload["workspace"], dict):
            w = payload["workspace"]
            name = str(w.get("name") or "").strip()
            desc = str(w.get("description") or "").strip()
            existing = cur.execute("SELECT name, description, created_at FROM workspace_meta WHERE id = 1").fetchone()
            if existing:
                cur.execute(
                    "UPDATE workspace_meta SET name = COALESCE(NULLIF(?, ''), name), description = ?, updated_at = ? WHERE id = 1",
                    (name, desc if "description" in w else existing[1], now),
                )
            else:
                cur.execute(
                    "INSERT INTO workspace_meta (id, name, description, created_at, updated_at) VALUES (1, ?, ?, ?, ?)",
                    (name or "Workspace", desc, now, now),
                )
        else:
            cur.execute("UPDATE workspace_meta SET updated_at = ? WHERE id = 1", (now,))

        if "chain" in payload and isinstance(payload["chain"], dict):
            nodes = payload["chain"].get("nodes")
            links = payload["chain"].get("links")
            if isinstance(nodes, list) and isinstance(links, list):
                if replace_all:
                    cur.execute("DELETE FROM chain_nodes")
                    cur.execute("DELETE FROM chain_links")
                for idx, n in enumerate(nodes):
                    cur.execute(
                        "INSERT OR REPLACE INTO chain_nodes (id, title, description, x, y, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            str(n["id"]),
                            str(n["title"]),
                            str(n["description"]),
                            float(n["x"]),
                            float(n["y"]),
                            idx + 1,
                        ),
                    )
                for l in links:
                    cur.execute(
                        "INSERT OR REPLACE INTO chain_links (id, source, target) VALUES (?, ?, ?)",
                        (str(l["id"]), str(l["source"]), str(l["target"])),
                    )

        if "notes" in payload and isinstance(payload["notes"], list):
            if replace_all:
                cur.execute("DELETE FROM notes")
            for n in payload["notes"]:
                cur.execute(
                    "INSERT OR REPLACE INTO notes (id, title, body, updated_at) VALUES (?, ?, ?, ?)",
                    (
                        str(n["id"]),
                        str(n["title"]),
                        str(n["body"]),
                        str(n.get("updatedAt") or now),
                    ),
                )

        if "schedule" in payload and isinstance(payload["schedule"], list):
            if replace_all:
                cur.execute("DELETE FROM schedule_entries")
            for s in payload["schedule"]:
                cur.execute(
                    "INSERT OR REPLACE INTO schedule_entries (id, date, time, title, tag, status, description) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        str(s["id"]),
                        str(s["date"]),
                        str(s["time"]),
                        str(s["title"]),
                        str(s.get("tag") or "General"),
                        str(s.get("status") or "Planned"),
                        str(s.get("description") or ""),
                    ),
                )

        conn.commit()
        conn.close()

    return read_workspace_bundle(db_path)


def list_workspaces(ws_dir: str) -> list:
    os.makedirs(ws_dir, exist_ok=True)
    default_db = os.path.join(ws_dir, "default.db")
    if not os.path.exists(default_db):
        init_database(default_db, "Default Workspace", "Primary local workspace")

    items = []
    for fname in sorted(os.listdir(ws_dir)):
        if not fname.endswith(".db"):
            continue
        slug = fname[:-3]
        db_path = os.path.join(ws_dir, fname)
        lock = get_lock(db_path)
        with lock:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            meta = cur.execute("SELECT name, description, updated_at FROM workspace_meta WHERE id = 1").fetchone()
            nodes_cnt = cur.execute("SELECT COUNT(*) FROM chain_nodes").fetchone()[0]
            notes_cnt = cur.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
            sched_cnt = cur.execute("SELECT COUNT(*) FROM schedule_entries").fetchone()[0]
            conn.close()

        items.append(
            {
                "slug": slug,
                "name": meta["name"] if meta else slug,
                "description": meta["description"] if meta else "",
                "updatedAt": meta["updated_at"] if meta else "",
                "counts": {
                    "nodes": nodes_cnt,
                    "notes": notes_cnt,
                    "schedule": sched_cnt,
                },
            }
        )
    return items


def make_handler(app_dir: str, ws_dir: str):
    html_path = os.path.join(app_dir, "index.html")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, code: int, data: dict) -> None:
            raw = json.dumps(data).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_html(self) -> None:
            with open(html_path, "rb") as f:
                raw = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            body = self.rfile.read(length).decode("utf-8")
            return json.loads(body)

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/" or path == "/index.html":
                self._send_html()
                return

            if path == "/api/workspaces":
                self._send_json(200, {"workspaces": list_workspaces(ws_dir)})
                return

            m = re.match(r"^/api/workspaces/([a-z0-9-]+)$", path)
            if m:
                slug = slugify(m.group(1))
                db_path = os.path.join(ws_dir, f"{slug}.db")
                if not os.path.exists(db_path):
                    self._send_json(404, {"error": f"Workspace '{slug}' not found"})
                    return
                self._send_json(200, read_workspace_bundle(db_path))
                return

            self._send_json(404, {"error": "Not found"})

        def do_POST(self):
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/workspaces":
                try:
                    data = self._read_body()
                except json.JSONDecodeError:
                    self._send_json(400, {"error": "Invalid JSON"})
                    return

                name = str(data.get("name") or "").strip()
                desc = str(data.get("description") or "").strip()
                if not name:
                    self._send_json(400, {"error": "Workspace name is required"})
                    return

                slug = slugify(data.get("slug") or name)
                db_path = os.path.join(ws_dir, f"{slug}.db")
                if os.path.exists(db_path):
                    self._send_json(409, {"error": f"Workspace '{slug}' already exists"})
                    return

                init_database(db_path, name, desc)
                self._send_json(201, read_workspace_bundle(db_path))
                return

            self._send_json(404, {"error": "Not found"})

        def do_PUT(self):
            parsed = urlparse(self.path)
            path = parsed.path

            m = re.match(r"^/api/workspaces/([a-z0-9-]+)$", path)
            if m:
                slug = slugify(m.group(1))
                db_path = os.path.join(ws_dir, f"{slug}.db")
                if not os.path.exists(db_path):
                    self._send_json(404, {"error": f"Workspace '{slug}' not found"})
                    return
                try:
                    data = self._read_body()
                except json.JSONDecodeError:
                    self._send_json(400, {"error": "Invalid JSON"})
                    return

                bundle = write_workspace_bundle(db_path, data, replace_all=True)
                self._send_json(200, bundle)
                return

            self._send_json(404, {"error": "Not found"})

        def do_DELETE(self):
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            m = re.match(r"^/api/workspaces/([a-z0-9-]+)$", path)
            if m:
                slug = slugify(m.group(1))
                if slug == "default":
                    self._send_json(400, {"error": "Cannot delete the default workspace"})
                    return
                db_path = os.path.join(ws_dir, f"{slug}.db")
                if not os.path.exists(db_path):
                    self._send_json(404, {"error": f"Workspace '{slug}' not found"})
                    return
                lock = get_lock(db_path)
                with lock:
                    for suffix in ("", "-wal", "-shm"):
                        p = db_path + suffix
                        if os.path.exists(p):
                            os.remove(p)
                self._send_json(200, {"deleted": slug, "force": qs.get("force", ["0"])[0] == "1"})
                return

            self._send_json(404, {"error": "Not found"})

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--init-db")
    parser.add_argument("--name", default="Workspace")
    parser.add_argument("--desc", default="")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--ws-dir")
    parser.add_argument("--app-dir")
    args = parser.parse_args()

    if args.init_db:
        init_database(args.init_db, args.name, args.desc)
        return

    ws_dir = args.ws_dir or os.path.expanduser("~/.local/share/workspace-app/workspaces")
    app_dir = args.app_dir or os.path.dirname(os.path.abspath(__file__))
    os.makedirs(ws_dir, exist_ok=True)
    init_database(os.path.join(ws_dir, "default.db"), "Default Workspace", "Primary local workspace")

    server = ThreadingHTTPServer((args.host, args.port), make_handler(app_dir, ws_dir))
    server.serve_forever()


if __name__ == "__main__":
    main()
