# AI Mock Interview Coach — Architecture & Technical Design
*ALTA BUILDER 30 — Track B: AI/ML Product (Days 16–30)*

---

## 1. System Overview

**AI Mock Interview Coach** is an intelligent, interactive technical interview preparation platform. It simulates real-world senior engineering interviews by generating role- and level-specific technical questions, analyzing candidate responses in real time, and providing rigorous rubric-based evaluations (0–10 score, accuracy, depth, strengths, missing architectural gaps, and senior-level model answers).

```mermaid
flowchart TD
    subgraph Client["Frontend Client (Browser)"]
        UI["Modern Responsive UI\n(Role/Level Picker, Live Room, History)"]
        STT["Web Speech API\n(Voice-to-Text Input)"]
        State["Client State & Radar Visualizer"]
    end

    subgraph Server["FastAPI / Python 3 Application Server"]
        Router["REST API Router (/api/*)"]
        SessionMgr["Session & Flow Manager"]
        Guard["Input Validation & Guardrails Engine"]
        Cache["Response Cache & Rate Limiter"]
    end

    subgraph AIEngine["AI Orchestration Pipeline"]
        PromptEngine["System Prompt & Rubric Formatter"]
        GeminiClient["Gemini API Client\n(gemini-1.5-flash / gemini-2.0-flash)"]
        FallbackEngine["Deterministic Heuristic Fallback\n(Zero-key Offline Mode)"]
    end

    subgraph DataStore["Persistence Layer (SQLite3)"]
        DBSessions["Sessions Table"]
        DBQuestions["Questions & Answers Log"]
        DBEvaluations["Rubric Scores & Feedback"]
        DBUsage["Token Usage & Cost Logs"]
    end

    UI -->|1. Setup Role & Level| Router
    STT --> UI
    Router --> SessionMgr
    SessionMgr --> Guard
    Guard --> Cache
    Cache -->|Cache Miss| PromptEngine
    PromptEngine --> GeminiClient
    GeminiClient -.->|If No Key / Offline| FallbackEngine
    PromptEngine -->|Structured JSON Output| SessionMgr
    SessionMgr --> DataStore
    SessionMgr -->|Real-time Feedback| UI
    DataStore -->|Past Sessions & Stats| Router
```

---

## 2. Input, Processing, and Output Flow (Day 16 Deliverable)

### A. Input Stage
1. **User Setup**:
   - Target Role (e.g., Full-Stack, Frontend React, Backend Python/Node, System Design, DevOps).
   - Seniority Level (Junior 0–2 yrs, Mid 2–5 yrs, Senior 5+ yrs).
   - Core Topic (e.g., Concurrency & Caching, Database Indexing, Distributed Systems).
   - Session Length (3, 5, or 10 questions).
2. **Interview Answers**:
   - Typed code/text response or voice-transcribed dictation via Web Speech API.
   - Response time and character count tracking.

### B. Processing Stage (AI Pipeline)
1. **Input Sanitization & Guardrails**:
   - Checks for empty strings, off-topic prompts, or non-answers ("idk", gibberish).
   - Rate limit verification (prevents spam and runaway token costs).
2. **Dynamic Question Generation**:
   - Progressive difficulty: Warmup concept $\rightarrow$ Deep Dive Implementation $\rightarrow$ Architectural Edge Cases / Failure Modes.
   - Adapts to previous answers (if candidate aced question 1, escalate depth; if candidate struggled, test underlying foundational fundamentals).
3. **Rubric-Based Evaluation**:
   - Candidate answer is matched against expected architectural criteria.
   - Scored across 3 sub-metrics: **Technical Accuracy (0-10)**, **Depth & Nuance (0-10)**, and **Clarity of Communication (0-10)**.
   - Outputs actionable strengths, identified blind spots / missing edge cases, and a senior-level model answer.
4. **Session Synthesis**:
   - After question $N$, aggregates performance across topics.
   - Computes hiring verdict (`Strong Hire`, `Hire`, `Lean Hire`, `No Hire`) and customized topic study roadmap.

### C. Output Stage
1. Instant feedback card with animated score indicators.
2. Side-by-side comparison with the Senior Engineer model response.
3. Final session report card with interactive radar breakdown and downloadable/printable report.
4. Persistent history saved in SQLite database.

---

## 3. Database Schema (Day 23 Deliverable)

- **`sessions`**: `id`, `user_id`, `role`, `level`, `topic`, `num_questions`, `current_index`, `status`, `overall_score`, `verdict`, `created_at`, `completed_at`
- **`questions`**: `id`, `session_id`, `question_index`, `question_text`, `category`, `difficulty`, `expected_criteria_json`, `created_at`
- **`evaluations`**: `id`, `session_id`, `question_index`, `user_answer`, `score`, `accuracy_score`, `depth_score`, `comm_score`, `strengths_json`, `gaps_json`, `feedback`, `ideal_answer`, `created_at`
- **`usage_logs`**: `id`, `session_id`, `model`, `prompt_tokens`, `candidate_tokens`, `latency_ms`, `created_at`
- **`cache_entries`**: `cache_key`, `response_json`, `created_at`, `expires_at`

---

## 4. Anti-Hallucination & Cost Control Strategy (Days 26 & 27)

1. **Strict JSON Schemas**: System prompts enforce output formatted strictly as valid JSON with Pydantic-compatible constraints.
2. **Deterministic Evaluation Rubrics**: Models are instructed with explicit criteria points (must mention indexing, write lock contention, or caching invalidation) rather than subjective grading.
3. **Response Caching**: Deterministic hashing of question prompts avoids re-calling the LLM when users practice standard benchmark tracks.
4. **Offline Fallback Engine**: If the LLM API quota is exceeded or no key is configured, a high-fidelity built-in evaluation engine takes over, ensuring unbroken learning flow.
