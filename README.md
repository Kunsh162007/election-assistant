# 🗳️ ElectoGuide — AI-Powered Election Assistant

> **GDG Prompt Wars Submission (Virtual Track)** | Built with Google Gemini 2.0 Flash + Google Cloud Run

[![Deploy to Cloud Run](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run)

---

## 📌 Chosen Vertical

**Civic Education & Democratic Participation (India Focus)**

ElectoGuide helps Indian citizens — especially first-time voters — understand the election process from start to finish in a friendly, interactive, and nonpartisan way.

---

## 🧩 What It Does

ElectoGuide is a conversational AI assistant powered by **Google Gemini 2.0 Flash** that answers questions about:

| Feature | Description |
|---|---|
| **Voter Readiness Quiz** | Interactive quiz that generates a personalized action plan for voters |
| **State-Aware Chat** | Ask about voter registration, EPIC cards, polling booths, and EVMs |
| **Live Election Timeline** | Visual guide to the typical Indian election cycle |
| **Export to PDF** | Save your personalized voting guide or chat history |
| **Dark Mode** | Accessible, responsive, glassmorphism UI |

---

## 🏗️ Architecture & Approach

```
User Browser
     │
     ▼
Flask Web App (Python)
     │
     ├── /                 → Renders interactive UI (HTML/CSS/JS)
     ├── /api/chat         → Proxies user messages to Gemini AI
     ├── /api/quiz-result  → Generates personalized voter action plan
     └── /health           → Health check endpoint
     │
     ▼
 ┌─────────────────────────────────────────────────────────┐
 │                  Google Cloud Services                   │
 ├───────────┬───────────────┬─────────────┬───────────────┤
 │  Gemini   │   Firestore   │   Logging   │ Error Report  │
 │  (AI)     │ (Persistence) │ (Audit)     │ (Crashes)     │
 └───────────┴───────────────┴─────────────┴───────────────┘
```

### Key Design Decisions

1. **Voter Readiness Quiz** — Turns a passive chatbot into an actionable tool. Users get a personalized voter checklist.
2. **Stateful chat sessions** — Each browser session maintains conversation history using an LRU cache to prevent memory leaks.
3. **Backend Hardening** — Implemented rate limiting, input validation, and secure session management.
4. **Visual Polish** — Glassmorphism UI, dark mode support, and interactive scroll animations for a premium feel.
5. **Offline Support** — Graceful degradation with an offline banner if the user loses connectivity.

---

| Service | Usage |
|---|---|
| **Google Gemini 2.5 Flash** | Core AI model for conversational responses and quiz tips |
| **Google Cloud Run** | Serverless container hosting — scales to zero when idle |
| **Google Cloud Firestore** | Persistent storage for chat sessions and user state |
| **Google Cloud Logging** | Centralized structured logging for audit and debugging |
| **Google Cloud Error Reporting** | Real-time crash and error tracking |
| **Google Artifact Registry** | Docker image storage for deployment |

---

## 🧪 Testing & Quality Assurance

ElectoGuide includes a comprehensive test suite using **pytest** and **pytest-mock**.

```bash
# Run tests
python -m pytest tests/
```

Test coverage includes:
- **API Endpoints**: Validation of all REST routes and response formats.
- **AI Logic**: Mocked Gemini interactions to verify prompt handling.
- **Voter Quiz**: Verification of readiness score calculations and action plan generation.
- **Persistence**: Verification of Firestore and memory-fallback session management.

---

## ⚙️ Local Development

### Prerequisites
- Python 3.11+
- A [Google AI Studio API Key](https://aistudio.google.com/app/apikey) (free)

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/Kunsh162007/election-assistant.git
cd election-assistant

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your API key
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# 5. Run the app
python app.py
```

Open [http://localhost:8080](http://localhost:8080) in your browser.

---

## 🐳 Deploy to Google Cloud Run

### Option A — gcloud CLI (Recommended)

```bash
# Authenticate
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# Build and deploy in one step
gcloud run deploy election-assistant \
  --source . \
  --region asia-south1 \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY="your_api_key_here"
```

---

## 📁 Project Structure

```
election-assistant/
├── app.py                 # Flask backend + Gemini integration + Rate Limiting
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container config for Cloud Run
├── .env.example           # Environment variables template
├── .gitignore
├── .dockerignore
├── README.md
├── templates/
│   └── index.html         # Main UI template (Chat, Quiz, Timeline)
└── static/
    ├── style.css          # Glassmorphism design system + Dark Mode
    └── script.js          # Chat logic, Quiz engine, Markdown rendering
```

---

## 🔒 Security & Assumptions

- **API key is stored in `.env`** — Never hardcoded or committed.
- **Non-root Docker user** — Runs as `appuser` inside the container.
- **Rate Limiting** — In-memory rate limiting prevents abuse (20 requests/minute per IP).
- **Session Cleanup** — LRU cache eviction keeps memory usage stable.
- **Input Validation** — Client and server-side length limits (2000 chars) prevent payload attacks.

---

## 🎨 Design Philosophy

The UI follows a **civic editorial aesthetic** — deep navy + gold inspired by official government documents, enhanced with modern **glassmorphism** and subtle animations.

- **Playfair Display (serif)** for headings — authority and tradition
- **DM Sans** for body text — modern and readable
- **Fully Responsive** for mobile voters checking the app on the go
- **Accessible** with keyboard navigation support, focus rings, and dark mode.

---

## 📝 License

MIT License — free to use and adapt for civic education purposes.

---

*Built with ❤️ for GDG Prompt Wars 2026 — making democracy more accessible, one question at a time.*
