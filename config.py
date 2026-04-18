"""
config.py — Central configuration for RecruitIQ
------------------------------------------------
All API keys and settings live here.
Never commit real keys to version control — use environment variables
or a .env file in production.

HOW TO GET YOUR FREE GROQ KEY:
1. Go to https://console.groq.com
2. Sign up (no credit card needed)
3. Click "API Keys" → "Create API Key"
4. Paste it below as GROQ_API_KEY

HOW TO GET YOUR FREE AIRTABLE KEY:
1. Go to https://airtable.com → sign up free
2. Go to https://airtable.com/create/tokens
3. Create token with scopes: data.records:read, data.records:write, schema.bases:read
4. Paste below as AIRTABLE_API_KEY
5. Open your base → copy the app... ID from the URL → paste as AIRTABLE_BASE_ID
"""

import os

# ── Groq API (Free — https://console.groq.com) ────────────────────────────────
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "your-groq-api-key-here")   # Get from https://console.groq.com → API Keys
GROQ_MODEL   = "llama3-8b-8192"   # Free model — fast and capable

# ── Airtable ATS (Free — https://airtable.com) ───────────────────────────────
AIRTABLE_API_KEY = "Your Airtable API Key here"   # Get from https://airtable.com/create/tokens
AIRTABLE_BASE_ID = "Your Airtable Base ID here"   # Copy from the URL of your Airtable base
AIRTABLE_TABLE   = "Candidates"

# ── Gmail SMTP (Free — sends real emails) ────────────────────────────────────
# Use a Gmail App Password — NOT your regular Gmail password
# Get one at: myaccount.google.com → Security → App Passwords
SMTP_SENDER_EMAIL = os.environ.get("SMTP_SENDER_EMAIL", "")   # e.g. yourname@gmail.com
SMTP_PASSWORD     = os.environ.get("SMTP_PASSWORD",     "")   # 16-char App Password


# ── App settings ──────────────────────────────────────────────────────────────
RECRUITER_NAME = "The Recruiting Team"
APP_TITLE      = "RecruitIQ"
