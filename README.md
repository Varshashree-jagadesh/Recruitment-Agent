# 🎯 RecruitIQ — AI Recruitment Agent

Full-stack AI recruitment platform with resume screening, conversational AI, video interviews, and Airtable ATS integration.

---

## Project Structure

```
recruitment_agent/
├── main.py                        # Streamlit app (4 tabs)
├── bias_detector.py               # JD bias detection
├── matcher.py                     # Semantic similarity
├── matching_engine.py             # Batch screening orchestrator
├── ranking_engine.py              # Score computation
├── resume_parser.py               # PDF text extraction
├── skill_extractor.py             # Skill detection + expansion
├── requirements.txt
├── agents/
│   ├── screening_agent.py         # Resume parse + skill extract
│   ├── ranking_agent.py           # Score + verdict
│   ├── outreach_agent.py          # Email generation
│   ├── ats_agent.py               # ✨ Airtable ATS integration
│   ├── chat_agent.py              # ✨ Conversational AI (Olivia)
│   └── video_agent.py             # ✨ Async video + Whisper transcription
└── utils/
    └── skill_graph.py             # 60+ skill synonyms map
```

---

## Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download spaCy model
python -m spacy download en_core_web_sm

# 4. Run the app
streamlit run main.py
```

---

## Features

### Tab 1 — Resume Screening
- Upload multiple PDFs
- Skill extraction + semantic matching
- Ranked table with score breakdown
- Auto-generated outreach emails

### Tab 2 — AI Chat Interview (Olivia)
- 8-question structured pre-screening
- Powered by Claude (Anthropic API) or rule-based fallback
- Generates recruiter summary at the end
- Requires: Anthropic API key (free tier available)

### Tab 3 — Video Screening
- Candidate uploads video answers per question
- Transcribed locally using OpenAI Whisper (free, runs on CPU)
- AI scores each answer for relevance, depth, communication
- Generates overall video report

### Tab 4 — Airtable ATS
- One-click push of all screened candidates
- Includes score, verdict, skills, email, chat summary
- Live fetch to see your full ATS pipeline
- Requires: Free Airtable account + API token

---

## API Keys Needed (all optional)

| Key | Used For | Free? |
|---|---|---|
| Anthropic API | AI chatbot (Olivia) | Free tier at console.anthropic.com |
| Airtable API | ATS push/fetch | Free at airtable.com/create/tokens |

---

## Troubleshooting

**`ModuleNotFoundError: sentence_transformers`**
```bash
pip install sentence-transformers==2.7.0 transformers==4.40.0
```

**`NameError: nn is not defined`** (Python 3.10 issue)
```bash
pip install sentence-transformers==2.7.0 transformers==4.40.0 torch==2.2.0
```

**Whisper not transcribing**
```bash
pip install openai-whisper
```
