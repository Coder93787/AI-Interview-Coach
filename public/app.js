/**
 * AI Mock Interview Coach — Client Application Logic
 * ALTA BUILDER 30 - Track B
 */

const STATE = {
  roles: [],
  selectedRole: "Full-Stack Engineer",
  selectedLevel: "Mid",
  selectedTopic: "Event Loop & Async I/O",
  selectedCount: 3,
  contextText: "",
  session: null,
  activeQuestion: null,
  lastEvaluation: null,
  isRecording: false,
  recognition: null
};

// DOM References
const views = {
  setup: document.getElementById("setup-view"),
  interview: document.getElementById("interview-view"),
  summary: document.getElementById("summary-view"),
  history: document.getElementById("history-view")
};

// Init on DOM ready
document.addEventListener("DOMContentLoaded", async () => {
  setupVoiceRecognition();
  setupTextareaEvents();
  await checkHealthAndKey();
  await loadRoles();
});

// View Navigation
function switchView(viewName) {
  Object.keys(views).forEach(v => {
    if (views[v]) views[v].classList.remove("active");
  });
  if (views[viewName]) {
    views[viewName].classList.add("active");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // Update Nav buttons
  document.querySelectorAll(".header-nav .nav-btn").forEach(btn => btn.classList.remove("active"));
  if (viewName === "setup" || viewName === "interview" || viewName === "summary") {
    const b = document.getElementById("nav-interview");
    if (b) b.classList.add("active");
  } else if (viewName === "history") {
    const b = document.getElementById("nav-history");
    if (b) b.classList.add("active");
    loadHistoryView();
  }
}

// Health & Gemini Key check
async function checkHealthAndKey() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    const dot = document.getElementById("key-indicator");
    const txt = document.getElementById("key-text");
    if (data.gemini_configured) {
      dot.classList.add("active");
      txt.textContent = "Gemini Live";
    } else {
      dot.classList.remove("active");
      txt.textContent = "AI Built-in";
    }
  } catch (e) {
    console.error("Health check error:", e);
  }
}

// Roles & Setup Loading
async function loadRoles() {
  try {
    const res = await fetch("/api/roles");
    const data = await res.json();
    STATE.roles = data.roles || [];
    renderRolesList();
    renderTopicsDropdown();
    setupPills();
  } catch (e) {
    console.error("Failed to load roles:", e);
  }
}

function renderRolesList() {
  const container = document.getElementById("roles-container");
  if (!container) return;
  container.innerHTML = "";

  STATE.roles.forEach((r, idx) => {
    const card = document.createElement("div");
    card.className = `role-card-opt ${r.id === STATE.selectedRole ? "selected" : ""}`;
    card.onclick = () => selectRole(r.id);

    card.innerHTML = `
      <span class="r-icon">${r.icon}</span>
      <div class="r-info">
        <h4>${r.title}</h4>
        <p>${r.description}</p>
      </div>
    `;
    container.appendChild(card);
  });
}

function selectRole(roleId) {
  STATE.selectedRole = roleId;
  document.querySelectorAll(".role-card-opt").forEach(c => c.classList.remove("selected"));
  renderRolesList();
  renderTopicsDropdown();
}

function renderTopicsDropdown() {
  const select = document.getElementById("topic-select");
  if (!select) return;
  select.innerHTML = "";

  const roleObj = STATE.roles.find(r => r.id === STATE.selectedRole);
  const topics = roleObj ? roleObj.topics : ["Core Fundamentals"];

  topics.forEach((t, i) => {
    const opt = document.createElement("option");
    opt.value = t;
    opt.textContent = t;
    if (i === 0) {
      opt.selected = true;
      STATE.selectedTopic = t;
    }
    select.appendChild(opt);
  });

  select.onchange = (e) => {
    STATE.selectedTopic = e.target.value;
  };
}

function setupPills() {
  // Level pills
  document.querySelectorAll("#level-pills .pill-btn").forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll("#level-pills .pill-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      STATE.selectedLevel = btn.dataset.level;
    };
  });

  // Count pills
  document.querySelectorAll("#count-pills .pill-btn").forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll("#count-pills .pill-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      STATE.selectedCount = parseInt(btn.dataset.count, 10);
    };
  });
}

// Context Upload Handling (Day 19)
async function handleContextUpload(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;

  const statusEl = document.getElementById("context-upload-status");
  const clearBtn = document.getElementById("clear-context-btn");
  const skillsBox = document.getElementById("context-skills-preview");

  statusEl.textContent = `Parsing ${file.name}...`;
  statusEl.style.color = "var(--text-muted)";

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/upload", {
      method: "POST",
      body: formData
    });
    const data = await res.json();

    if (!res.ok || data.status === "error") {
      STATE.contextText = "";
      statusEl.textContent = data.error || "Invalid or empty file.";
      statusEl.style.color = "var(--accent-rose)";
      skillsBox.classList.add("hidden");
      clearBtn.classList.add("hidden");
      showToast(data.error || "File upload failed.");
      return;
    }

    STATE.contextText = data.cleaned_text || "";
    statusEl.textContent = `✅ ${data.filename} (${data.word_count} words extracted)`;
    statusEl.style.color = "var(--accent-green)";
    clearBtn.classList.remove("hidden");

    const skills = data.detected_skills || [];
    if (skills.length > 0) {
      skillsBox.innerHTML = skills.map(s => `<span class="skill-chip">${escapeHtml(s)}</span>`).join("");
      skillsBox.classList.remove("hidden");
    } else {
      skillsBox.classList.add("hidden");
    }
    showToast("Context file parsed cleanly!");
  } catch (e) {
    statusEl.textContent = "Error uploading file.";
    statusEl.style.color = "var(--accent-rose)";
  }
}

function clearUploadedContext() {
  STATE.contextText = "";
  const input = document.getElementById("context-file-input");
  if (input) input.value = "";
  document.getElementById("context-upload-status").textContent = "No file attached (optional)";
  document.getElementById("context-upload-status").style.color = "var(--text-muted)";
  document.getElementById("clear-context-btn").classList.add("hidden");
  document.getElementById("context-skills-preview").classList.add("hidden");
}

// Start Interview Session
async function startInterview() {
  const startBtn = document.getElementById("start-btn");
  startBtn.disabled = true;
  startBtn.textContent = "Generating Interview Environment... ⏳";

  try {
    const res = await fetch("/api/sessions/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        role: STATE.selectedRole,
        level: STATE.selectedLevel,
        topic: STATE.selectedTopic,
        num_questions: STATE.selectedCount,
        context_text: STATE.contextText
      })
    });

    const data = await res.json();
    if (data.status === "error") {
      showToast(data.error || "Failed to start interview");
      return;
    }

    STATE.session = data.session;
    const questions = STATE.session.questions || [];
    STATE.activeQuestion = questions[0];

    // Transition to live interview room
    renderInterviewRoom();
    switchView("interview");
  } catch (e) {
    showToast("Error connecting to server.");
    console.error(e);
  } finally {
    startBtn.disabled = false;
    startBtn.textContent = "Start Mock Interview Session 🚀";
  }
}

// Render Live Interview Room
function renderInterviewRoom() {
  const sess = STATE.session;
  const q = STATE.activeQuestion;
  if (!sess || !q) return;

  // Update HUD
  document.getElementById("hud-role-pill").textContent = `${getRoleIcon(sess.role)} ${sess.role}`;
  document.getElementById("hud-level-pill").textContent = `${sess.level}-Level`;
  document.getElementById("hud-topic-pill").textContent = sess.topic;

  const qNum = (sess.current_index || 0) + 1;
  document.getElementById("hud-question-counter").textContent = `Question ${qNum} of ${sess.num_questions}`;
  const pct = Math.round((qNum / sess.num_questions) * 100);
  document.getElementById("hud-progress-fill").style.width = `${pct}%`;

  // Update Question Card
  document.getElementById("q-category").textContent = q.category || "Technical Depth";
  document.getElementById("q-difficulty").textContent = q.difficulty || sess.level;
  document.getElementById("active-question-text").textContent = q.question_text || "Explain your technical solution.";

  // Update Rubric Hints
  const hintBox = document.getElementById("rubric-hint-box");
  const hintList = document.getElementById("rubric-hint-list");
  hintBox.classList.add("hidden");
  hintList.innerHTML = "";
  const criteria = q.expected_criteria || [];
  criteria.forEach(c => {
    const li = document.createElement("li");
    li.textContent = c;
    hintList.appendChild(li);
  });

  // Reset Answer Area
  const textarea = document.getElementById("answer-input");
  textarea.value = "";
  textarea.disabled = false;
  document.getElementById("char-counter").textContent = "0 / 4000 characters";
  document.getElementById("submit-answer-btn").disabled = false;

  // Hide Feedback & Loading
  document.getElementById("eval-loading").classList.add("hidden");
  document.getElementById("feedback-card").classList.add("hidden");
}

function toggleCriteriaHint() {
  const box = document.getElementById("rubric-hint-box");
  box.classList.toggle("hidden");
}

function setupTextareaEvents() {
  const textarea = document.getElementById("answer-input");
  const counter = document.getElementById("char-counter");

  textarea.addEventListener("input", () => {
    const len = textarea.value.length;
    counter.textContent = `${len} / 4000 characters`;
    if (len > 4000) {
      counter.style.color = "var(--accent-rose)";
    } else {
      counter.style.color = "var(--text-dim)";
    }
  });

  // Keyboard shortcut Ctrl + Enter / Cmd + Enter
  textarea.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      submitAnswer();
    }
  });
}

// Voice Dictation (Web Speech API)
function setupVoiceRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    const btn = document.getElementById("voice-btn");
    if (btn) btn.style.display = "none";
    return;
  }

  STATE.recognition = new SpeechRecognition();
  STATE.recognition.continuous = true;
  STATE.recognition.interimResults = true;
  STATE.recognition.lang = "en-US";

  STATE.recognition.onresult = (event) => {
    let transcript = "";
    for (let i = event.resultIndex; i < event.results.length; ++i) {
      transcript += event.results[i][0].transcript;
    }
    const textarea = document.getElementById("answer-input");
    textarea.value += " " + transcript;
    textarea.dispatchEvent(new Event("input"));
  };

  STATE.recognition.onerror = (e) => {
    console.warn("Speech recognition error:", e);
    stopVoiceDictation();
  };

  STATE.recognition.onend = () => {
    stopVoiceDictation();
  };
}

function toggleVoiceDictation() {
  if (!STATE.recognition) return;
  if (STATE.isRecording) {
    stopVoiceDictation();
  } else {
    startVoiceDictation();
  }
}

function startVoiceDictation() {
  try {
    STATE.recognition.start();
    STATE.isRecording = true;
    const btn = document.getElementById("voice-btn");
    btn.classList.add("recording");
    document.getElementById("voice-label").textContent = "Listening... (Click to stop)";
  } catch (e) {
    console.error("Could not start speech recognition:", e);
  }
}

function stopVoiceDictation() {
  if (STATE.recognition && STATE.isRecording) {
    try { STATE.recognition.stop(); } catch(e){}
  }
  STATE.isRecording = false;
  const btn = document.getElementById("voice-btn");
  if (btn) btn.classList.remove("recording");
  const lbl = document.getElementById("voice-label");
  if (lbl) lbl.textContent = "Speak Answer";
}

// Submit Answer
async function submitAnswer() {
  if (STATE.isRecording) stopVoiceDictation();

  const textarea = document.getElementById("answer-input");
  const answer = textarea.value.trim();

  if (!answer) {
    showToast("Please provide an answer before submitting.");
    textarea.focus();
    return;
  }

  const submitBtn = document.getElementById("submit-answer-btn");
  submitBtn.disabled = true;
  textarea.disabled = true;

  // Show loading indicator
  const loading = document.getElementById("eval-loading");
  loading.classList.remove("hidden");
  loading.scrollIntoView({ behavior: "smooth" });

  try {
    const res = await fetch(`/api/sessions/${STATE.session.id}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answer })
    });

    const data = await res.json();
    loading.classList.add("hidden");

    if (data.status === "error") {
      showToast(data.error || "Evaluation failed");
      submitBtn.disabled = false;
      textarea.disabled = false;
      return;
    }

    STATE.lastEvaluation = data.evaluation;
    STATE.session = data.session;
    renderFeedbackCard(data);

  } catch (e) {
    loading.classList.add("hidden");
    submitBtn.disabled = false;
    textarea.disabled = false;
    showToast("Error processing evaluation.");
    console.error(e);
  }
}

// Render Instant Feedback Card
function renderFeedbackCard(data) {
  const ev = data.evaluation;
  const card = document.getElementById("feedback-card");
  card.classList.remove("hidden");

  // Score Circle & Theme
  const scoreVal = ev.score || 0.0;
  document.getElementById("fb-score-val").textContent = scoreVal.toFixed(1);
  const circle = document.getElementById("fb-score-circle");
  if (scoreVal >= 8.0) {
    circle.style.borderColor = "var(--accent-green)";
    circle.style.background = "rgba(16, 185, 129, 0.1)";
    document.getElementById("fb-score-title").textContent = "Strong Technical Response 🔥";
  } else if (scoreVal >= 5.5) {
    circle.style.borderColor = "var(--accent-amber)";
    circle.style.background = "rgba(245, 158, 11, 0.1)";
    document.getElementById("fb-score-title").textContent = "Solid Baseline — Needs More Depth";
  } else {
    circle.style.borderColor = "var(--accent-rose)";
    circle.style.background = "rgba(244, 63, 94, 0.1)";
    document.getElementById("fb-score-title").textContent = "Substantial Gaps Identified";
  }

  // Sub-metrics
  document.getElementById("fb-accuracy").textContent = (ev.accuracy_score || scoreVal).toFixed(1);
  document.getElementById("fb-depth").textContent = (ev.depth_score || scoreVal).toFixed(1);
  document.getElementById("fb-comm").textContent = (ev.comm_score || scoreVal).toFixed(1);

  // Strengths
  const sList = document.getElementById("fb-strengths-list");
  sList.innerHTML = "";
  (ev.strengths || []).forEach(s => {
    const li = document.createElement("li");
    li.textContent = s;
    sList.appendChild(li);
  });

  // Gaps
  const gList = document.getElementById("fb-gaps-list");
  gList.innerHTML = "";
  (ev.gaps || []).forEach(g => {
    const li = document.createElement("li");
    li.textContent = g;
    gList.appendChild(li);
  });

  // Coach Feedback
  document.getElementById("fb-coach-feedback").textContent = ev.feedback || "Good effort.";

  // Model Answer
  document.getElementById("fb-ideal-answer").textContent = ev.ideal_answer || "Refer to standard documentation.";
  document.getElementById("model-answer-box").classList.add("hidden");

  // Next Action Button
  const nextBtn = document.getElementById("next-q-btn");
  if (data.has_more) {
    nextBtn.textContent = "Continue to Next Question ➡️";
    nextBtn.onclick = () => {
      STATE.activeQuestion = data.next_question;
      renderInterviewRoom();
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
  } else {
    nextBtn.textContent = "View Final Session Report 🏆";
    nextBtn.onclick = () => {
      renderSummaryReport(data.summary, STATE.session);
      switchView("summary");
    };
  }

  card.scrollIntoView({ behavior: "smooth" });
}

function toggleModelAnswer() {
  const box = document.getElementById("model-answer-box");
  box.classList.toggle("hidden");
}

// Render Summary Report Card
function renderSummaryReport(summary, session) {
  if (!summary) summary = {};

  const verdict = summary.verdict || "Hire";
  const vTag = document.getElementById("rep-verdict");
  vTag.textContent = verdict.toUpperCase();
  vTag.className = "verdict-tag";
  if (verdict.toLowerCase().includes("no hire")) {
    vTag.classList.add("no-hire");
  } else if (verdict.toLowerCase().includes("lean")) {
    vTag.classList.add("lean-hire");
  }

  document.getElementById("rep-meta-text").textContent = 
    `${session.role} • ${session.level}-Level • ${session.num_questions} Questions Completed`;

  const overall = summary.overall_score || session.overall_score || 0.0;
  document.getElementById("rep-overall-score").textContent = overall.toFixed(1);

  // Radar Skill Bars
  const radarContainer = document.getElementById("radar-bars-container");
  radarContainer.innerHTML = "";
  const radar = summary.radar_scores || {
    "Fundamentals": overall,
    "System Design": overall,
    "Communication": overall,
    "Problem Solving": Math.max(3.0, overall - 0.5),
    "Edge Cases": Math.max(2.5, overall - 0.8)
  };

  Object.keys(radar).forEach(k => {
    const val = Number(radar[k]) || 7.0;
    const pct = Math.min(100, Math.max(10, Math.round(val * 10)));
    const item = document.createElement("div");
    item.className = "skill-bar-item";
    item.innerHTML = `
      <div class="bar-meta">
        <span style="text-transform: capitalize;">${k.replace('_', ' ')}</span>
        <span>${val.toFixed(1)} / 10</span>
      </div>
      <div class="bar-track">
        <div class="bar-fill" style="width: ${pct}%;"></div>
      </div>
    `;
    radarContainer.appendChild(item);
  });

  // Strengths
  const strContainer = document.getElementById("rep-top-strengths");
  strContainer.innerHTML = "";
  (summary.top_strengths || ["Coherent technical articulation"]).forEach(s => {
    const li = document.createElement("li");
    li.textContent = s;
    strContainer.appendChild(li);
  });

  // Priority Areas
  const impContainer = document.getElementById("rep-priority-areas");
  impContainer.innerHTML = "";
  (summary.priority_improvements || ["Study distributed failure modes"]).forEach(i => {
    const li = document.createElement("li");
    li.textContent = i;
    impContainer.appendChild(li);
  });

  // Study Plan
  document.getElementById("rep-study-plan").textContent = 
    summary.study_roadmap || "Focus on concurrency handling and performance profiling.";

  // Transcript
  const tContainer = document.getElementById("rep-transcript-list");
  tContainer.innerHTML = "";
  const questions = session.questions || [];
  const evaluations = session.evaluations || [];

  questions.forEach((q, idx) => {
    const ev = evaluations[idx] || {};
    const div = document.createElement("div");
    div.className = "transcript-item";
    div.innerHTML = `
      <div class="transcript-q">Q${idx + 1}: ${q.question_text}</div>
      <div class="transcript-a"><strong>Your Answer:</strong><br>${escapeHtml(ev.user_answer || "No response recorded")}</div>
      <div class="transcript-score">
        Score: ${(ev.score || 0).toFixed(1)}/10 • Feedback: ${ev.feedback || "Evaluated."}
      </div>
    `;
    tContainer.appendChild(div);
  });
}

// History & Analytics View
async function loadHistoryView() {
  try {
    const [statsRes, histRes] = await Promise.all([
      fetch("/api/analytics"),
      fetch("/api/history")
    ]);

    const statsData = await statsRes.json();
    const histData = await histRes.json();

    const stats = statsData.stats || {};
    document.getElementById("stat-total-sessions").textContent = stats.total_sessions || 0;
    document.getElementById("stat-avg-score").textContent = (stats.average_score || 0.0).toFixed(1);
    document.getElementById("stat-tokens").textContent = (stats.total_tokens_processed || 0).toLocaleString();

    const tbody = document.getElementById("history-table-body");
    tbody.innerHTML = "";

    const clearBtn = document.getElementById("clear-history-btn");
    const history = histData.history || [];
    if (clearBtn) {
      clearBtn.classList.toggle("hidden", history.length === 0);
    }

    if (history.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding: 2rem; color: var(--text-dim);">No past interview sessions yet. Start your first session!</td></tr>`;
      return;
    }

    history.forEach(h => {
      const tr = document.createElement("tr");
      const dateStr = new Date(h.created_at * 1000).toLocaleDateString("en-US", {
        month: "short", day: "numeric", hour: "2-digit", minute: "2-digit"
      });
      tr.innerHTML = `
        <td>${dateStr}</td>
        <td><strong>${escapeHtml(h.role)}</strong></td>
        <td>${escapeHtml(h.level)}</td>
        <td>${escapeHtml(h.topic)}</td>
        <td><strong style="color: var(--accent-green);">${(h.overall_score || 0.0).toFixed(1)}/10</strong></td>
        <td><span class="badge ${(h.verdict || '').toLowerCase().includes('strong') ? 'badge-accent' : 'badge-subtle'}">${escapeHtml(h.verdict || 'In Progress')}</span></td>
        <td>
          <div class="history-actions-cell">
            <button class="btn btn-secondary" style="padding: 0.35rem 0.75rem; font-size: 0.8rem;" onclick="viewPastSession('${h.id}')">
              View Report
            </button>
            <button class="btn btn-danger-outline" style="padding: 0.35rem 0.7rem; font-size: 0.8rem;" onclick="deleteHistorySession('${h.id}')" title="Delete session">
              🗑️ Delete
            </button>
          </div>
        </td>
      `;
      tbody.appendChild(tr);
    });
  } catch (e) {
    console.error("Failed to load history:", e);
  }
}

async function deleteHistorySession(sessionId) {
  if (!confirm("Delete this interview session from history?")) return;
  try {
    const res = await fetch(`/api/history/${encodeURIComponent(sessionId)}`, {
      method: "DELETE"
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.error || "Failed to delete session.");
      return;
    }
    if (STATE.session && STATE.session.id === sessionId) {
      STATE.session = null;
    }
    showToast("Session deleted from history! 🗑️");
    await loadHistoryView();
  } catch (e) {
    showToast("Error deleting session.");
  }
}

async function deleteCurrentSession() {
  if (!STATE.session || !STATE.session.id) return;
  const sessionId = STATE.session.id;
  if (!confirm("Delete this interview session from history?")) return;
  try {
    const res = await fetch(`/api/history/${encodeURIComponent(sessionId)}`, {
      method: "DELETE"
    });
    if (!res.ok) {
      showToast("Failed to delete session.");
      return;
    }
    STATE.session = null;
    showToast("Session deleted from history! 🗑️");
    switchView("history");
  } catch (e) {
    showToast("Error deleting session.");
  }
}

async function clearAllHistory() {
  if (!confirm("Delete ALL interview practice history? This cannot be undone.")) return;
  try {
    const res = await fetch("/api/history", { method: "DELETE" });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.error || "Failed to clear history.");
      return;
    }
    STATE.session = null;
    showToast(`Cleared ${data.deleted_count || 0} session(s) from history! 🗑️`);
    await loadHistoryView();
  } catch (e) {
    showToast("Error clearing history.");
  }
}

async function viewPastSession(sessionId) {
  try {
    const res = await fetch(`/api/history/${sessionId}`);
    const data = await res.json();
    if (data.session) {
      STATE.session = data.session;
      renderSummaryReport(data.session.summary, data.session);
      switchView("summary");
    }
  } catch (e) {
    showToast("Error loading session report.");
  }
}

// Copy LinkedIn Share Post
function copyLinkedInSharePost() {
  const sess = STATE.session;
  const score = sess ? (sess.overall_score || 8.5).toFixed(1) : "8.5";
  const role = sess ? sess.role : "Full-Stack Engineer";
  const level = sess ? sess.level : "Mid-Level";

  const postText = `🚀 Just completed an intensive mock interview for ${role} (${level}) on BarRaiser AI!

🎯 Overall Score: ${score}/10
⚡ Target Topics: System Design, Concurrency, and Production Tradeoffs.

Building projects every day as part of #ALTABuilder30 with @ALTA School of Technology! 🔥

On Track B (AI/ML Products), I built this full-stack AI Mock Interview Coach featuring:
✅ Dynamic seniority-aware question generation
✅ Rubric-based granular evaluation (Accuracy, Depth, Clarity)
✅ Missing architectural edge-cases & Staff Engineer model answers
✅ SQLite session persistence & Speech-to-text dictation

Code pushed daily to GitHub! What's the toughest technical question you've faced recently?

#ALTABuilder30 #BuildInPublic #FullStack #ArtificialIntelligence #SoftwareEngineering`;

  navigator.clipboard.writeText(postText).then(() => {
    showToast("Copied LinkedIn post to clipboard! 📋");
  }).catch(() => {
    showToast("Selected text copied.");
  });
}

// API Key Modal
function openKeyModal() {
  document.getElementById("key-modal").classList.remove("hidden");
}

function closeKeyModal() {
  document.getElementById("key-modal").classList.add("hidden");
}

async function saveApiKey() {
  const input = document.getElementById("modal-api-key-input");
  const key = input.value.trim();
  const statusDiv = document.getElementById("modal-key-status");

  if (!key) {
    statusDiv.textContent = "Please enter a valid API key.";
    statusDiv.style.color = "var(--accent-rose)";
    return;
  }

  statusDiv.textContent = "Saving and validating key...";
  statusDiv.style.color = "var(--text-muted)";

  try {
    const res = await fetch("/api/config/key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: key })
    });
    const data = await res.json();
    if (data.gemini_configured) {
      closeKeyModal();
      showToast("Gemini API Key activated successfully! 🚀");
      await checkHealthAndKey();
    } else {
      statusDiv.textContent = "Key saved, but validation failed.";
    }
  } catch (e) {
    statusDiv.textContent = "Server communication error.";
  }
}

// Toast Notifications
function showToast(msg) {
  const toast = document.getElementById("toast-notify");
  toast.textContent = msg;
  toast.classList.remove("hidden");
  setTimeout(() => {
    toast.classList.add("hidden");
  }, 3500);
}

// Helpers
function getRoleIcon(role) {
  const r = STATE.roles.find(x => x.id === role);
  return r ? r.icon : "🎯";
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
