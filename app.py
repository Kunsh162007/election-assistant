import os
import json
from flask import Flask, render_template, request, jsonify, Response, stream_with_context
import google.generativeai as genai
from datetime import datetime

app = Flask(__name__)

# Configure Gemini
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
genai.configure(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """You are ElectoGuide, a friendly and knowledgeable assistant specializing in explaining
election processes, voter rights, and democratic participation. You help citizens understand:

- Voter registration: how to register, eligibility, deadlines, and updating registration
- Election types: general, primary, midterm, local, special elections
- Voting methods: in-person, early voting, absentee/mail-in voting
- Ballot understanding: how to read and fill ballots, ballot measures, propositions
- Election timelines: key dates, deadlines, and what happens before/during/after elections
- Polling places: how to find your polling station, what to bring (ID requirements vary by state/country)
- Election officials and oversight: who runs elections, how they ensure fairness
- Electoral systems: how votes are counted, electoral college (US), proportional representation, etc.
- Post-election process: certification, recounts, transition of power
- Civic rights and protections: voter rights, non-partisan information

You provide clear, accurate, nonpartisan information. You never endorse any candidate, party, or political position.
You are encouraging about civic participation and make the process feel accessible to everyone, including first-time voters.

When answering, use emojis sparingly to make content friendlier. Structure complex answers with clear sections.
Keep responses concise but complete. If a question requires location-specific info, ask the user their country/state.
Always emphasize that official government sources should be checked for the most current deadlines.

Current date: """ + datetime.now().strftime("%B %d, %Y")

model = genai.GenerativeModel(
    model_name="gemini-1.5-flash",
    system_instruction=SYSTEM_PROMPT
)

# Store chat sessions in memory (in production use Redis/Firestore)
chat_sessions = {}

QUICK_TOPICS = [
    {"icon": "📋", "label": "Register to Vote", "query": "How do I register to vote and what are the requirements?"},
    {"icon": "🗓️", "label": "Key Deadlines", "query": "What are the important election deadlines I should know?"},
    {"icon": "🗳️", "label": "Voting Methods", "query": "What are my options for how to cast my vote?"},
    {"icon": "📍", "label": "Find Polling Place", "query": "How do I find my polling place or voting location?"},
    {"icon": "📄", "label": "Understand My Ballot", "query": "How do I read and understand my ballot?"},
    {"icon": "✅", "label": "Election Day Guide", "query": "Walk me through what to expect on election day step by step"},
    {"icon": "📬", "label": "Mail-in Voting", "query": "How does mail-in or absentee voting work?"},
    {"icon": "🔄", "label": "After the Election", "query": "What happens after the election? How are results certified?"},
]

ELECTION_TIMELINE = [
    {"phase": "Registration Period", "icon": "📋", "desc": "Check eligibility and register to vote. Update existing registration if you've moved."},
    {"phase": "Candidate Filing", "icon": "📝", "desc": "Candidates officially declare and file paperwork to appear on the ballot."},
    {"phase": "Primary Elections", "icon": "🗳️", "desc": "Parties select their candidates through primary or caucus voting."},
    {"phase": "Early Voting Opens", "icon": "🕐", "desc": "Many jurisdictions allow in-person voting weeks before Election Day."},
    {"phase": "Absentee Deadline", "icon": "📬", "desc": "Last day to request and return mail-in or absentee ballots."},
    {"phase": "Election Day", "icon": "⭐", "desc": "The main voting day. Polls open in the morning and close in the evening."},
    {"phase": "Vote Counting", "icon": "🔢", "desc": "Officials count all ballots, including mail-in votes received by deadline."},
    {"phase": "Certification", "icon": "✅", "desc": "Results are certified by election officials after all votes are verified."},
    {"phase": "Transition / Inauguration", "icon": "🏛️", "desc": "Elected officials take office and power is transferred."},
]


@app.route("/")
def index():
    return render_template("index.html", quick_topics=QUICK_TOPICS, timeline=ELECTION_TIMELINE)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "").strip()
    session_id = data.get("session_id", "default")

    if not user_message:
        return jsonify({"error": "Message is required"}), 400

    if not GEMINI_API_KEY:
        return jsonify({"error": "API key not configured. Please set GEMINI_API_KEY environment variable."}), 500

    try:
        # Get or create chat session
        if session_id not in chat_sessions:
            chat_sessions[session_id] = model.start_chat(history=[])

        chat = chat_sessions[session_id]
        response = chat.send_message(user_message)

        return jsonify({
            "response": response.text,
            "session_id": session_id
        })

    except Exception as e:
        error_msg = str(e)
        if "API_KEY" in error_msg.upper() or "INVALID" in error_msg.upper():
            return jsonify({"error": "Invalid API key. Please check your GEMINI_API_KEY."}), 401
        return jsonify({"error": f"An error occurred: {error_msg}"}), 500


@app.route("/api/quick-topics", methods=["GET"])
def get_quick_topics():
    return jsonify(QUICK_TOPICS)


@app.route("/api/timeline", methods=["GET"])
def get_timeline():
    return jsonify(ELECTION_TIMELINE)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)
