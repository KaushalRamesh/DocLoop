# 🏥 ClawBot Symptom Checker

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-v0.116%2B-green?logo=fastapi)](https://fastapi.tiangolo.com/)
[![React 18+](https://img.shields.io/badge/React-18%2B-61DAFB?logo=react)](https://react.dev)
[![License MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A production-ready **multi-agent medical symptom checker** powered by **CrewAI**, **FastAPI**, and **React + TypeScript**.

Five specialised AI agents collaborate to extract symptoms, screen for emergencies, explain physiology, triage urgency, and recommend next steps — all backed by intelligent LLM APIs with voice support for Indian languages.

## ✨ Key Features

- 🤖 **Multi-Agent AI Pipeline** — Five specialized CrewAI agents working in harmony
- 🚨 **Emergency Red-Flag Detection** — Auto-detects critical health conditions
- 📊 **Smart Urgency Triage** — Classifies symptoms into HIGH/MEDIUM/LOW priority
- 🎤 **Voice Consultation** — Sarvam AI integration for Indian language support
- 🔒 **Enterprise Security** — Input sanitization, rate limiting, JWT auth scaffold
- 🌙 **Beautiful Dark Mode UI** — Modern React + TypeScript frontend
- ⚡ **Fast & Scalable** — FastAPI backend with Uvicorn on async
- 📱 **Mobile-Friendly** — Responsive design via Vite + Tailwind CSS

---

## Architecture

### Multi-Agent Processing Pipeline

```
User Input (React UI)
      │
      ▼
POST /analyze  (FastAPI)
  ├── Sanitise input (Bleach, 500-char cap)
  ├── Rate-limit check (10 req/min/IP)
  └── CrewAI Sequential Pipeline:
        1. ExtractionAgent   → symptoms list
        2. SafetyAgent       → red-flag / urgency check
        3. ExplanationAgent  → empathetic physiology (no diagnoses)
        4. TriageAgent       → HIGH / MEDIUM / LOW
        5. FollowUpAgent     → next steps + empathy message
              │
              ▼
       SymptomOutput (JSON) → React UI
```

### System Architecture Diagram

```mermaid
graph TB
    User["👤 User<br/>React UI<br/>Dark Mode"]
    
    Frontend["⚛️ Frontend<br/>React 18 + TypeScript<br/>Vite + Tailwind CSS"]
    
    API["🔌 FastAPI Backend<br/>Rate Limiting<br/>CORS & Security"]
    
    Sanitize["🛡️ Input Sanitization<br/>Bleach Clean<br/>500 char limit"]
    
    CrewAI["🤖 CrewAI Orchestrator<br/>Sequential Pipeline"]
    
    Agent1["📋 ExtractionAgent<br/>Parse symptoms"]
    Agent2["🚨 SafetyAgent<br/>Red-flag detection"]
    Agent3["📚 ExplanationAgent<br/>Physiology info"]
    Agent4["⚖️ TriageAgent<br/>Urgency level"]
    Agent5["💬 FollowUpAgent<br/>Next steps"]
    
    LLM["🧠 LLM APIs<br/>OpenAI-compatible<br/>or custom endpoint"]
    
    Cache["💾 Response Cache<br/>JSON output"]
    
    Display["📊 Result Display<br/>Symptoms, Urgency,<br/>Actions, Disclaimer"]
    
    User -->|Input symptom| Frontend
    Frontend -->|POST /analyze| API
    API --> Sanitize
    Sanitize --> CrewAI
    
    CrewAI --> Agent1
    Agent1 --> Agent2
    Agent2 --> Agent3
    Agent3 --> Agent4
    Agent4 --> Agent5
    
    Agent1 --> LLM
    Agent2 --> LLM
    Agent3 --> LLM
    Agent4 --> LLM
    Agent5 --> LLM
    
    Agent5 --> Cache
    Cache --> API
    API -->|JSON Response| Frontend
    Frontend --> Display
    Display -->|Visual feedback| User
```

### Urgency Decision Flow

```mermaid
graph TD
    Input["Analyze Symptoms"]
    
    RedFlag{Red-Flag<br/>Detected?}
    
    HIGH["🚨 HIGH URGENCY<br/>Call Emergency"]
    
    Severity{Severity<br/>Level?}
    
    MEDIUM["⚠️ MEDIUM<br/>See doctor<br/>24-48 hours"]
    
    LOW["✅ LOW<br/>Self-care<br/>Monitor"]
    
    Input --> RedFlag
    
    RedFlag -->|Yes| HIGH
    RedFlag -->|No| Severity
    
    Severity -->|Concerning| MEDIUM
    Severity -->|Mild| LOW
```

---

## Folder Structure

```
docloop/
├── backend/
│   ├── api.py           # FastAPI app + /analyze endpoint
│   ├── crewflow.py      # CrewAI orchestration + output parsing
│   ├── agents.py        # Five CrewAI agent definitions
│   ├── tasks.py         # Five CrewAI task definitions
│   ├── models.py        # Pydantic SymptomInput / SymptomOutput
│   ├── safety.py        # Bleach sanitisation + red-flag detection
│   ├── security.py      # JWT auth scaffold (optional)
│   ├── agents.py        # Multi-agent LLM API client
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.tsx            # Main UI component
    │   ├── main.tsx           # React 18 entry point
    │   ├── index.css          # Global styles (dark-mode, animations)
    │   ├── types.ts           # Shared TypeScript types
    │   ├── api.ts             # Axios API client
    │   └── hooks/
    │       └── useAnalyze.ts  # Custom hook (state management)
    ├── index.html
    ├── package.json
    ├── tsconfig.json
    ├── tsconfig.node.json
    └── vite.config.ts         # Vite + /api proxy
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python 3.11+, FastAPI, CrewAI, LangChain |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS |
| **AI/LLM** | OpenAI-compatible APIs, Sarvam AI (voice) |
| **Security** | python-jose, bleach, slowapi (rate limiting) |
| **Tools** | Docker-ready, environment-based config, async support |

### Tech Stack Relationships

```mermaid
graph LR
    UI["React 18<br/>TypeScript<br/>Vite"]
    
    MW["FastAPI<br/>Uvicorn<br/>ASGI"]
    
    AI["CrewAI<br/>LangChain<br/>Multi-Agent"]
    
    LLM["LLM APIs<br/>OpenAI<br/>Compatibility"]
    
    Voice["Sarvam AI<br/>Voice Input/Output<br/>Indian Languages"]
    
    SEC["Security<br/>python-jose<br/>bleach<br/>slowapi"]
    
    DB["Config & Logs<br/>Environment<br/>Variables<br/>JSON"]
    
    UI -->|REST/Axios| MW
    MW -->|Orchestrates| AI
    AI -->|Queries| LLM
    Voice -->|Supplement| AI
    SEC -->|Protects| MW
    MW -->|Stores| DB
    AI -->|Uses| DB
```

## Prerequisites

| Tool    | Version   |
|---------|-----------|
| Python  | 3.11+     |
| Node.js | 18+       |
| npm     | 9+        |

---

## Setup

### 1 — Clone / open the project

```bash
cd clawbot-symptom-checker
```

### 2 — Create environment variables

```bash
cp .env.example backend/.env
# then edit backend/.env with your real keys
```

`.env` contents:

```env
CLAWBOT_URL=https://your-clawbot-endpoint/v1/chat/completions
CLAWBOT_KEY=your-secret-api-key

# Optional JWT (not enforced by default)
JWT_SECRET_KEY=change-me-in-production
JWT_EXPIRE_MINUTES=60
```

### 3 — Install backend dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4 — Install frontend dependencies

```bash
cd ../frontend
npm install
```

---

## Running Locally

### Start the backend (terminal 1)

```bash
cd backend
source .venv/bin/activate
uvicorn api:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### Start the frontend (terminal 2)

```bash
cd frontend
npm run dev
```

Open: **http://localhost:5173**

---

## API Reference

### `POST /analyze`

**Request**

```json
{ "text": "I have a splitting headache and feel nauseous" }
```

**Response**

```json
{
  "symptoms": ["headache", "nausea"],
  "explanation": "When the body experiences stress or vascular changes...",
  "urgency": "MEDIUM",
  "action": "Rest in a quiet, dark room. Stay hydrated. See your GP if symptoms persist beyond 48 hours.",
  "empathy_message": "We understand this feels concerning. You're taking the right step by checking.",
  "disclaimer": "This tool is for informational purposes only..."
}
```

**Rate limit:** 10 requests / minute per IP

### `GET /health`

Returns `{"status": "ok"}` — useful for liveness probes.

---

## Security

| Layer            | Implementation                                      |
|------------------|-----------------------------------------------------|
| Input sanitise   | `bleach.clean()` strips all HTML/JS tags            |
| Length cap       | 500 characters maximum                              |
| Rate limiting    | SlowAPI — 10 req/min per IP on `/analyze`           |
| CORS             | Restricted to `http://localhost:5173` (dev)         |
| Auth scaffold    | JWT via python-jose (`security.py`) — opt-in        |
| No hardcoded keys| All secrets via environment variables               |

---

## Urgency Levels

| Level  | Meaning                              | Action                             |
|--------|--------------------------------------|------------------------------------|
| 🚨 HIGH   | Red-flag emergency symptoms detected | Call emergency services immediately |
| ⚠️ MEDIUM | Concerning but non-immediate         | See a doctor within 24–48 hours    |
| ✅ LOW    | Mild, manageable symptoms            | Self-care + monitor                |

**Red-flag phrases that auto-trigger HIGH urgency:**
chest pain, shortness of breath, unconscious, severe bleeding, confusion, cannot walk, seizure, stroke, heart attack, unresponsive.

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: crewai` | Activate venv: `.venv\Scripts\activate` then run `pip install -r requirements.txt` |
| CORS errors from frontend | Verify backend CORS allows frontend URL (default: `http://localhost:5173`) |
| Port 8000/5173 already in use | Change port: `uvicorn api:app --port 8001` or `npm run dev -- --port 5174` |
| Sarvam voice not working | Ensure `SARVAM_API_KEY` is set in `.env` with valid credentials |
| Rate limit errors | Adjust `ANALYZE_RATE_LIMIT` in `.env` (default: `10/minute`) |

---

## 📄 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m "Add amazing feature"`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

**Code Style:** PEP 8 (Python), ESLint + Prettier (TypeScript/React)

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **CrewAI** — Multi-agent orchestration framework
- **FastAPI** — Modern async web framework
- **React + TypeScript** — Modern frontend development
- **Sarvam AI** — Voice AI for Indian languages

---

## Disclaimer

> This application is for **informational purposes only** and does not constitute medical advice.  
> Always consult a qualified healthcare professional for diagnosis and treatment.

---
