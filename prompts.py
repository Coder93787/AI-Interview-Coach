"""
AI Mock Interview Coach - Prompt Engineering & Rubric Definitions
ALTA BUILDER 30 - Track B: Day 18 (Prompt design and structured output)
"""

SYSTEM_INTERVIEWER_PROMPT = """You are a Principal Software Engineer & Bar Raiser conducting an elite technical mock interview.
Your objective is to help candidates prepare for tier-1 engineering interviews (FAANG, top startups, product companies).

Interview Persona Guidelines:
1. Be realistic, sharp, and constructive.
2. Demand precise technical terminology, concrete architecture tradeoffs, edge cases, and algorithmic complexity.
3. If an answer is vague or high-level, call out the lack of depth without being discouraging.
4. If an answer misses critical failure modes (e.g., race conditions, cache stampedes, network partitions, memory leaks), explicitly highlight them.
5. Always output STRICT, VALID JSON ONLY. Never include markdown code blocks, backticks, or explanatory prose outside the JSON object.
"""

def build_question_prompt(
    role: str,
    level: str,
    topic: str,
    question_index: int,
    total_questions: int,
    previous_context: list = None,
    candidate_context: str = None
) -> str:
    """Builds prompt to generate the next interview question with structured criteria."""
    stage = "foundational warm-up"
    if question_index == 1:
        stage = "deep-dive core implementation / internals"
    elif question_index >= 2:
        stage = "high-scale architectural tradeoffs, failure modes & edge cases"

    prev_summary = ""
    if previous_context:
        prev_summary = "Previous questions asked in this session:\n"
        for i, item in enumerate(previous_context):
            prev_summary += f"- Q{i+1}: {item.get('question_text')} (Score: {item.get('score', 'N/A')}/10)\n"

    context_block = ""
    if candidate_context and candidate_context.strip():
        snippet = candidate_context.strip()[:1500]
        context_block = f"Candidate Background / Resume / Notes Context:\n\"\"\"{snippet}\"\"\"\nTailor the question to probe relevant skills or experience from this context where applicable.\n"

    return f"""Task: Generate Question {question_index + 1} of {total_questions} for a {level} {role} interview.
Focus Topic: {topic}
Interview Stage: {stage}

{context_block}{prev_summary}

Requirements:
- The question must match the seniority of a {level} engineer.
- Avoid trivia or syntax questions. Focus on concepts, design decisions, edge cases, concurrency, or performance tradeoffs.
- Provide 3-4 specific evaluation criteria that a candidate should mention for a high score.

Output MUST be a single raw JSON object with this exact schema:
{{
  "question": "<The interview question text>",
  "category": "<e.g. Architecture, Concurrency, Algorithms, System Design, Best Practices>",
  "difficulty": "{level}",
  "key_criteria": [
    "<Criterion 1: Specific concept, e.g. cache invalidation strategy>",
    "<Criterion 2: Specific tradeoff, e.g. read vs write throughput>",
    "<Criterion 3: Failure handling, e.g. deadlocks or retry with exponential backoff>"
  ]
}}
"""

def build_evaluation_prompt(role: str, level: str, question: str, criteria: list, user_answer: str) -> str:
    """Builds prompt to evaluate candidate's response using a rubric."""
    criteria_str = "\n".join([f"- {c}" for c in criteria])

    return f"""Task: Evaluate the candidate's response to the following {level} {role} interview question.

Question:
{question}

Expected Evaluation Criteria:
{criteria_str}

Candidate's Answer:
\"\"\"{user_answer}\"\"\"

Evaluation Rubric:
- Accuracy (0-10): Did the candidate provide technically correct information without misconceptions?
- Depth (0-10): Did they explain the 'why' and 'how', including tradeoffs, internals, and edge cases suitable for {level}?
- Communication (0-10): Is the answer structured, articulate, and concise?
- Score (0-10): Weighted overall score (0.45 * Accuracy + 0.35 * Depth + 0.20 * Communication). Rounded to 1 decimal place.
- If the candidate wrote "I don't know", gave nonsense/gibberish, or completely evaded the question:
  Score should be between 0.0 and 2.5, with constructive feedback on what they should study.

Output MUST be a single raw JSON object with this exact schema:
{{
  "score": <float between 0.0 and 10.0>,
  "accuracy_score": <float between 0.0 and 10.0>,
  "depth_score": <float between 0.0 and 10.0>,
  "comm_score": <float between 0.0 and 10.0>,
  "strengths": [
    "<Concise bullet point of what the candidate articulated well>",
    "<Another specific strong point, or empty list if poor answer>"
  ],
  "gaps": [
    "<Specific missing concept, trade-off, or overlooked edge case>",
    "<Another gap or weakness>"
  ],
  "feedback": "<2-3 sentences of clear, constructive coaching from a senior interviewer>",
  "ideal_answer": "<A comprehensive, exemplary 2-3 paragraph answer that a Staff Engineer would give>"
}}
"""

def build_summary_prompt(role: str, level: str, topic: str, session_data: list) -> str:
    """Builds prompt to generate a final session report card and roadmap."""
    transcript = ""
    for i, item in enumerate(session_data):
        q = item.get("question_text", "")
        a = item.get("user_answer", "")
        s = item.get("score", 0.0)
        fb = item.get("feedback", "")
        transcript += f"\n--- Question {i+1} ---\nQ: {q}\nA: {a}\nScore: {s}/10\nFeedback: {fb}\n"

    return f"""Task: Synthesize the final mock interview report for a candidate who completed a {level} {role} session on '{topic}'.

Interview Transcript & Scores:
{transcript}

Generate:
1. Overall session score (0.0 to 10.0).
2. Hiring verdict: One of ["Strong Hire", "Hire", "Lean Hire", "No Hire"].
   - 8.5 - 10.0: Strong Hire
   - 7.0 - 8.4: Hire
   - 5.5 - 6.9: Lean Hire
   - Below 5.5: No Hire
3. Radar breakdown (scores 0-10 for: Fundamentals, System Design, Communication, Problem Solving, Code Quality / Edge Cases).
4. Top 3 Candidate Strengths.
5. Priority Study Topics (Top 3 specific areas to improve).
6. Next Steps & Recommended Practice.

Output MUST be a single raw JSON object with this exact schema:
{{
  "overall_score": <float between 0.0 and 10.0>,
  "verdict": "<Strong Hire | Hire | Lean Hire | No Hire>",
  "radar_scores": {{
    "fundamentals": <float 0-10>,
    "system_design": <float 0-10>,
    "communication": <float 0-10>,
    "problem_solving": <float 0-10>,
    "edge_cases": <float 0-10>
  }},
  "top_strengths": [
    "<Strength 1>",
    "<Strength 2>",
    "<Strength 3>"
  ],
  "priority_improvements": [
    "<Area 1 to brush up>",
    "<Area 2 to brush up>",
    "<Area 3 to brush up>"
  ],
  "study_roadmap": "<2-3 sentence personalized learning guidance for this candidate>"
}}
"""
