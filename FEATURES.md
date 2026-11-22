# AI Mock Interview Coach — Feature List & Requirements
*ALTA BUILDER 30 — Track B: AI/ML Product*

## 1. Problem Statement
Technical engineering interviews are intimidating, stressful, and difficult to practice effectively alone. Reading static questions or LeetCode answers does not simulate the experience of having a senior interviewer probe your explanations, identify missing architectural considerations, and score your communication under realistic conditions.

**AI Mock Interview Coach** provides on-demand, rigorous, rubric-graded technical interview simulations tailored to target roles (Full-Stack, Backend, System Design, DevOps, AI/ML) and seniority levels. It gives instant, constructive feedback highlighting exactly what was explained well, what was omitted, and what a senior engineer's ideal response looks like.

---

## 2. User Roles
- **Candidate / Learner**: Selects target role, level, and topics; answers technical questions via text or voice; receives rubric-based ratings, strengths, gaps, and study recommendations.
- **Reviewer / Self-Evaluator**: Reviews past interview transcripts, analyzes performance trends over time, and shares progress on LinkedIn.

---

## 3. MVP Must-Have Features (Days 16–30 Roadmap)

| # | Feature | Description | Status |
|---|---|---|---|
| 1 | **Role, Level & Topic Selection** | Pick from Frontend, Backend, Full-Stack, System Design, DevOps, AI Engineer across Junior, Mid, and Senior tiers. | Must-Have (MVP) |
| 2 | **Dynamic Question Generation** | Generates tailored questions matching seniority, testing both conceptual depth and real-world trade-offs. | Must-Have (MVP) |
| 3 | **Interactive Answer Interface** | Clean workspace with markdown/code formatting, character counter, and optional speech-to-text dictation. | Must-Have (MVP) |
| 4 | **Rubric-Based Scoring (0–10)** | Granular evaluation broken down into Technical Accuracy, Architectural Depth, and Clarity. | Must-Have (MVP) |
| 5 | **Strengths & Gaps Analysis** | Pinpoints exact strengths and specific missing considerations (e.g., race conditions, indexing, cache stampede). | Must-Have (MVP) |
| 6 | **Senior Engineer Model Answer** | Displays an exemplary reference answer for self-comparison after submitting each response. | Must-Have (MVP) |
| 7 | **End-of-Session Summary & Verdict** | Final hiring verdict (Strong Hire, Hire, Lean Hire, No Hire) with topic-wise performance radar. | Must-Have (MVP) |
| 8 | **History & Session Persistence** | SQLite-backed storage storing every session, question, candidate response, and evaluation. | Must-Have (MVP) |
| 9 | **Guardrails & Anti-Hallucination** | Handles empty answers, non-answers ("idk"), and off-topic submissions safely without crashing or hallucinations. | Must-Have (MVP) |
| 10 | **Cost Control & Caching** | Token usage logging, query caching, and rate limiting to maintain sustainable API consumption. | Must-Have (MVP) |

---

## 4. Extended Post-MVP Roadmap (Future Scope)
- 🎙️ Real-time voice conversation using WebRTC and Gemini Live API.
- 💻 Live coding sandbox with automated test runner (Python/JavaScript).
- 👥 Peer mock interviews with dual AI-assisted scoring.
- 📄 Direct Resume PDF upload to tailor questions directly to candidate's listed projects.
