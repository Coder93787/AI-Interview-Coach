"""
AI Mock Interview Coach - AI Service & Pipeline
ALTA BUILDER 30 - Track B:
- Day 17: Backend setup and first LLM call
- Day 19: Input handling and parsing
- Day 20: Core AI pipeline, part 1 (Question generation)
- Day 21: Core AI pipeline, part 2 (Rubric evaluation & summary)
- Day 26: Guardrails & anti-hallucination
- Day 27: Caching, usage logging & cost control
"""

import os
import json
import re
import time
import hashlib
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional, Tuple

import config
import database
import prompts

# Clean JSON string helper
def clean_json_text(text: str) -> str:
    """Strips markdown code blocks and trims whitespace."""
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()

# Gemini REST Client
def call_gemini(prompt: str, system_prompt: str = prompts.SYSTEM_INTERVIEWER_PROMPT, temperature: float = 0.3) -> Tuple[Optional[Dict[str, Any]], int, int]:
    """
    Executes a direct REST API call to Google Gemini.
    Returns (parsed_json_dict, prompt_tokens, candidate_tokens).
    """
    api_key = config.GEMINI_API_KEY
    if not api_key:
        return None, 0, 0

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent?key={api_key}"

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json"
        }
    }

    if system_prompt:
        payload["systemInstruction"] = {
            "parts": [{"text": system_prompt}]
        }

    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data_bytes,
        headers={"Content-Type": "application/json"}
    )

    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30.0) as resp:
            resp_body = resp.read().decode("utf-8")
            latency = int((time.time() - t0) * 1000)
            data = json.loads(resp_body)

            candidates = data.get("candidates", [])
            if not candidates:
                return None, 0, 0

            text_content = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "{}")
            cleaned = clean_json_text(text_content)
            parsed = json.loads(cleaned)

            usage = data.get("usageMetadata", {})
            p_tokens = usage.get("promptTokenCount", len(prompt) // 4)
            c_tokens = usage.get("candidatesTokenCount", len(text_content) // 4)

            return parsed, p_tokens, c_tokens
    except Exception as e:
        print(f"[Gemini API Error] {e}")
        return None, 0, 0


# Built-in Domain Knowledge Base & Fallback Engine
# Provides deep, realistic technical questions and rubric grading if GEMINI_API_KEY is not set.
CURATED_QUESTIONS = {
    "Full-Stack Engineer": {
        "Junior": [
            {
                "question": "Explain how the browser's Event Loop works with the Call Stack, Web APIs, Microtask Queue (Promises), and Macrotask Queue (setTimeout). What is the exact execution order when both a resolved Promise and a setTimeout(0) are scheduled?",
                "category": "Core Fundamentals",
                "difficulty": "Junior",
                "key_criteria": [
                    "Call Stack executes synchronous code first",
                    "Microtask queue (Promise callbacks, queueMicrotask) has higher priority and drains completely before macrotasks",
                    "Macrotask queue (setTimeout, setInterval, I/O) executes one task per tick",
                    "Correct order: synchronous code -> all microtasks -> render phase -> one macrotask"
                ],
                "ideal_answer": "In JavaScript's single-threaded runtime, the Call Stack handles synchronous execution. When asynchronous operations like `setTimeout` or `fetch` run, they are offloaded to Web APIs. Upon completion, their callbacks enter specific queues: Microtasks (Promises, `queueMicrotask`, MutationObserver) and Macrotasks (`setTimeout`, `setInterval`, I/O events). The Event Loop constantly monitors if the Call Stack is empty. Once empty, it first drains the ENTIRE Microtask queue to zero. Only then does the browser check for screen repaints, and finally dequeues a single Macrotask. Therefore, a resolved `Promise.then()` will always execute before `setTimeout(fn, 0)`."
            },
            {
                "question": "In a modern RESTful web service, explain how you would design authentication using JWTs vs Server-Side Sessions with HttpOnly cookies. What are the security tradeoffs regarding XSS, CSRF, and token revocation?",
                "category": "Security & Architecture",
                "difficulty": "Junior",
                "key_criteria": [
                    "Storage location: HttpOnly, Secure, SameSite cookies prevent JavaScript XSS access",
                    "JWT statelessness vs inability to instantly revoke without a blacklist/Redis cache",
                    "Session storage overhead on database vs JWT header size on each HTTP request",
                    "CSRF vulnerability with cookies and how CSRF tokens or SameSite=Lax/Strict mitigate it"
                ],
                "ideal_answer": "Server-side sessions store session identifiers in a memory store (e.g. Redis) and transmit an opaque ID via an HttpOnly cookie. JWTs encode user identity and claims cryptographically inside a stateless token. Security tradeoffs: 1) Storing JWTs in localStorage exposes them to XSS attacks, allowing full credential theft. Storing tokens in HttpOnly cookies protects against XSS but requires CSRF protection (SameSite attribute or double-submit cookie). 2) Immediate revocation: Sessions can be revoked instantly by deleting the key from Redis, whereas a stateless JWT remains valid until expiration unless a centralized token revocation blocklist is maintained, which negates pure statelessness. Best practice is short-lived access JWTs (15 min) paired with rotatable refresh tokens stored in HttpOnly cookies."
            },
            {
                "question": "How do database indexes (specifically B-Trees) speed up read queries in PostgreSQL or MySQL, and what is the exact performance penalty they impose on INSERT, UPDATE, and DELETE operations?",
                "category": "Database Internals",
                "difficulty": "Junior",
                "key_criteria": [
                    "B-Tree logarithmic search time O(log N) vs full table scan O(N)",
                    "Clustered vs secondary index difference",
                    "Write amplification: index nodes must be updated, balanced, or split on write",
                    "Disk storage overhead for index trees"
                ],
                "ideal_answer": "B-Tree indexes organize sorted pointer references in a balanced tree structure where every leaf node is equidistant from the root. Searching takes O(log N) operations instead of scanning all N table pages. However, every INSERT requires traversing the B-tree to find the appropriate leaf node, writing the new key pointer, and potentially triggering page splits when a node exceeds disk page capacity. UPDATE operations on indexed columns require modifying both the data row and re-balancing the index tree, and DELETEs leave tombstones requiring vacuuming. Over-indexing creates severe write amplification and consumes significant RAM (buffer cache)."
            }
        ],
        "Senior": [
            {
                "question": "Design an idempotent distributed payment processing endpoint that must handle high concurrency, intermittent payment gateway network timeouts, and duplicate client retries without double-charging the user. Detail your database transactions, locks, and state machine.",
                "category": "Distributed Systems",
                "difficulty": "Senior",
                "key_criteria": [
                    "Unique Idempotency-Key generated by client and stored with a unique database constraint",
                    "Strict finite state machine (e.g. INITIATED -> PROCESSING -> SUCCESS / FAILED)",
                    "Handling timeouts via background reconciliation worker or webhook rather than synchronous retry",
                    "Atomic row-level locking (SELECT ... FOR UPDATE) or optimistic concurrency token"
                ],
                "ideal_answer": "To guarantee exactly-once payment processing: 1) The client sends an `Idempotency-Key` header with every request. 2) The server starts a database transaction and attempts an atomic INSERT into an `idempotency_records` table with a UNIQUE constraint on `(user_id, idempotency_key)`. If a conflict occurs, return the cached result if status is terminal, or 409 Conflict if still processing. 3) The payment record is placed into an `INITIATED` state. 4) The gateway is called with a gateway-level idempotency key. If the gateway times out, the server does NOT re-charge; instead, the transaction state transitions to `GATEWAY_PENDING`. 5) Final state resolution is driven asynchronously by verified webhook events with cryptographic HMAC validation and a scheduled reconciliation worker polling the gateway's status API. 6) Database balances are debited using optimistic locking or `SELECT ... FOR UPDATE` row locks to prevent race conditions."
            },
            {
                "question": "In a microservices architecture, how do you manage distributed transactions across three independent services (Order, Inventory, and Payment) without relying on 2-Phase Commit (2PC)? Contrast Choreography vs Orchestration Sagas.",
                "category": "System Design",
                "difficulty": "Senior",
                "key_criteria": [
                    "Saga pattern with compensating transactions (undo actions)",
                    "Choreography (event-driven, Kafka/RabbitMQ) vs Orchestration (centralized state machine, Temporal/Step Functions)",
                    "Handling dual-write problems using Outbox Pattern and Change Data Capture (Debezium)",
                    "Tradeoffs of eventual consistency vs ACID atomicity"
                ],
                "ideal_answer": "Two-phase commit (2PC) introduces synchronous blocking and single points of failure across microservices. Instead, we employ the Saga Pattern—a sequence of local ACID transactions where each service updates its own database and triggers the next step via events. If a step fails, compensating transactions are executed in reverse to reconcile state. In Choreography, services communicate through event brokers (e.g. Kafka); it is lightweight with no central orchestrator, but can become difficult to trace as business complexity grows. In Orchestration, a dedicated orchestrator service coordinates workflow execution, making state, timeouts, and error recovery explicit. To avoid inconsistent dual-writes between the local DB and the message broker, we implement the Transactional Outbox Pattern with Change Data Capture."
            },
            {
                "question": "How do you detect, mitigate, and architect against Cache Stampede (Thundering Herd) and Cache Penetration in a system serving 100,000 read requests per second backed by Redis and PostgreSQL?",
                "category": "Caching & High Scale",
                "difficulty": "Senior",
                "key_criteria": [
                    "Cache Stampede: Simultaneous cache miss when hot key expires, overwhelming the DB",
                    "Mitigation: Distributed lock (Redlock/mutex) so only 1 worker queries DB while others wait",
                    "Probabilistic early expiration (XFetch algorithm) or background refresh",
                    "Cache Penetration: Requests for non-existent keys bypass cache to DB; mitigated using Bloom Filters or caching null values"
                ],
                "ideal_answer": "A Cache Stampede occurs when a high-traffic key expires, causing thousands of concurrent requests to experience a cache miss simultaneously and hammer the primary database. To eliminate this: 1) Mutex / Distributed Locking: The first thread encountering a cache miss acquires a Redis lock with a short TTL, computes the result from Postgres, and updates Redis, while concurrent threads sleep briefly and re-read the cache. 2) Probabilistic Early Expiration (XFetch): Workers compute a delta based on read latency and randomly trigger an asynchronous background cache refresh before the key officially expires. 3) Cache Penetration (queries for non-existent IDs hitting the DB directly) is prevented using a Bloom Filter at the API layer to rapidly reject invalid IDs in O(1) time without touching storage, or by caching null/empty values with a short TTL."
            }
        ]
    },
    "Backend Engineer": {
        "Junior": [
            {
                "question": "Compare relational databases (PostgreSQL) and document NoSQL databases (MongoDB). When should you strictly choose PostgreSQL over MongoDB for a business application?",
                "category": "Databases",
                "difficulty": "Junior",
                "key_criteria": [
                    "Relational structure, strict schemas, foreign key constraints vs flexible schema-less JSON documents",
                    "ACID multi-table transactions vs document atomicity",
                    "Joins and normalized data efficiency vs denormalized embedding",
                    "Clear scenarios: Financial transactions, ledgering, complex relational models require PostgreSQL"
                ],
                "ideal_answer": "PostgreSQL enforces strict relational schemas, foreign key constraints, and full multi-table ACID guarantees, making data consistency non-negotiable. MongoDB stores semi-structured BSON documents, excelling when access patterns are document-centric and schemas evolve unpredictably. You should strictly choose PostgreSQL when dealing with financial transactions, inventory ledgers, or business workflows where data integrity, foreign key cascades, and complex joins across multiple entities are required. Even when semi-structured JSON is needed, modern PostgreSQL provides native JSONB with GIN indexing, often providing the best of both worlds."
            },
            {
                "question": "Explain the difference between synchronous blocking I/O and asynchronous event-driven I/O in Python (FastAPI/asyncio) or Node.js. What happens under the hood when a thread encounters an I/O wait?",
                "category": "Concurrency & I/O",
                "difficulty": "Junior",
                "key_criteria": [
                    "Blocking I/O suspends the operating system thread until the socket/disk returns",
                    "Asynchronous non-blocking I/O uses OS multiplexing (epoll/kqueue) to notify the event loop",
                    "Single event loop thread can handle thousands of concurrent idle connections",
                    "CPU-bound tasks block the event loop and must be offloaded to worker pools"
                ],
                "ideal_answer": "In synchronous blocking I/O (like standard Flask or Django with WSGI), when a thread makes a network call or database query, the OS places that thread into a wait state; it consumes memory (stack space) while idling. In contrast, asynchronous frameworks (Node.js, FastAPI with `asyncio`) use non-blocking sockets registered with OS event notification primitives (`epoll` on Linux, `kqueue` on macOS). When an I/O call is initiated, the runtime yields execution back to the Event Loop, allowing it to process other requests. When data arrives, the OS triggers an event that wakes up the coroutine callback. A single thread can thus service tens of thousands of concurrent I/O-bound connections."
            }
        ],
        "Senior": [
            {
                "question": "You have a high-write relational database experiencing connection pool exhaustion during traffic spikes. Detail your systematic diagnostic process and architectural remediations across pooling, read/write splitting, queueing, and connection lifecycles.",
                "category": "System Architecture & Performance",
                "difficulty": "Senior",
                "key_criteria": [
                    "Diagnosing: slow query logs, transaction holding duration, idle-in-transaction connections",
                    "Connection pooling middleware: PgBouncer / ProxySQL in transaction pooling mode",
                    "Decoupling writes with an asynchronous buffer/queue (Kafka/SQS) and batch writers",
                    "Read/write separation via replicas and read-only connection pools"
                ],
                "ideal_answer": "Diagnostic steps: 1) Query `pg_stat_activity` to inspect connection states (`idle in transaction`, active locks, long-running queries holding locks). 2) Measure transaction hold times: often applications hold database connections open while performing third-party HTTP requests. Remediations: 1) Deploy a dedicated connection pooler like PgBouncer in `transaction` mode rather than `session` mode, allowing thousands of application threads to multiplex over a small set of physical database connections. 2) Strict transaction scoping: never hold a DB transaction during network calls. 3) Implement Read/Write splitting with read replicas for GET requests. 4) For write-heavy bursts, introduce an asynchronous queue (Kafka/RabbitMQ) with backpressure to ingest writes instantly and batch-insert into the DB safely within connection capacity."
            }
        ]
    },
    "Frontend Engineer": {
        "Junior": [
            {
                "question": "In React, explain the difference between `useEffect`, `useCallback`, and `useMemo`. When does overusing `useMemo` actually hurt performance rather than help it?",
                "category": "React Internals",
                "difficulty": "Junior",
                "key_criteria": [
                    "`useEffect` handles side effects after DOM mutation and paint",
                    "`useMemo` caches the calculated result of an expensive function between renders",
                    "`useCallback` caches the reference of a callback function to prevent unnecessary child re-renders",
                    "Overhead of `useMemo`: memory allocation for cache tuples and dependency comparison on every render"
                ],
                "ideal_answer": "`useEffect` schedules side-effects (data fetching, DOM subscriptions) after the component renders and the screen is painted. `useMemo` memoizes the return value of an expensive computational function between renders based on a dependency array. `useCallback` memoizes a function definition reference, preventing child components wrapped in `React.memo` from re-rendering due to new function instances. Overusing `useMemo` on cheap operations (like filtering a 10-item array) actually degrades performance because React must allocate memory for the dependencies and perform shallow equality comparisons on every render cycle, which costs more CPU time than simply recalculating the trivial value."
            }
        ],
        "Senior": [
            {
                "question": "Detail how you would architect a large-scale Frontend application for optimal Core Web Vitals (LCP, INP, CLS). Cover code-splitting, asset prioritization, font optimization, and main thread budget management.",
                "category": "Frontend Performance",
                "difficulty": "Senior",
                "key_criteria": [
                    "LCP optimization: preloading critical hero images, server-side rendering (SSR), critical CSS inlining",
                    "INP (Interaction to Next Paint): breaking long tasks (>50ms) using `scheduler.yield()` or Web Workers",
                    "CLS prevention: reserving explicit width/height dimensions for images and ads, font-display: optional or swap with metric matching",
                    "Route and component level dynamic imports (`React.lazy` / Suspense)"
                ],
                "ideal_answer": "Optimizing Core Web Vitals requires a holistic rendering pipeline: 1) LCP (Largest Contentful Paint): Ensure the LCP element (e.g. hero banner or title) is discovered in the initial HTML using SSR or static generation. Preload critical images (`<link rel='preload' as='image'>`) with `fetchpriority='high'`, self-host fonts with `font-display: swap`, and inline critical CSS. 2) INP (Interaction to Next Paint): Keep the main thread unblocked. Audit JavaScript bundles, code-split routes with dynamic imports, offload heavy computations to Web Workers, and use `scheduler.yield()` or `requestIdleCallback` to chunk tasks exceeding 50ms so user inputs respond within 200ms. 3) CLS (Cumulative Layout Shift): Always specify explicit `width`, `height`, or `aspect-ratio` on images, iframes, and dynamic banners. Prevent layout jumps from web fonts by using size-adjust and metric overrides."
            }
        ]
    },
    "System Design": {
        "Senior": [
            {
                "question": "Design a globally distributed URL Shortener (like Bitly) serving 10 billion clicks per month and 100 million new URLs per month. Cover key generation (hash vs base62 counter), database schema, caching strategy, and analytics aggregation.",
                "category": "System Design",
                "difficulty": "Senior",
                "key_criteria": [
                    "Capacity estimation: 100M writes/mo (~40 writes/sec), 10B reads/mo (~3800 reads/sec, 100:1 read-to-write ratio)",
                    "Key generation: Base62 encoding over a distributed counter (Snowflake/ZooKeeper token ranges) vs MD5/SHA256 with collision detection",
                    "Storage: NoSQL key-value (DynamoDB/Cassandra) or PostgreSQL with B-tree index on short_code",
                    "Caching: Redis cluster caching top 20% URLs (80/20 rule), reducing DB load by 80%",
                    "Analytics: Asynchronous event ingestion via Kafka into ClickHouse or Apache Druid"
                ],
                "ideal_answer": "Architecture for high-scale URL Shortener: 1) Capacity: 100M writes/mo is ~40 QPS; 10B reads/mo is ~3,800 QPS (peaks of 20,000 QPS). 100:1 read-heavy ratio calls for aggressive caching. 2) Key Generation: A 7-character Base62 string (a-z, A-Z, 0-9) provides 62^7 = 3.5 trillion unique URLs. We use a centralized Key Generation Service (KGS) or ZooKeeper pre-allocating ID ranges to workers, encoding IDs into Base62 to guarantee zero collisions with O(1) latency. 3) Storage & Caching: Store mappings `(short_code PK, original_url, user_id, created_at)` in a distributed key-value store (DynamoDB or Cassandra) with partition key `short_code`. Deploy a Redis cluster with LRU eviction storing the top 20% hot URLs, absorbing >85% of traffic. 4) Redirection: Return HTTP 302 Found (to track click analytics) or 301 Moved Permanently (for browser caching). 5) Analytics: For click counters, emit lightweight events to Apache Kafka; stream consumers batch-write aggregates into ClickHouse or PostgreSQL hourly to avoid locking read paths."
            }
        ]
    }
}

def get_fallback_question(role: str, level: str, topic: str, question_index: int) -> Dict[str, Any]:
    """Retrieves or builds a high-quality domain question from the built-in catalog."""
    role_group = CURATED_QUESTIONS.get(role)
    if not role_group:
        # Default to Full-Stack if role is custom
        role_group = CURATED_QUESTIONS["Full-Stack Engineer"]

    level_questions = role_group.get(level) or role_group.get("Junior") or list(role_group.values())[0]
    idx = question_index % len(level_questions)
    item = level_questions[idx]
    return {
        "question": item["question"],
        "category": item.get("category", "Technical"),
        "difficulty": level,
        "key_criteria": item.get("key_criteria", [])
    }

def evaluate_with_fallback_rubric(role: str, level: str, question: str, criteria: List[str], user_answer: str) -> Dict[str, Any]:
    """Deterministic, intelligent heuristic evaluation engine when API key is unavailable."""
    clean_ans = user_answer.strip()
    words = clean_ans.split()
    word_count = len(words)
    lower_ans = clean_ans.lower()

    # Guardrails: Evasive or empty answers
    evasive_phrases = ["i don't know", "idk", "no idea", "pass", "skip", "not sure", "help", "asdf"]
    if word_count < 5 or any(lower_ans == phrase for phrase in evasive_phrases):
        return {
            "score": 1.5,
            "accuracy_score": 1.0,
            "depth_score": 1.0,
            "comm_score": 2.5,
            "strengths": [],
            "gaps": ["No substantive technical answer provided", "Missed core foundational concepts"],
            "feedback": "You did not attempt to address the question. In an actual technical interview, never give up silently—talk through your assumptions, state what you know, and ask clarifying questions.",
            "ideal_answer": "Refer to the model answer to review the essential concepts, tradeoffs, and architectural patterns."
        }

    # Match criteria keywords
    matched_criteria = []
    unmatched_criteria = []
    for crit in criteria:
        # Extract meaningful terms (length >= 4)
        terms = [t.lower() for t in re.findall(r'\b[A-Za-z]{4,}\b', crit)]
        matches = [t for t in terms if t in lower_ans]
        if len(matches) >= 2 or (len(terms) < 3 and len(matches) >= 1):
            matched_criteria.append(crit)
        else:
            unmatched_criteria.append(crit)

    # Heuristic scoring
    coverage_ratio = len(matched_criteria) / max(len(criteria), 1)
    base_acc = round(4.0 + (coverage_ratio * 5.0), 1)
    base_depth = round(min(10.0, 3.5 + (word_count / 40.0) + (coverage_ratio * 3.5)), 1)
    base_comm = round(min(9.5, 5.0 + (min(word_count, 150) / 30.0)), 1)

    overall = round((0.45 * base_acc) + (0.35 * base_depth) + (0.20 * base_comm), 1)
    overall = min(10.0, max(2.0, overall))

    strengths = []
    if matched_criteria:
        for c in matched_criteria[:3]:
            strengths.append(f"Addressed: {c}")
    else:
        strengths.append("Provided a coherent initial baseline explanation")

    gaps = []
    if unmatched_criteria:
        for c in unmatched_criteria[:3]:
            gaps.append(f"Missing consideration: {c}")
    else:
        gaps.append("Could deepen discussion on production monitoring and edge-case failure modes")

    feedback = f"Good foundational explanation covering {len(matched_criteria)} of {len(criteria)} target areas. To elevate to Staff level, strengthen concrete production tradeoffs and failure mitigations."

    return {
        "score": overall,
        "accuracy_score": base_acc,
        "depth_score": base_depth,
        "comm_score": base_comm,
        "strengths": strengths,
        "gaps": gaps,
        "feedback": feedback,
        "ideal_answer": "A production-grade answer clearly highlights latency tradeoffs, concurrency locks, data consistency guarantees, and failure recovery protocols."
    }


# High-Level Orchestration API

def generate_interview_question(
    role: str,
    level: str,
    topic: str,
    question_index: int,
    total_questions: int,
    prev_context: list = None,
    candidate_context: str = None
) -> Dict[str, Any]:
    """Generates the next interview question using Gemini API with fallback."""
    ctx_hash = hashlib.md5((candidate_context or "").encode("utf-8")).hexdigest()[:8]
    cache_key = hashlib.md5(f"q:{role}:{level}:{topic}:{question_index}:{ctx_hash}".encode("utf-8")).hexdigest()
    cached = database.get_cache(cache_key)
    if cached:
        try:
            return json.loads(cached)
        except Exception:
            pass

    prompt = prompts.build_question_prompt(
        role, level, topic, question_index, total_questions, prev_context, candidate_context
    )
    result, p_tok, c_tok = call_gemini(prompt, temperature=0.4)

    if result and "question" in result:
        database.log_usage(None, "generate_question", config.GEMINI_MODEL, p_tok, c_tok, 0)
        database.set_cache(cache_key, json.dumps(result))
        return result

    # Fallback (enrich with candidate_context skills if available)
    fallback = get_fallback_question(role, level, topic, question_index)
    if candidate_context and question_index == 0:
        import input_parser
        skills = input_parser.extract_skills(candidate_context)
        if skills:
            skills_str = ", ".join(skills[:3])
            fallback = dict(fallback)
            fallback["question"] = f"[Tailored to your background in {skills_str}] " + fallback["question"]
    return fallback


def run_pipeline_stage_1(
    role: str,
    level: str,
    topic: str,
    num_questions: int = 3,
    candidate_context: str = None
) -> Dict[str, Any]:
    """
    Day 20 Core AI Pipeline (Part 1):
    Takes parsed input/context + role/level/topic and generates the full
    structured interview question set with evaluation criteria.
    """
    import input_parser

    detected_skills = input_parser.extract_skills(candidate_context) if candidate_context else []
    questions: List[Dict[str, Any]] = []
    prev_context: List[Dict[str, Any]] = []

    for idx in range(max(1, min(num_questions, 10))):
        q = generate_interview_question(
            role=role,
            level=level,
            topic=topic,
            question_index=idx,
            total_questions=num_questions,
            prev_context=prev_context,
            candidate_context=candidate_context
        )
        questions.append({
            "question_index": idx,
            "question": q.get("question", ""),
            "category": q.get("category", "Technical"),
            "difficulty": q.get("difficulty", level),
            "key_criteria": q.get("key_criteria", [])
        })
        prev_context.append({"question_text": q.get("question", ""), "score": "N/A"})

    return {
        "stage": "Core AI Pipeline - Part 1 (Question Generation)",
        "role": role,
        "level": level,
        "topic": topic,
        "detected_skills": detected_skills,
        "question_count": len(questions),
        "questions": questions
    }


def evaluate_candidate_answer(role: str, level: str, question: str, criteria: list, user_answer: str, session_id: str = None) -> Dict[str, Any]:
    """Evaluates candidate response with rubric scoring."""
    # Guardrails: Validate input length
    clean_ans = user_answer.strip()
    if len(clean_ans) > config.MAX_ANSWER_CHARS:
        clean_ans = clean_ans[:config.MAX_ANSWER_CHARS]

    prompt = prompts.build_evaluation_prompt(role, level, question, criteria, clean_ans)
    result, p_tok, c_tok = call_gemini(prompt, temperature=0.2)

    if result and "score" in result:
        database.log_usage(session_id, "evaluate_answer", config.GEMINI_MODEL, p_tok, c_tok, 0)
        # Ensure score bounds
        result["score"] = round(float(result.get("score", 5.0)), 1)
        result["accuracy_score"] = round(float(result.get("accuracy_score", result["score"])), 1)
        result["depth_score"] = round(float(result.get("depth_score", result["score"])), 1)
        result["comm_score"] = round(float(result.get("comm_score", result["score"])), 1)
        return result

    # Fallback heuristic
    return evaluate_with_fallback_rubric(role, level, question, criteria, clean_ans)


def generate_session_summary(role: str, level: str, topic: str, session_items: list, session_id: str = None) -> Dict[str, Any]:
    """Generates overall performance report and radar chart scores."""
    prompt = prompts.build_summary_prompt(role, level, topic, session_items)
    result, p_tok, c_tok = call_gemini(prompt, temperature=0.3)

    if result and "verdict" in result:
        database.log_usage(session_id, "generate_summary", config.GEMINI_MODEL, p_tok, c_tok, 0)
        return result

    # Calculate deterministic aggregate summary
    scores = [item.get("score", 0.0) for item in session_items]
    avg_score = round(sum(scores) / max(len(scores), 1), 1)

    if avg_score >= 8.5:
        verdict = "Strong Hire"
    elif avg_score >= 7.0:
        verdict = "Hire"
    elif avg_score >= 5.5:
        verdict = "Lean Hire"
    else:
        verdict = "No Hire"

    all_strengths = []
    all_gaps = []
    for item in session_items:
        all_strengths.extend(item.get("strengths", []))
        all_gaps.extend(item.get("gaps", []))

    return {
        "overall_score": avg_score,
        "verdict": verdict,
        "radar_scores": {
            "fundamentals": min(10.0, avg_score + 0.3),
            "system_design": avg_score,
            "communication": min(10.0, avg_score + 0.5),
            "problem_solving": max(3.0, avg_score - 0.4),
            "edge_cases": max(2.5, avg_score - 0.8)
        },
        "top_strengths": all_strengths[:3] if all_strengths else ["Clear foundational communication", "Structured approach"],
        "priority_improvements": all_gaps[:3] if all_gaps else ["Deepen concurrency analysis", "Explicit failure recovery"],
        "study_roadmap": f"Review architectural edge cases and distributed transaction patterns for {role} ({level})."
    }
