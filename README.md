# 🗳️ ElectoGuide — AI-Powered Election Assistant

> **GDG Prompt Wars Submission** | Built with Google Gemini AI + Google Cloud Run

[![Deploy to Cloud Run](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run)

---

## 📌 Chosen Vertical

**Civic Education & Democratic Participation**

ElectoGuide helps citizens — especially first-time voters — understand the election process from start to finish in a friendly, interactive, and nonpartisan way.

---

## 🧩 What It Does

ElectoGuide is a conversational AI assistant powered by **Google Gemini 1.5 Flash** that answers questions about:

| Topic | Examples |
|---|---|
| 🗂️ Voter Registration | Eligibility, deadlines, how to register, update registration |
| 🗓️ Election Timelines | Key dates, phases from registration to certification |
| 🗳️ Voting Methods | In-person, early voting, mail-in / absentee ballots |
| 📄 Ballot Understanding | How to read ballots, measures, propositions |
| 📍 Polling Places | How to find your voting location, what to bring |
| ✅ Election Day | Step-by-step guide for what to expect |
| 🔢 Vote Counting | How ballots are counted and results certified |
| 🏛️ Post-Election | Certification, transition, recounts |

---

## 🏗️ Architecture & Approach

```
User Browser
     │
     ▼
Flask Web App (Python)
     │
     ├── /           → Renders interactive UI (HTML/CSS/JS)
     ├── /api/chat   → Proxies user messages to Gemini AI
     ├── /api/timeline → Returns election phase data
     └── /health     → Health check for Cloud Run
     │
     ▼
Google Gemini 1.5 Flash API
(Nonpartisan civic education system prompt)
```

### Key Design Decisions

1. **Stateful chat sessions** — each browser session maintains conversation history so follow-up questions work naturally
2. **Nonpartisan system prompt** — Gemini is instructed to never endorse candidates or parties
3. **Quick topic chips** — pre-built common questions lower the barrier for users unfamiliar with voting
4. **Visual election timeline** — illustrates the full cycle from registration to inauguration
5. **Markdown rendering** — bot responses with lists, headers, and bold text render cleanly

---

## 🚀 Google Services Used

| Service | Usage |
|---|---|
| **Google Gemini 1.5 Flash** | Core AI model for conversational responses |
| **Google Cloud Run** | Serverless container hosting — scales to zero when idle |
| **Google Artifact Registry** | Docker image storage for deployment |

---

## ⚙️ Local Development

### Prerequisites
- Python 3.11+
- A [Google AI Studio API Key](https://aistudio.google.com/app/apikey) (free)

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/election-assistant.git
cd election-assistant

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your API key
export GEMINI_API_KEY="your_api_key_here"
# Windows: set GEMINI_API_KEY=your_api_key_here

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
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY="your_api_key_here"
```

### Option B — Docker + Cloud Run

```bash
# Build image
docker build -t gcr.io/YOUR_PROJECT_ID/election-assistant .

# Push to Artifact Registry
docker push gcr.io/YOUR_PROJECT_ID/election-assistant

# Deploy
gcloud run deploy election-assistant \
  --image gcr.io/YOUR_PROJECT_ID/election-assistant \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY="your_api_key_here"
```

---

## 📁 Project Structure

```
election-assistant/
├── app.py                 # Flask backend + Gemini integration
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container config for Cloud Run
├── .gitignore
├── README.md
├── templates/
│   └── index.html         # Main UI template
└── static/
    ├── style.css          # Civic editorial design system
    └── script.js          # Chat logic, markdown rendering, SPA navigation
```

---

## 🔒 Security & Assumptions

- **API key is stored as an environment variable** — never hardcoded or committed
- **Non-root Docker user** — runs as `appuser` inside the container
- **No PII collected** — session IDs are random, no user data is persisted
- **Rate limiting** is handled by Cloud Run concurrency settings
- The assistant provides **general civic information** only. Users are advised to verify deadlines with official sources (state/national election authorities)
- This app assumes a general audience; for a production deployment, location-specific data (state/country APIs) would be integrated

---

## 🎨 Design Philosophy

The UI follows a **civic editorial aesthetic** — deep navy + gold inspired by official government documents and democratic institutions. The design is intentionally trustworthy and clean, prioritizing readability and accessibility.

- Playfair Display (serif) for headings — authority and tradition
- DM Sans for body text — modern and readable
- Responsive for mobile voters checking the app on the go
- Keyboard accessible (Enter to send, Tab navigation)

---

## 📝 License

MIT License — free to use and adapt for civic education purposes.

---

*Built with ❤️ for GDG Prompt Wars — making democracy more accessible, one question at a time.*
