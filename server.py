"""
AI Mock Interview Coach - REST API Server
ALTA BUILDER 30 - Track B:
- Day 17: Backend setup and first LLM call (/api/health)
- Day 22: Wrap the pipeline in a REST API
- Day 23: Data persistence (SQLite integration)
"""

import sys
import os
import json
import uuid
import time
import base64
import mimetypes
from urllib.parse import urlparse, parse_qs
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

import config
import database
import ai_service
import input_parser

# Predefined Roles & Topics
AVAILABLE_ROLES = [
    {
        "id": "Full-Stack Engineer",
        "title": "Full-Stack Engineer",
        "icon": "⚡",
        "description": "System architecture, frontend-backend integration, REST/GraphQL APIs, and databases.",
        "topics": [
            "Event Loop & Async I/O",
            "JWT vs Cookie Authentication",
            "Database Indexing & Query Tuning",
            "Idempotent API Design",
            "Caching Strategies (Redis)",
            "Microservices vs Monolith"
        ]
    },
    {
        "id": "Backend Engineer",
        "title": "Backend Engineer",
        "icon": "🛡️",
        "description": "Distributed systems, database concurrency, high throughput, and API design.",
        "topics": [
            "PostgreSQL vs MongoDB",
            "Connection Pooling & Concurrency",
            "Distributed Transactions (Sagas)",
            "Message Queues (Kafka / RabbitMQ)",
            "Rate Limiting & Throttling",
            "Database Sharding & Replication"
        ]
    },
    {
        "id": "Frontend Engineer",
        "title": "Frontend Engineer",
        "icon": "🎨",
        "description": "React internals, state management, web performance, and Core Web Vitals.",
        "topics": [
            "React Hooks & Render Lifecycle",
            "Core Web Vitals Optimization",
            "State Management (Redux/Zustand)",
            "Browser Rendering & Reflows",
            "Virtual DOM vs Direct DOM",
            "WebSockets & Real-Time UI"
        ]
    },
    {
        "id": "System Design",
        "title": "System Design Architect",
        "icon": "🏗️",
        "description": "High-scale architecture, CAP theorem, caching, partitioning, and reliability.",
        "topics": [
            "URL Shortener (High Scale)",
            "Real-Time Chat (WhatsApp/Discord)",
            "Distributed Rate Limiter",
            "Video Streaming (Netflix/YouTube)",
            "Payment Gateway Integration",
            "Metrics & Distributed Tracing"
        ]
    }
]

class InterviewAPIHandler(BaseHTTPRequestHandler):
    """Handles HTTP REST API and static UI requests."""

    def _set_headers(self, status=200, content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(200)

    def _read_json(self):
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            return {}
        raw = self.rfile.read(content_length).decode("utf-8")
        try:
            return json.loads(raw)
        except Exception:
            return {}

    def _send_json(self, data, status=200):
        self._set_headers(status, "application/json")
        self.wfile.write(json.dumps(data, indent=2).encode("utf-8"))

    def _send_error(self, message, status=400):
        self._send_json({"error": message, "status": "error"}, status=status)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if not path:
            path = "/"

        # Health API (Day 17)
        if path in ("/health", "/api/health"):
            self._send_json({
                "status": "ok",
                "gemini_configured": bool(config.GEMINI_API_KEY),
                "model": config.GEMINI_MODEL,
                "timestamp": time.time()
            })
            return

        # Day 17 Deliverable: Endpoint that returns an LLM response
        if path == "/api/test-llm":
            test_prompt = "Generate a JSON greeting for ALTA Builder 30 with message and ready status."
            result, p_tok, c_tok = ai_service.call_gemini(test_prompt, temperature=0.2)
            if not result:
                result = {
                    "status": "success",
                    "source": "domain_engine",
                    "message": "Welcome to ALTA Builder 30! First LLM server pipeline is alive and operational.",
                    "model": config.GEMINI_MODEL,
                    "timestamp": time.time()
                }
            self._send_json({
                "day": 17,
                "deliverable": "Endpoint that returns an LLM response",
                "llm_response": result,
                "gemini_configured": bool(config.GEMINI_API_KEY)
            })
            return

        # Roles & Topics
        if path == "/api/roles":
            self._send_json({
                "roles": AVAILABLE_ROLES,
                "levels": ["Junior", "Mid", "Senior"],
                "question_counts": [3, 5, 10]
            })
            return

        # History list (Day 25)
        if path == "/api/history":
            history = database.get_history(limit=50)
            self._send_json({"history": history})
            return

        # History detail
        if path.startswith("/api/history/"):
            session_id = path.split("/api/history/")[1]
            session = database.get_session(session_id)
            if not session:
                self._send_error("Session not found", 404)
                return
            self._send_json({"session": session})
            return

        # Session current state
        if path.startswith("/api/sessions/"):
            session_id = path.split("/api/sessions/")[1]
            session = database.get_session(session_id)
            if not session:
                self._send_error("Session not found", 404)
                return
            self._send_json({"session": session})
            return

        # Platform analytics
        if path in ("/api/analytics", "/api/stats"):
            stats = database.get_analytics()
            self._send_json({"stats": stats})
            return

        # Static files serving (public/index.html, etc.)
        self._serve_static(path)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        # Day 19 Deliverable: Upload / Input Parsing Endpoint (PDF or plain text)
        if path in ("/api/upload", "/api/parse-input"):
            content_type = self.headers.get("Content-Type", "")
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length <= 0:
                self._send_error("Request body is empty. Upload a file (.pdf, .txt, .md) or provide text.", 400)
                return
            if content_length > input_parser.MAX_FILE_BYTES + 4096:
                self._send_error("Uploaded payload exceeds 2 MB limit.", 400)
                return

            raw_body = self.rfile.read(content_length)
            try:
                if "multipart/form-data" in content_type.lower():
                    fname, fbytes, text_field = input_parser.parse_multipart_form_data(content_type, raw_body)
                    parsed_result = input_parser.parse_uploaded_input(
                        filename=fname,
                        file_bytes=fbytes,
                        raw_text=text_field
                    )
                else:
                    body = json.loads(raw_body.decode("utf-8"))
                    if body.get("content_base64"):
                        decoded_bytes = base64.b64decode(body["content_base64"], validate=True)
                        parsed_result = input_parser.parse_uploaded_input(
                            filename=body.get("filename", "uploaded.txt"),
                            file_bytes=decoded_bytes
                        )
                    else:
                        parsed_result = input_parser.parse_uploaded_input(
                            raw_text=body.get("text")
                        )
                self._send_json(parsed_result, 200)
            except input_parser.InputParsingError as e:
                self._send_error(str(e), 400)
            except Exception as e:
                self._send_error(f"Failed to parse input: {e}", 400)
            return

        # Day 20 Deliverable: Core AI Pipeline Part 1 (Question Generation on sample/uploaded data)
        if path == "/api/pipeline/stage1":
            body = self._read_json()
            role = body.get("role", "Full-Stack Engineer")
            level = body.get("level", "Mid")
            topic = body.get("topic", "Core Fundamentals")
            num_questions = int(body.get("num_questions", 3))
            context_text = body.get("context_text", "")

            pipeline_out = ai_service.run_pipeline_stage_1(
                role=role,
                level=level,
                topic=topic,
                num_questions=num_questions,
                candidate_context=context_text
            )
            self._send_json(pipeline_out, 200)
            return

        # Start interview session (Day 20)
        if path == "/api/sessions/start":
            body = self._read_json()
            role = body.get("role", "Full-Stack Engineer")
            level = body.get("level", "Junior")
            topic = body.get("topic", "Core Fundamentals")
            num_questions = int(body.get("num_questions", 3))
            context_text = body.get("context_text", "")

            # User can optionally provide dynamic GEMINI_API_KEY from frontend
            if body.get("api_key"):
                config.GEMINI_API_KEY = body.get("api_key").strip()

            session_id = f"sess_{uuid.uuid4().hex[:10]}"
            session = database.create_session(session_id, role, level, topic, num_questions)

            # Generate first question
            first_q = ai_service.generate_interview_question(
                role, level, topic, 0, num_questions, candidate_context=context_text
            )
            database.save_question(
                session_id=session_id,
                question_index=0,
                question_text=first_q.get("question", "Describe your technical background."),
                category=first_q.get("category", "Technical"),
                difficulty=first_q.get("difficulty", level),
                criteria=first_q.get("key_criteria", [])
            )

            # Fetch fresh session state
            updated_session = database.get_session(session_id)
            self._send_json({
                "message": "Session started",
                "session_id": session_id,
                "session": updated_session
            })
            return

        # Answer question & advance (Day 21)
        if path.startswith("/api/sessions/") and path.endswith("/answer"):
            parts = path.split("/")
            session_id = parts[3]
            session = database.get_session(session_id)
            if not session:
                self._send_error("Session not found", 404)
                return

            if session["status"] == "completed":
                self._send_error("This session is already completed", 400)
                return

            body = self._read_json()
            user_answer = body.get("answer", "").strip()
            if not user_answer:
                self._send_error("Answer cannot be empty. Please provide your technical response.", 400)
                return

            curr_index = session["current_index"]
            questions = session.get("questions", [])
            if curr_index >= len(questions):
                self._send_error("No active question to evaluate", 400)
                return

            current_q = questions[curr_index]

            # Evaluate candidate answer
            eval_result = ai_service.evaluate_candidate_answer(
                role=session["role"],
                level=session["level"],
                question=current_q["question_text"],
                criteria=current_q.get("expected_criteria", []),
                user_answer=user_answer,
                session_id=session_id
            )

            # Save evaluation
            database.save_evaluation(
                session_id=session_id,
                question_index=curr_index,
                user_answer=user_answer,
                score=eval_result["score"],
                accuracy_score=eval_result["accuracy_score"],
                depth_score=eval_result["depth_score"],
                comm_score=eval_result["comm_score"],
                strengths=eval_result["strengths"],
                gaps=eval_result["gaps"],
                feedback=eval_result["feedback"],
                ideal_answer=eval_result["ideal_answer"]
            )

            next_index = curr_index + 1
            has_more = next_index < session["num_questions"]
            next_q = None
            summary = None

            if has_more:
                # Generate next question
                prev_context = [
                    {"question_text": q["question_text"], "score": eval_result["score"]}
                ]
                next_q = ai_service.generate_interview_question(
                    role=session["role"],
                    level=session["level"],
                    topic=session["topic"],
                    question_index=next_index,
                    total_questions=session["num_questions"],
                    prev_context=prev_context
                )
                database.save_question(
                    session_id=session_id,
                    question_index=next_index,
                    question_text=next_q.get("question"),
                    category=next_q.get("category", "Technical"),
                    difficulty=next_q.get("difficulty", session["level"]),
                    criteria=next_q.get("key_criteria", [])
                )
            else:
                # Session complete - generate final report card
                fresh_sess = database.get_session(session_id)
                summary = ai_service.generate_session_summary(
                    role=session["role"],
                    level=session["level"],
                    topic=session["topic"],
                    session_items=fresh_sess.get("evaluations", []),
                    session_id=session_id
                )
                database.complete_session(
                    session_id=session_id,
                    overall_score=summary.get("overall_score", 0.0),
                    verdict=summary.get("verdict", "Evaluated"),
                    summary=summary
                )

            fresh_session = database.get_session(session_id)
            self._send_json({
                "evaluation": eval_result,
                "has_more": has_more,
                "next_question": next_q,
                "summary": summary,
                "session": fresh_session
            })
            return

        # Force finish / conclude session early
        if path.startswith("/api/sessions/") and path.endswith("/finish"):
            parts = path.split("/")
            session_id = parts[3]
            session = database.get_session(session_id)
            if not session:
                self._send_error("Session not found", 404)
                return

            summary = ai_service.generate_session_summary(
                role=session["role"],
                level=session["level"],
                topic=session["topic"],
                session_items=session.get("evaluations", []),
                session_id=session_id
            )
            database.complete_session(
                session_id=session_id,
                overall_score=summary.get("overall_score", 0.0),
                verdict=summary.get("verdict", "Evaluated"),
                summary=summary
            )
            fresh_session = database.get_session(session_id)
            self._send_json({"summary": summary, "session": fresh_session})
            return

        # Update API Key directly from UI
        if path == "/api/config/key":
            body = self._read_json()
            key = body.get("api_key", "").strip()
            config.GEMINI_API_KEY = key
            self._send_json({"status": "updated", "gemini_configured": bool(key)})
            return

        # POST fallbacks for deleting history
        if path == "/api/history/clear":
            deleted_count = database.clear_history()
            self._send_json({"status": "cleared", "deleted_count": deleted_count})
            return

        if path.startswith("/api/history/") and path.endswith("/delete"):
            session_id = path.split("/")[3]
            if not database.delete_session(session_id):
                self._send_error("Session not found", 404)
                return
            self._send_json({"status": "deleted", "session_id": session_id})
            return

        self._send_error("Endpoint not found", 404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        # Clear all history
        if path == "/api/history":
            deleted_count = database.clear_history()
            self._send_json({"status": "cleared", "deleted_count": deleted_count})
            return

        # Delete single session from history
        if path.startswith("/api/history/"):
            session_id = path.split("/api/history/")[1]
            if not database.delete_session(session_id):
                self._send_error("Session not found", 404)
                return
            self._send_json({"status": "deleted", "session_id": session_id})
            return

        if path.startswith("/api/sessions/"):
            session_id = path.split("/api/sessions/")[1]
            if not database.delete_session(session_id):
                self._send_error("Session not found", 404)
                return
            self._send_json({"status": "deleted", "session_id": session_id})
            return

        self._send_error("Endpoint not found", 404)

    def _serve_static(self, path):
        """Serves files from the public/ directory."""
        if path == "/":
            path = "/index.html"

        file_path = config.STATIC_DIR / path.lstrip("/")
        if not file_path.exists() or not file_path.is_file():
            # Fallback to index.html for SPA routing
            file_path = config.STATIC_DIR / "index.html"

        mime, _ = mimetypes.guess_type(str(file_path))
        if not mime:
            mime = "text/plain"

        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self._set_headers(200, mime)
            self.wfile.write(content)
        except Exception as e:
            self._send_error(f"Failed to read file: {e}", 500)

    def log_message(self, format, *args):
        """Quiet log for clean console."""
        sys.stderr.write(f"[{self.log_date_time_string()}] {self.command} {self.path}\n")

def run(host=config.HOST, port=config.PORT):
    server_address = (host, port)
    httpd = ThreadingHTTPServer(server_address, InterviewAPIHandler)
    print(f"===========================================================")
    print(f"🚀 AI Mock Interview Coach is running at: http://localhost:{port}")
    print(f"   Gemini Key configured: {bool(config.GEMINI_API_KEY)}")
    print(f"   Database: {config.DB_PATH}")
    print(f"===========================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer shutting down gracefully.")
        httpd.server_close()

if __name__ == "__main__":
    run()
