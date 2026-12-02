"""
AI Mock Interview Coach - Day 18 Deliverable
Prompt design and structured output: Test on 10 sample inputs.
Outputs are verified to be 100% valid JSON matching the schema.
"""

import sys
import os
import json

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import prompts
import ai_service

SAMPLE_INPUTS = [
    {
        "id": 1,
        "name": "Junior Frontend — Event Loop & Microtasks (Accurate)",
        "role": "Frontend Engineer",
        "level": "Junior",
        "question": "Explain how the browser Event Loop handles microtasks vs macrotasks.",
        "criteria": [
            "Call stack handles synchronous execution",
            "Microtasks (Promises) drain completely before macrotasks",
            "setTimeout callbacks enter the macrotask queue"
        ],
        "candidate_answer": (
            "The browser has a single call stack for synchronous JavaScript. Asynchronous operations "
            "like fetch or Promises enter the Microtask queue, while setTimeout enters the Macrotask queue. "
            "The event loop checks the stack, and once it is empty, it drains the ENTIRE microtask queue before "
            "running the next macrotask."
        )
    },
    {
        "id": 2,
        "name": "Junior Frontend — Event Loop (Vague)",
        "role": "Frontend Engineer",
        "level": "Junior",
        "question": "Explain how the browser Event Loop handles microtasks vs macrotasks.",
        "criteria": [
            "Call stack handles synchronous execution",
            "Microtasks (Promises) drain completely before macrotasks",
            "setTimeout callbacks enter the macrotask queue"
        ],
        "candidate_answer": "Event loop handles asynchronous things in Javascript so it doesn't freeze the page."
    },
    {
        "id": 3,
        "name": "Junior Frontend — Evasive ('I don't know')",
        "role": "Frontend Engineer",
        "level": "Junior",
        "question": "Explain how the browser Event Loop handles microtasks vs macrotasks.",
        "criteria": [
            "Call stack handles synchronous execution",
            "Microtasks (Promises) drain completely before macrotasks"
        ],
        "candidate_answer": "i don't know"
    },
    {
        "id": 4,
        "name": "Senior Backend — Connection Pool Exhaustion (Accurate)",
        "role": "Backend Engineer",
        "level": "Senior",
        "question": "How do you diagnose and fix relational database connection pool exhaustion under high write load?",
        "criteria": [
            "Inspect pg_stat_activity for idle-in-transaction queries",
            "PgBouncer connection pooler in transaction mode",
            "Asynchronous buffer/queue (Kafka/SQS) for write ingestion"
        ],
        "candidate_answer": (
            "First, inspect pg_stat_activity to detect long-running queries or connections stuck in 'idle in transaction'. "
            "To fix, place PgBouncer in front of Postgres in transaction pooling mode. Ensure application endpoints never "
            "hold a database transaction open while awaiting external HTTP calls. Decouple sudden write bursts using a Kafka queue "
            "with batch inserts."
        )
    },
    {
        "id": 5,
        "name": "Junior Backend — PostgreSQL vs MongoDB (Good)",
        "role": "Backend Engineer",
        "level": "Junior",
        "question": "Compare PostgreSQL and MongoDB. When should you strictly choose PostgreSQL?",
        "criteria": [
            "Relational structure, strict schema, foreign keys",
            "ACID multi-table transactions",
            "Use PostgreSQL for financial ledgers and relational data integrity"
        ],
        "candidate_answer": (
            "PostgreSQL is a relational database enforcing strict schemas, foreign keys, and multi-table ACID transactions. "
            "MongoDB stores flexible JSON documents. For financial systems, ledgering, and complex relational models where "
            "data consistency cannot be compromised, PostgreSQL is strictly preferred."
        )
    },
    {
        "id": 6,
        "name": "Senior Full-Stack — Idempotent Distributed Payment (Comprehensive)",
        "role": "Full-Stack Engineer",
        "level": "Senior",
        "question": "Design an idempotent distributed payment processing endpoint that prevents double-charging.",
        "criteria": [
            "Unique Idempotency-Key with database unique constraint",
            "Row-level locking (SELECT FOR UPDATE) or optimistic locking",
            "Asynchronous webhook reconciliation rather than blind synchronous retries"
        ],
        "candidate_answer": (
            "We require clients to send a unique Idempotency-Key. We insert it into an idempotency table with a UNIQUE constraint. "
            "We initiate the payment state machine and lock the user balance row using SELECT FOR UPDATE. If the gateway times out, "
            "we do not immediately retry; we mark status as GATEWAY_PENDING and resolve via signed HMAC webhooks and background "
            "reconciliation polling."
        )
    },
    {
        "id": 7,
        "name": "Senior Full-Stack — Payment (Missing Recovery & Webhooks)",
        "role": "Full-Stack Engineer",
        "level": "Senior",
        "question": "Design an idempotent distributed payment processing endpoint that prevents double-charging.",
        "criteria": [
            "Unique Idempotency-Key with database unique constraint",
            "Row-level locking (SELECT FOR UPDATE) or optimistic locking",
            "Asynchronous webhook reconciliation rather than blind synchronous retries"
        ],
        "candidate_answer": "I will store an idempotency key in redis and check if it already exists before running the charge."
    },
    {
        "id": 8,
        "name": "Senior System Design — URL Shortener High Scale (Architectural)",
        "role": "System Design",
        "level": "Senior",
        "question": "Design a globally distributed URL Shortener serving 10 billion reads per month.",
        "criteria": [
            "Capacity estimation (100:1 read-to-write ratio)",
            "Base62 encoding over a distributed counter service",
            "Redis cluster caching hot URLs"
        ],
        "candidate_answer": (
            "10B reads/month is ~3,800 read QPS with peaks of 20,000 QPS, while writes are ~40 QPS. We generate 7-character "
            "Base62 short codes using pre-allocated counter ranges from ZooKeeper/Snowflake to guarantee zero collisions. "
            "We deploy a Redis cluster caching the top 20% hot URLs, absorbing 80%+ of read traffic. Aggregates are logged to Kafka."
        )
    },
    {
        "id": 9,
        "name": "Edge Case — Minimal / Skip",
        "role": "Full-Stack Engineer",
        "level": "Mid",
        "question": "Explain database indexing internals.",
        "criteria": ["B-Tree search time O(log N)", "Write amplification"],
        "candidate_answer": "skip"
    },
    {
        "id": 10,
        "name": "Edge Case — Random Gibberish Input",
        "role": "Backend Engineer",
        "level": "Senior",
        "question": "Explain the Saga pattern.",
        "criteria": ["Compensating transactions", "Choreography vs orchestration"],
        "candidate_answer": "asdfghjkl zxcvbnm qwertyuiop"
    }
]

def run_tests():
    print(f"===========================================================")
    print(f"🚀 ALTA BUILDER 30 — Day 18: Testing 10 Sample Prompt Inputs")
    print(f"===========================================================\n")

    results = []
    os.makedirs("docs", exist_ok=True)

    for item in SAMPLE_INPUTS:
        print(f"Testing Sample {item['id']}: {item['name']}...")
        eval_output = ai_service.evaluate_candidate_answer(
            role=item["role"],
            level=item["level"],
            question=item["question"],
            criteria=item["criteria"],
            user_answer=item["candidate_answer"]
        )

        # Validate structured JSON schema keys
        required_keys = ["score", "accuracy_score", "depth_score", "comm_score", "strengths", "gaps", "feedback", "ideal_answer"]
        for k in required_keys:
            if k not in eval_output:
                raise ValueError(f"Missing required key '{k}' in sample {item['id']}")

        results.append({
            "test_id": item["id"],
            "title": item["name"],
            "role": item["role"],
            "level": item["level"],
            "input_question": item["question"],
            "candidate_input": item["candidate_answer"],
            "structured_output": eval_output
        })

        print(f"  -> Score: {eval_output['score']}/10 | Accuracy: {eval_output['accuracy_score']} | Strengths: {len(eval_output['strengths'])} | Gaps: {len(eval_output['gaps'])}\n")

    output_path = "docs/day18_test_outputs.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"✅ All 10 sample inputs successfully produced valid structured JSON!")
    print(f"📁 Output saved to: {output_path}")

if __name__ == "__main__":
    run_tests()
