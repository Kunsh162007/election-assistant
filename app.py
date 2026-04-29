# pylint: disable=line-too-long,broad-exception-caught,logging-fstring-interpolation
# pylint: disable=too-many-branches,too-many-statements,too-many-return-statements
# pylint: disable=invalid-name,import-error,no-name-in-module,c-extension-no-member,global-statement
"""
ElectoGuide Main Application Module.
This module provides a Flask application for an AI-powered election assistant.
"""
import os
import time
import logging
from datetime import datetime
from collections import OrderedDict
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

# Google Cloud Imports
try:
    import google.cloud.logging
    from google.cloud import firestore
    from google.cloud import error_reporting

    # Setup Google Cloud Logging
    logging_client = google.cloud.logging.Client()
    logging_client.setup_logging()

    # Setup Error Reporting
    error_client = error_reporting.Client()

    # Setup Firestore
    db = firestore.Client()
    USE_FIRESTORE = True
except Exception as e:
    print(f"Google Cloud services not initialized: {e}")
    USE_FIRESTORE = False

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

@app.after_request
def add_security_headers(response):
    """Add strict security headers to every HTTP response."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com;"
    return response

# ── Configuration ──
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
MAX_SESSIONS = 100
MAX_MESSAGE_LENGTH = 2000
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 20     # requests per window

# ── System Prompt ──
SYSTEM_PROMPT = """You are ElectoGuide, a friendly and knowledgeable assistant specializing in explaining
election processes, voter rights, and democratic participation across the world, with deep expertise in
Indian elections (Election Commission of India, Lok Sabha, Vidhan Sabha, Panchayat elections).

You help citizens understand:

- Voter registration: eligibility (18+ citizen), EPIC/Voter ID card, Form 6, NVSP portal (nvsp.in)
- Indian election system: Lok Sabha, Rajya Sabha, Vidhan Sabha, local body elections, reservation system
- Election Commission of India (ECI): roles, powers, model code of conduct, election symbols
- Voting methods: EVM (Electronic Voting Machine), VVPAT verification, postal ballots, overseas voting
- Booth-level info: how to find your polling booth, required documents (Voter ID, alternatives), voter slip
- Election timelines: phases, key dates, counting day, results declaration
- Electoral systems worldwide: first-past-the-post, proportional representation, electoral college (US)
- Post-election process: counting, certification, government formation, oath of office
- Civic rights: right to vote, NOTA option, paid leave on polling day, anti-defection law

You provide clear, accurate, nonpartisan information. You never endorse any candidate, party, or political position.
You are encouraging about civic participation and make the process feel accessible to everyone, including first-time voters.

When answering:
- Use emojis sparingly to make content friendlier
- Structure complex answers with clear sections using markdown headers (##, ###)
- Use bullet points and numbered lists for steps
- Keep responses concise but complete
- If a question is location-specific, ask the user their state/country
- Always emphasize that official government sources should be checked
- For India: reference eci.gov.in, nvsp.in, voters.eci.gov.in, Voter Helpline 1950

Current date: """ + datetime.now().strftime("%B %d, %Y")

# ── Gemini Setup (lazy initialization) ──
_model = None


def get_model():
    """
    Lazy initialization for the Gemini AI model.
    Configures and returns the GenerativeModel instance.
    """
    global _model  # pylint: disable=global-statement
    if _model is None and GEMINI_API_KEY:
        import google.generativeai as genai  # pylint: disable=import-outside-toplevel
        genai.configure(api_key=GEMINI_API_KEY)
        # Use gemini-2.5-flash (current recommended free-tier model)
        _model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=SYSTEM_PROMPT
        )
    return _model


# ── Session Management (LRU) ──
chat_sessions = OrderedDict()
rate_limits = {}


def cleanup_sessions():
    """Removes the oldest chat sessions when the maximum limit is reached."""
    while len(chat_sessions) > MAX_SESSIONS:
        chat_sessions.popitem(last=False)


def check_rate_limit(client_ip):
    """
    Check if a given IP address has exceeded the rate limit.
    """
    now = time.time()
    if client_ip in rate_limits:
        rate_limits[client_ip] = [t for t in rate_limits[client_ip] if now - t < RATE_LIMIT_WINDOW]
        if len(rate_limits[client_ip]) >= RATE_LIMIT_MAX:
            return False
        rate_limits[client_ip].append(now)
    else:
        rate_limits[client_ip] = [now]
    return True


# ── Static Data ──
QUICK_TOPICS = [
    {"icon": "📋", "label": "Register to Vote", "query": "How do I register to vote in India? Walk me through the process step by step."},
    {"icon": "🪪", "label": "Voter ID Card", "query": "How do I get my Voter ID (EPIC) card? What documents do I need?"},
    {"icon": "🗓️", "label": "Key Deadlines", "query": "What are the important election deadlines I should know about?"},
    {"icon": "🗳️", "label": "EVM & Voting", "query": "How does the Electronic Voting Machine (EVM) work? How do I cast my vote?"},
    {"icon": "📍", "label": "Find Polling Booth", "query": "How do I find my polling booth and what should I bring on election day?"},
    {"icon": "✅", "label": "Election Day Guide", "query": "Walk me through what to expect on election day step by step"},
    {"icon": "📬", "label": "Postal Ballot", "query": "Who is eligible for postal ballot voting and how does it work?"},
    {"icon": "🏛️", "label": "How India Votes", "query": "Explain the Indian election system — Lok Sabha, Rajya Sabha, and state elections"},
]

ELECTION_TIMELINE = [
    {"phase": "Voter Registration", "icon": "📋", "desc": "Check eligibility (18+ citizen) and register via NVSP portal or Form 6. Get your EPIC (Voter ID) card."},
    {"phase": "Election Announcement", "icon": "📢", "desc": "Election Commission announces dates. Model Code of Conduct comes into effect immediately."},
    {"phase": "Candidate Nomination", "icon": "📝", "desc": "Candidates file nomination papers. Scrutiny and withdrawal period follows."},
    {"phase": "Campaign Period", "icon": "📣", "desc": "Candidates campaign in constituencies. Campaign must stop 48 hours before polling."},
    {"phase": "Polling Day", "icon": "⭐", "desc": "Voters cast ballots at designated polling booths using EVMs. VVPAT provides paper verification."},
    {"phase": "Vote Counting", "icon": "🔢", "desc": "EVMs are stored securely and counted on the designated counting day."},
    {"phase": "Results Declaration", "icon": "📊", "desc": "Election Commission declares results. Winning candidates receive certificates."},
    {"phase": "Government Formation", "icon": "🏛️", "desc": "Majority party/coalition forms government. Oath of office for elected representatives."},
]

QUIZ_QUESTIONS = [
    {
        "id": "registered",
        "question": "Are you registered as a voter?",
        "options": [
            {"value": "yes", "label": "Yes, I'm registered", "icon": "✅"},
            {"value": "no", "label": "No, not yet", "icon": "❌"},
            {"value": "unsure", "label": "I'm not sure", "icon": "🤔"}
        ]
    },
    {
        "id": "voter_id",
        "question": "Do you have a valid Voter ID (EPIC card)?",
        "options": [
            {"value": "yes", "label": "Yes, I have it", "icon": "🪪"},
            {"value": "no", "label": "No, I don't", "icon": "❌"},
            {"value": "applied", "label": "Applied, waiting", "icon": "⏳"}
        ]
    },
    {
        "id": "constituency",
        "question": "Do you know your constituency & polling booth?",
        "options": [
            {"value": "yes", "label": "Yes, I know both", "icon": "📍"},
            {"value": "partial", "label": "Constituency only", "icon": "🤷"},
            {"value": "no", "label": "No idea", "icon": "❌"}
        ]
    },
    {
        "id": "voted_before",
        "question": "Have you voted in an election before?",
        "options": [
            {"value": "yes", "label": "Yes, I have", "icon": "🗳️"},
            {"value": "no", "label": "No, first time", "icon": "🆕"},
        ]
    },
    {
        "id": "evm_knowledge",
        "question": "Do you know how to use an EVM?",
        "options": [
            {"value": "yes", "label": "Yes, confident", "icon": "💪"},
            {"value": "somewhat", "label": "Somewhat", "icon": "🤏"},
            {"value": "no", "label": "Need guidance", "icon": "📖"}
        ]
    },
    {
        "id": "rights_awareness",
        "question": "Are you aware of your rights as a voter?",
        "options": [
            {"value": "yes", "label": "Fully aware", "icon": "⚖️"},
            {"value": "somewhat", "label": "Know basics", "icon": "📝"},
            {"value": "no", "label": "Not really", "icon": "❓"}
        ]
    }
]


# ── Routes ──
@app.route("/")
def index():
    """Render the main application page."""
    return render_template(
        "index.html",
        quick_topics=QUICK_TOPICS,
        timeline=ELECTION_TIMELINE,
        quiz_questions=QUIZ_QUESTIONS,
        has_api_key=bool(GEMINI_API_KEY)
    )


@app.route("/api/chat", methods=["POST"])
def chat():  # pylint: disable=too-many-branches,too-many-statements
    """Handle chat interactions with the AI assistant."""
    client_ip = request.remote_addr
    if not check_rate_limit(client_ip):
        return jsonify({"error": "Too many requests. Please wait a moment."}), 429

    data = request.json
    user_message = data.get("message", "").strip()
    session_id = data.get("session_id", "default")

    if not user_message:
        return jsonify({"error": "Message is required"}), 400

    if len(user_message) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": f"Message too long. Max {MAX_MESSAGE_LENGTH} characters."}), 400

    if not GEMINI_API_KEY:
        return jsonify({"error": "API key not configured. Set GEMINI_API_KEY environment variable."}), 500

    try:
        m = get_model()
        if m is None:
            logging.error("AI model unavailable")
            return jsonify({"error": "AI model unavailable. Check API key."}), 500

        history = []
        if USE_FIRESTORE:
            # Persistent history from Firestore
            doc_ref = db.collection("chat_sessions").document(session_id)
            doc = doc_ref.get()
            if doc.exists:
                history = doc.to_dict().get("history", [])
        elif session_id in chat_sessions:
            # Fallback to memory history (not full chat object to be consistent)
            history = chat_sessions[session_id]

        # Start chat with history
        chat_obj = m.start_chat(history=history)
        response = chat_obj.send_message(user_message)

        # Update history
        new_history = [
            {"role": m.role, "parts": [p.text for p in m.parts]}
            for m in chat_obj.history
        ]

        if USE_FIRESTORE:
            db.collection("chat_sessions").document(session_id).set({
                "history": new_history,
                "last_updated": firestore.SERVER_TIMESTAMP,
                "client_ip": client_ip
            })
        else:
            chat_sessions[session_id] = new_history
            cleanup_sessions()

        logging.info(f"Chat successful for session {session_id}")
        return jsonify({"response": response.text, "session_id": session_id})

    except Exception as e:
        error_client.report_exception()
        error_msg = str(e)
        logging.error(f"Chat error: {error_msg}")
        if "API_KEY" in error_msg.upper() or "INVALID" in error_msg.upper():
            return jsonify({"error": "Invalid API key. Check GEMINI_API_KEY."}), 401
        if "QUOTA" in error_msg.upper() or "LIMIT" in error_msg.upper():
            return jsonify({"error": "API quota exceeded. Try again later."}), 429
        return jsonify({"error": f"An error occurred: {error_msg}"}), 500


@app.route("/api/clear", methods=["POST"])
def clear_chat():
    """Clear the chat history for a given session."""
    data = request.json
    session_id = data.get("session_id", "default")

    if USE_FIRESTORE:
        db.collection("chat_sessions").document(session_id).delete()
        logging.info(f"Session {session_id} deleted from Firestore")

    if session_id in chat_sessions:
        del chat_sessions[session_id]

    return jsonify({"status": "cleared"})


@app.route("/api/quiz-result", methods=["POST"])
def quiz_result():
    """Generate personalized voter action plan based on quiz answers."""
    data = request.json
    answers = data.get("answers", {})

    actions = []
    score = 0
    total = 6

    # Evaluate each answer
    if answers.get("registered") == "yes":
        score += 1
    else:
        actions.append({
            "icon": "📋", "title": "Register to Vote",
            "desc": "Visit nvsp.in or your nearest Electoral Registration Office. You need Form 6, age proof, address proof, and a passport photo.",
            "priority": "high"
        })

    if answers.get("voter_id") == "yes":
        score += 1
    elif answers.get("voter_id") == "applied":
        score += 0.5
        actions.append({
            "icon": "🪪", "title": "Track Your Voter ID",
            "desc": "Check status at voters.eci.gov.in or call Voter Helpline 1950.",
            "priority": "medium"
        })
    else:
        actions.append({
            "icon": "🪪", "title": "Apply for Voter ID (EPIC)",
            "desc": "Apply online at nvsp.in using Form 6. Need: age proof, address proof, passport photo. Takes 2-4 weeks.",
            "priority": "high"
        })

    if answers.get("constituency") == "yes":
        score += 1
    else:
        actions.append({
            "icon": "📍", "title": "Find Your Constituency & Booth",
            "desc": "Search at voters.eci.gov.in or use the Voter Helpline App with your EPIC number.",
            "priority": "medium"
        })

    if answers.get("voted_before") == "yes":
        score += 1
    else:
        actions.append({
            "icon": "🗳️", "title": "Learn the Voting Process",
            "desc": "Bring Voter ID → find your name → get inked → press button next to your candidate on EVM. Takes under 2 minutes!",
            "priority": "medium"
        })

    if answers.get("evm_knowledge") == "yes":
        score += 1
    elif answers.get("evm_knowledge") == "somewhat":
        score += 0.5
        actions.append({
            "icon": "🖥️", "title": "Practice with EVM",
            "desc": "Find your candidate's symbol, press the blue button. A beep confirms. Check VVPAT slip for verification.",
            "priority": "low"
        })
    else:
        actions.append({
            "icon": "🖥️", "title": "Understand the EVM",
            "desc": "EVM shows candidate names and symbols with blue buttons. Press the button, hear a beep, and VVPAT displays a slip for 7 seconds.",
            "priority": "medium"
        })

    if answers.get("rights_awareness") == "yes":
        score += 1
    elif answers.get("rights_awareness") == "somewhat":
        score += 0.5
        actions.append({
            "icon": "⚖️", "title": "Know All Your Rights",
            "desc": "Paid leave on polling day, NOTA option, secret ballot, right to assistance if disabled, right to challenge identity.",
            "priority": "low"
        })
    else:
        actions.append({
            "icon": "⚖️", "title": "Learn Your Voter Rights",
            "desc": "Rights include: secret ballot, paid leave, NOTA, accessibility assistance, complaint to ECI. No one can ask who you voted for.",
            "priority": "high"
        })

    readiness = int((score / total) * 100)
    if readiness >= 80:
        status = "voter_ready"
        message = "You're well-prepared to vote! 🎉"
    elif readiness >= 50:
        status = "almost_ready"
        message = "Almost there! A few more steps and you'll be fully ready. 💪"
    else:
        status = "needs_prep"
        message = "No worries — everyone starts somewhere! Follow these steps. 📋"

    # Optionally enhance with Gemini AI tip
    ai_tip = None
    if GEMINI_API_KEY and actions:
        try:
            m = get_model()
            if m:
                prompt = f"A voter scored {readiness}% readiness. Gaps: {', '.join([a['title'] for a in actions])}. Give ONE encouraging 2-sentence tip. Be warm, nonpartisan, specific."
                resp = m.generate_content(prompt)
                ai_tip = resp.text
        except Exception:
            pass

    return jsonify({
        "readiness": readiness,
        "status": status,
        "message": message,
        "actions": actions,
        "ai_tip": ai_tip,
        "score": score,
        "total": total
    })


@app.route("/api/quick-topics", methods=["GET"])
def get_quick_topics():
    """Return the list of quick topics."""
    return jsonify(QUICK_TOPICS)


@app.route("/api/timeline", methods=["GET"])
def get_timeline():
    """Return the election timeline phases."""
    return jsonify(ELECTION_TIMELINE)


@app.route("/health")
def health():
    """Return the health status of the application."""
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "ai_configured": bool(GEMINI_API_KEY)
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)
