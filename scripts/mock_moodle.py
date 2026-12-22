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


def file_url(name):
    return f"{BASE}/webservice/pluginfile.php/1/{name}"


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
        if parts.path.startswith("/webservice/pluginfile.php/"):
            if query.get("token") != [VALID_TOKEN]:
                self.send_text("invalid token\n", 403)
                return
            name = parts.path.rsplit("/", 1)[-1]
            if name.endswith(".pdf"):
                self.send_text("%PDF-1.4 mock pdf\n")
            elif name.endswith(".rs"):
                self.send_text("fn main() { println!(\"hi\"); }\n")
            else:
                self.send_text("hello from mock Moodle\n")
            return
        self.send_text("not found\n", 404)

    def moodle_api(self, form):
        if form.get("wstoken") != VALID_TOKEN:
            return {
                "exception": "moodle_exception",
                "errorcode": "invalidtoken",
                "message": "Invalid token - token not found",
            }
        fn = form.get("wsfunction")
        if fn == "core_webservice_get_site_info":
            return {
                "sitename": "Mock Moodle",
                "username": "ada",
                "fullname": "Ada Lovelace",
                "userid": 42,
                "siteurl": BASE,
                "release": "4.5 (Build)",
            }
        if fn == "core_enrol_get_users_courses":
            return [
                {
                    "id": 2,
                    "shortname": "PF-2025/26L",
                    "fullname": "Functional Programming (25/26)",
                    "summary": "OCaml and type inference.",
                    "isfavourite": False,
                },
                {
                    "id": 1,
                    "shortname": "AiSD-2026Z",
                    "fullname": "Algorithms &amp; Data Structures",
                    "summary": "Divide and conquer, DP, graphs.",
                    "isfavourite": True,
                    "progress": 72.0,
                    "format": "weeks",
                },
            ]
        if fn == "core_course_get_contents":
            if form.get("courseid") == "1":
                return [
                    {
                        "id": 1010,
                        "section": 0,
                        "name": "General",
                        "summary": "<p>Course syllabus and announcements.</p>",
                        "visible": 1,
                        "modules": [
                            {
                                "id": 10101,
                                "name": "Announcements",
                                "modname": "forum",
                                "uservisible": True,
                                "description": "<p>Official announcements.</p>",
                            },
                            {
                                "id": 10102,
                                "name": "Course Syllabus &amp; Grading Rules",
                                "modname": "page",
                                "uservisible": True,
                                "description": "<p>Read me first.</p>",
                            },
                        ],
                    },
                    {
                        "id": 1011,
                        "section": 1,
                        "name": "7 December - 13 December — Dynamic Programming",
                        "summary": "",
                        "visible": 1,
                        "modules": [
                            {
                                "id": 10111,
                                "name": "Lecture 2 — Dynamic Programming",
                                "modname": "resource",
                                "uservisible": True,
                                "description": "<p>Slides for lecture 2.</p>",
                                "contents": [
                                    {
                                        "type": "file",
                                        "filename": "lecture02_dp.pdf",
                                        "filepath": "/",
                                        "filesize": 1234,
                                        "fileurl": file_url("lecture02_dp.pdf"),
                                    }
                                ],
                            },
                            {
                                "id": 10113,
                                "name": "Visualgo",
                                "modname": "url",
                                "uservisible": True,
                                "url": "https://example.org/visualgo",
                                "contents": [
                                    {
                                        "type": "url",
                                        "fileurl": "https://example.org/visualgo",
                                    }
                                ],
                            },
                            {
                                "id": 10122,
                                "name": "Lab 2 — Weighted Interval Scheduling",
                                "modname": "assign",
                                "uservisible": True,
                                "description": "<p>Implement it.</p>",
                            },
                        ],
                    },
                ]
            return [
                {
                    "id": 1031,
                    "section": 1,
                    "name": "Week 1 — OCaml Basics",
                    "summary": "",
                    "visible": 1,
                    "modules": [
                        {
                            "id": 10311,
                            "name": "pf_01_ocaml.pdf",
                            "modname": "resource",
                            "uservisible": True,
                            "contents": [
                                {
                                    "type": "file",
                                    "filename": "pf_01_ocaml.pdf",
                                    "filepath": "/",
                                    "filesize": 1234,
                                    "fileurl": file_url("pf_01_ocaml.pdf"),
                                }
                            ],
                        }
                    ],
                }
            ]
        if fn == "mod_page_get_pages_by_courses":
            return {
                "pages": [
                    {
                        "coursemodule": 10102,
                        "content": "<h2>Grading</h2><p>Six assignments &amp; a final exam.</p><p>See https://example.org/guide for details.</p>",
                    }
                ]
            }
        if fn == "mod_forum_get_forum_discussions":
            return {
                "discussions": [
                    {
                        "id": 9001,
                        "discussion": 9001,
                        "name": "Lab 2 deadline",
                        "subject": "Lab 2 deadline extended",
                        "userfullname": "Prof. Jan Kowalski",
                        "timemodified": 1796740000,
                        "pinned": True,
                        "message": "<p>Submissions are extended to Sunday 23:59.</p>",
                    },
                    {
                        "id": 9002,
                        "discussion": 9002,
                        "name": "Midterm grades",
                        "userfullname": "Prof. Jan Kowalski",
                        "created": 1796120000,
                        "pinned": False,
                        "message": "<p>Grades are published.</p>",
                    },
                ]
            }
        if fn == "mod_forum_get_discussion_posts":
            return {
                "posts": [
                    {
                        "id": 9101,
                        "subject": "Lab 2 deadline extended",
                        "author": {"fullname": "Prof. Jan Kowalski"},
                        "created": 1796740000,
                        "message": "<p>No late penalty for weekend uploads.</p>",
                    },
                    {
                        "id": 9102,
                        "subject": "Re: Lab 2 deadline extended",
                        "userfullname": "Teaching Assistant",
                        "created": 1796746400,
                        "message": "<p>Office hours on Saturday.</p>",
                    },
                ]
            }
        if fn == "mod_assign_get_assignments":
            if form.get("courseids[0]") == "1":
                return {
                    "courses": [
                        {
                            "id": 1,
                            "assignments": [
                                {
                                    "id": 21,
                                    "cmid": 10122,
                                    "name": "Lab 2 — Weighted Interval Scheduling",
                                    "intro": "<p>Implement an O(n log n) solver.</p>",
                                    "duedate": 1798000000,
                                    "introattachments": [
                                        {
                                            "filename": "lab02_spec.pdf",
                                            "filepath": "/",
                                            "filesize": 245000,
                                            "fileurl": file_url("lab02_spec.pdf"),
                                        }
                                    ],
                                }
                            ],
                        }
                    ]
                }
            return {"courses": []}
        if fn == "mod_assign_get_submission_status":
            return {
                "lastattempt": {
                    "gradingstatus": "graded",
                    "submission": {
                        "status": "submitted",
                        "plugins": [
                            {
                                "fileareas": [
                                    {
                                        "files": [
                                            {
                                                "filename": "weighted_intervals.rs",
                                                "filepath": "/",
                                                "filesize": 3420,
                                                "fileurl": file_url("weighted_intervals.rs"),
                                            }
                                        ]
                                    }
                                ]
                            }
                        ],
                    },
                },
                "feedback": {"gradefordisplay": "<p>10.0 / 10.0</p>"},
            }
        return {
            "exception": "moodle_exception",
            "errorcode": "invalidfunction",
            "message": f"unsupported function {fn}",
        }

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
            self.send_json(self.moodle_api(form))
            return

        self.send_text("not found\n", 404)


if __name__ == "__main__":
    print(f"mock Moodle on {BASE} (ada / s3cret)", flush=True)
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
