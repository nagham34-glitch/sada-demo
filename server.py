import argparse
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from analyze import build_report
from gemini_report import add_gemini_summary

ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "messages.sqlite3"
FILES = {
    "/": ("index.html", "text/html"),
    "/index.html": ("index.html", "text/html"),
    "/employee.html": ("employee.html", "text/html"),
    "/manager.html": ("manager.html", "text/html"),
    "/employee.js": ("employee.js", "text/javascript"),
    "/report.js": ("report.js", "text/javascript"),
    "/logo.png": ("logo.png", "image/png"),
}


class DemoHandler(BaseHTTPRequestHandler):
    def respond(self, status, content, media_type, summary_source=None):
        self.send_response(status)
        self.send_header("Content-Type", media_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        if summary_source:
            self.send_header("X-Sada-Summary", summary_source)
        self.end_headers()
        self.wfile.write(content)

    def respond_json(self, status, data, summary_source=None):
        self.respond(status, json.dumps(data).encode("utf-8"), "application/json", summary_source)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/v1/report":
            self.get_report()
            return
        item = FILES.get(path)
        if item is None:
            self.respond_json(404, {"error": "not_found"})
            return
        name, media_type = item
        try:
            content = (ROOT / name).read_bytes()
        except FileNotFoundError:
            self.respond_json(404, {"error": "not_found"})
            return
        self.respond(200, content, media_type)

    def get_report(self):
        try:
            with closing(sqlite3.connect(str(DATABASE))) as db:
                responses = db.execute(
                    "SELECT message_text FROM messages WHERE is_demo = 1"
                ).fetchall()
        except sqlite3.Error:
            self.respond_json(500, {"error": "report_unavailable"})
            return

        self.send_report([row[0] for row in responses])

    def send_report(self, messages):
        report = build_report(messages)
        if report is None:
            self.respond_json(200, {"status": "insufficient_responses", "remaining": 5 - len(messages)})
            return
        summary_source = add_gemini_summary(report, len(messages))
        self.respond_json(200, report, summary_source)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/v1/messages", "/api/v1/summarize"):
            self.respond_json(404, {"error": "not_found"})
            return
        if self.headers.get_content_type() != "application/json":
            self.respond_json(415, {"error": "expected_json"})
            return

        try:
            size = int(self.headers.get("Content-Length", "0"))
            limit = 262144 if path == "/api/v1/summarize" else 16384
            if not 0 < size <= limit:
                raise ValueError("Invalid request size")
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            if path == "/api/v1/summarize":
                messages = payload.get("messages")
                if not isinstance(messages, list):
                    raise ValueError("Expected a list of messages")
                cleaned_messages = [self.clean_message(message) for message in messages]
            else:
                cleaned = self.clean_message(payload.get("message"))
        except (ValueError, UnicodeError):
            error = "invalid_messages" if path == "/api/v1/summarize" else "invalid_message"
            self.respond_json(400, {"error": error})
            return

        if path == "/api/v1/summarize":
            from subprocess import TimeoutExpired
            from gemini_report import analyze_demo_messages

            if len(cleaned_messages) < 5:
                self.respond_json(200, {
                    "status": "insufficient_responses",
                    "remaining": 5 - len(cleaned_messages),
                })
                return

            try:
                report = analyze_demo_messages(cleaned_messages)
            except (RuntimeError, OSError, TimeoutExpired):
                self.respond_json(503, {"error": "analysis_unavailable"})
                return

            self.respond_json(200, report, "gemini")
            return

        try:
            with closing(sqlite3.connect(str(DATABASE))) as db, db:
                db.execute("INSERT INTO messages (message_text, is_demo) VALUES (?, 1)", (cleaned,))
        except sqlite3.Error:
            self.respond_json(500, {"error": "save_failed"})
            return
        self.respond_json(201, {"saved": True})

    @staticmethod
    def clean_message(message):
        if not isinstance(message, str):
            raise ValueError("Expected a text message")
        cleaned = message.strip()
        if not 1 <= len(cleaned) <= 1000:
            raise ValueError("Invalid message length")
        cleaned.encode("utf-8")
        return cleaned


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8004)
    args = parser.parse_args()
    with closing(sqlite3.connect(str(DATABASE))) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                message_text TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                is_demo INTEGER NOT NULL
            )
        """)
    with ThreadingHTTPServer(("127.0.0.1", args.port), DemoHandler) as server:
        print("Open http://127.0.0.1:{}/".format(server.server_port), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
