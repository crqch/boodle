#!/usr/bin/env python3
"""Tiny mock Moodle for exercising boodle end to end without a real server.

Usage: python3 scripts/mock_moodle.py [PORT]
Password login: ada / s3cret
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18765
BASE = f"http://127.0.0.1:{PORT}"
VALID_TOKEN = "tok_abc"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_text(self, text, code=200):
        body = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parts = urlsplit(self.path)
        query = parse_qs(parts.query)
        if parts.path == "/pluginfile.php/1/hello.txt":
            if query.get("token") == [VALID_TOKEN]:
                self.send_text("hello from mock Moodle\n")
            else:
                self.send_text("invalid token\n", 403)
            return
        self.send_text("not found\n", 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode()
        form = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}

        if self.path == "/login/token.php":
            if (
                form.get("username") == "ada"
                and form.get("password") == "s3cret"
                and form.get("service") == "moodle_mobile_app"
            ):
                self.send_json({"token": VALID_TOKEN, "privatetoken": "priv_xyz"})
            else:
                self.send_json(
                    {"error": "Invalid login, please try again", "errorcode": "invalidlogin"}
                )
            return

        if self.path == "/webservice/rest/server.php":
            if form.get("wstoken") != VALID_TOKEN:
                self.send_json(
                    {
                        "exception": "moodle_exception",
                        "errorcode": "invalidtoken",
                        "message": "Invalid token - token not found",
                    }
                )
                return
            function = form.get("wsfunction")
            if function == "core_webservice_get_site_info":
                self.send_json(
                    {
                        "sitename": "Mock Moodle",
                        "username": "ada",
                        "fullname": "Ada Lovelace",
                        "userid": 42,
                        "siteurl": BASE,
                        "release": "4.5 (Build)",
                    }
                )
            elif function == "core_enrol_get_users_courses":
                if form.get("userid") != "42":
                    self.send_json(
                        {
                            "exception": "moodle_exception",
                            "errorcode": "invaliduser",
                            "message": "bad user",
                        }
                    )
                    return
                self.send_json(
                    [
                        {
                            "id": 2,
                            "shortname": "PF",
                            "fullname": "Functional &amp; Logic Programming",
                            "isfavourite": False,
                        },
                        {
                            "id": 1,
                            "shortname": "AiSD",
                            "fullname": "Algorithms",
                            "isfavourite": True,
                        },
                    ]
                )
            else:
                self.send_json(
                    {
                        "exception": "moodle_exception",
                        "errorcode": "invalidfunction",
                        "message": "bad function",
                    }
                )
            return

        self.send_text("not found\n", 404)


if __name__ == "__main__":
    print(f"mock Moodle on {BASE} (ada / s3cret)", flush=True)
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
