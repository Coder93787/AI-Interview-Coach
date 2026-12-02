"""
AI Mock Interview Coach - Day 20 Deliverable Verification
Core AI Pipeline, Part 1:
Takes sample candidate resume/context + role/level/topic and runs the
question generation stage with structured rubric criteria.
"""

import os
import sys
import json

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
import input_parser
import ai_service


SAMPLE_RESUME_TEXT = """
Shahid Afridi — Software Developer
Skills: Python, JavaScript, React, Node.js, PostgreSQL, Redis, Docker, REST APIs.
Projects:
1. Built a full-stack E-Commerce platform with payment gateway integration and atomic inventory tracking.
2. Implemented JWT authentication, database indexing, and caching layers for high-traffic read endpoints.
"""


def run_day20_pipeline():
    print("=" * 60)
    print("🚀 ALTA BUILDER 30 — Day 20: Core AI Pipeline (Part 1)")
    print("=" * 60)

    # Step 1: Parse sample input via Day 19 parser
    parsed_input = input_parser.parse_uploaded_input(raw_text=SAMPLE_RESUME_TEXT)
    print(f"\n1. Input Parsed:")
    print(f"   • Words: {parsed_input['word_count']}")
    print(f"   • Detected Skills: {', '.join(parsed_input['detected_skills'])}")

    # Step 2: Run Core AI Pipeline Part 1 (Question Generation Stage)
    print("\n2. Running Pipeline Stage 1 (Structured Question Generation)...")
    pipeline_output = ai_service.run_pipeline_stage_1(
        role="Full-Stack Engineer",
        level="Senior",
        topic="Idempotent API Design",
        num_questions=3,
        candidate_context=parsed_input["cleaned_text"]
    )

    assert pipeline_output["question_count"] == 3
    for q in pipeline_output["questions"]:
        assert q["question"]
        assert len(q["key_criteria"]) > 0
        print(f"\n   [Q{q['question_index'] + 1}] ({q['category']} | {q['difficulty']})")
        print(f"   {q['question']}")
        print(f"   Criteria ({len(q['key_criteria'])}): {q['key_criteria']}")

    os.makedirs("docs", exist_ok=True)
    out_path = "docs/day20_pipeline_output.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(pipeline_output, f, indent=2)

    print(f"\n✅ Day 20 Pipeline Part 1 succeeded on sample data!")
    print(f"📁 Output saved to: {out_path}")
    print("=" * 60)


if __name__ == "__main__":
    run_day20_pipeline()
