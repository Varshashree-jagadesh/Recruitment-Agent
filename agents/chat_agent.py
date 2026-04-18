"""
Conversational AI Agent — powered by Groq (Free)
-------------------------------------------------
Uses Groq's free LLaMA 3 API for fast, intelligent candidate screening.
Falls back to rule-based responses if the API call fails.

Get your free Groq key at: https://console.groq.com
"""

import requests
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import GROQ_API_KEY, GROQ_MODEL

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

SCREENING_QUESTIONS = [
    "What is your full name?",
    "What is your current location, and are you open to relocation?",
    "What is your expected salary range?",
    "How many years of relevant experience do you have?",
    "Are you currently employed? If yes, what is your notice period?",
    "Why are you interested in this role?",
    "Describe a recent technical challenge you solved.",
    "Do you have any questions about the role or company?",
]


def _call_groq(messages: list, system: str) -> str:
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [{"role": "system", "content": system}] + messages,
        "max_tokens": 300,
        "temperature": 0.7,
    }
    resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=20)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def build_system_prompt(jd: str, candidate_name: str = "") -> str:
    name_line = f"The candidate's name is {candidate_name}." if candidate_name else ""
    return f"""You are Olivia, a friendly and professional AI recruitment assistant for RecruitIQ.
Your job is to conduct a structured pre-screening interview with job candidates.
{name_line}

Job Description:
{jd}

Guidelines:
- Be warm, concise, and professional.
- Ask ONE question at a time. Never ask multiple questions together.
- After the candidate answers, acknowledge briefly, then move to the next question.
- If asked about the role, answer based on the job description above.
- When all screening questions are done, thank the candidate warmly and say the recruiter will follow up within 2-3 business days.
- Keep every response under 80 words.

Screening questions (ask in order):
{chr(10).join(f'{i+1}. {q}' for i, q in enumerate(SCREENING_QUESTIONS))}
"""


def get_opening_message(candidate_name: str = "") -> str:
    name = f", {candidate_name}" if candidate_name else ""
    return (
        f"Hi{name}! I'm Olivia, your AI recruitment assistant. "
        f"I'll be conducting a quick pre-screening — just 8 short questions, about 5 minutes. "
        f"Ready? Let's go!\n\n**{SCREENING_QUESTIONS[0]}**"
    )


def chat_reply(conversation: list, jd: str, candidate_name: str = "") -> str:
    system = build_system_prompt(jd, candidate_name)
    try:
        return _call_groq(conversation, system)
    except requests.exceptions.HTTPError as e:
        if hasattr(e, 'response') and e.response.status_code == 429:
            return "I'm a little busy right now — please resend your message in a moment!"
        return _rule_based_fallback(conversation)
    except Exception:
        return _rule_based_fallback(conversation)


def _rule_based_fallback(conversation: list) -> str:
    answered = sum(1 for m in conversation if m["role"] == "assistant") - 1
    idx = min(answered + 1, len(SCREENING_QUESTIONS) - 1)
    if answered >= len(SCREENING_QUESTIONS) - 1:
        return (
            "Thank you so much for your time today! "
            "Our recruiting team will review your responses and be in touch within 2-3 business days. "
            "Best of luck!"
        )
    return f"Thanks for sharing! Next question:\n\n**{SCREENING_QUESTIONS[idx]}**"


def summarise_chat(conversation: list) -> str:
    if not conversation:
        return "No conversation recorded."
    transcript = "\n".join(
        f"{'Candidate' if m['role']=='user' else 'Olivia'}: {m['content']}"
        for m in conversation
    )
    system = "You are an expert recruitment analyst. Write concise professional recruiter briefs."
    messages = [{"role": "user", "content": (
        "Summarise the following pre-screening conversation into a 4-5 sentence recruiter brief. "
        "Include: candidate name, location, salary expectation, experience, notice period, "
        "motivation, and any notable strengths or concerns.\n\nTRANSCRIPT:\n" + transcript
    )}]
    try:
        return _call_groq(messages, system)
    except Exception as e:
        return f"Summary unavailable ({e}).\n\nTranscript:\n{transcript[:600]}"
