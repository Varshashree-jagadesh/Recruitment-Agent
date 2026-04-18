"""
Video Screening Agent
----------------------
Handles async video interview submissions:
  - Stores uploaded video files
  - Transcribes audio using OpenAI Whisper (local, free) or AssemblyAI API
  - Scores responses using keyword/semantic analysis
  - Returns transcript + video assessment summary

No external paid service required — uses local Whisper model by default.
"""

import os
import io
import json
import tempfile
import requests
from pathlib import Path
from datetime import datetime


# ── Video questions shown to the candidate ────────────────────────────────────
VIDEO_QUESTIONS = [
    "Please introduce yourself and give a brief overview of your background.",
    "Why are you interested in this specific role?",
    "Describe a challenging project you worked on and how you handled it.",
    "What are your key technical strengths relevant to this position?",
    "Where do you see yourself professionally in the next 3 years?",
]


def get_video_questions() -> list[str]:
    return VIDEO_QUESTIONS


def save_video(video_file, candidate_name: str, output_dir: str = "video_submissions") -> str:
    """
    Save an uploaded video file to disk.

    Args:
        video_file:     Streamlit UploadedFile object
        candidate_name: Used to name the file
        output_dir:     Directory to save into

    Returns:
        Path to the saved file.
    """
    os.makedirs(output_dir, exist_ok=True)
    safe_name = "".join(c if c.isalnum() else "_" for c in candidate_name)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ext = Path(video_file.name).suffix or ".webm"
    filepath = os.path.join(output_dir, f"{safe_name}_{timestamp}{ext}")

    with open(filepath, "wb") as f:
        f.write(video_file.read())

    return filepath


def transcribe_with_whisper(video_path: str) -> str:
    """
    Transcribe a video/audio file using local OpenAI Whisper.
    Requires: pip install openai-whisper

    Returns transcript text or error message.
    """
    try:
        import whisper
        model = whisper.load_model("base")   # ~140MB, runs on CPU
        result = model.transcribe(video_path)
        return result.get("text", "").strip()
    except ImportError:
        return "[Whisper not installed. Run: pip install openai-whisper]"
    except Exception as e:
        return f"[Transcription error: {e}]"


def transcribe_with_assemblyai(video_path: str, api_key: str) -> str:
    """
    Transcribe using AssemblyAI API (free tier: 5 hours/month).
    AssemblyAI free tier: https://www.assemblyai.com/

    Returns transcript text or error message.
    """
    headers = {"authorization": api_key}

    # 1. Upload the file
    try:
        with open(video_path, "rb") as f:
            upload_resp = requests.post(
                "https://api.assemblyai.com/v2/upload",
                headers=headers,
                data=f,
                timeout=60,
            )
        upload_resp.raise_for_status()
        audio_url = upload_resp.json()["upload_url"]
    except Exception as e:
        return f"[Upload error: {e}]"

    # 2. Request transcription
    try:
        transcript_resp = requests.post(
            "https://api.assemblyai.com/v2/transcript",
            headers={**headers, "content-type": "application/json"},
            json={"audio_url": audio_url},
            timeout=20,
        )
        transcript_resp.raise_for_status()
        transcript_id = transcript_resp.json()["id"]
    except Exception as e:
        return f"[Transcription request error: {e}]"

    # 3. Poll for result
    import time
    polling_url = f"https://api.assemblyai.com/v2/transcript/{transcript_id}"
    for _ in range(60):   # max 5 minutes
        time.sleep(5)
        try:
            poll_resp = requests.get(polling_url, headers=headers, timeout=10)
            poll_resp.raise_for_status()
            data = poll_resp.json()
            if data["status"] == "completed":
                return data.get("text", "")
            elif data["status"] == "error":
                return f"[AssemblyAI error: {data.get('error')}]"
        except Exception:
            continue

    return "[Transcription timed out]"


def assess_video_response(transcript: str, jd: str, question: str) -> dict:
    """
    Score a single video answer against the JD and question.
    Rule-based scoring — works without any API key.

    Returns dict with score (0-100), flags, and feedback.
    """
    if not transcript or transcript.startswith("["):
        return {"score": 0, "feedback": "No transcript available.", "flags": []}

    text = transcript.lower()
    word_count = len(transcript.split())
    flags = []
    score = 50  # baseline

    # Length check
    if word_count < 20:
        score -= 20
        flags.append("Response too short")
    elif word_count > 300:
        score += 10

    # Relevance — check JD keywords appear in answer
    jd_words = set(jd.lower().split())
    answer_words = set(text.split())
    overlap = len(jd_words & answer_words)
    relevance_bonus = min(overlap * 2, 25)
    score += relevance_bonus

    # Positive language
    positive = ["experience", "built", "led", "achieved", "improved", "solved", "delivered"]
    for word in positive:
        if word in text:
            score += 3

    # Red flags
    filler_heavy = text.count("um") + text.count("uh") + text.count("like") > 10
    if filler_heavy:
        flags.append("High filler word usage")
        score -= 10

    score = max(0, min(100, score))

    feedback = []
    if score >= 75:
        feedback.append("Strong, relevant response.")
    elif score >= 50:
        feedback.append("Adequate response with room for improvement.")
    else:
        feedback.append("Response lacks depth or relevance.")

    if flags:
        feedback.append(f"Flags: {', '.join(flags)}")

    return {
        "score": score,
        "feedback": " ".join(feedback),
        "flags": flags,
        "word_count": word_count,
    }


def generate_video_report(
    responses: list[dict],
    candidate_name: str,
) -> dict:
    """
    Aggregate all video question responses into a final video report.

    Args:
        responses: List of dicts with keys: question, transcript, assessment
        candidate_name: Candidate's name

    Returns:
        Report dict with overall score, per-question breakdown, and summary.
    """
    if not responses:
        return {"overall_score": 0, "summary": "No video responses recorded."}

    scores = [r["assessment"]["score"] for r in responses if r.get("assessment")]
    overall = round(sum(scores) / len(scores), 1) if scores else 0

    manual_count = sum(1 for r in responses if r.get("manual_override"))
    manual_note = (
        f" Note: {manual_count} answer(s) were manually reviewed by a recruiter due to accent/transcription concerns."
        if manual_count else ""
    )

    if overall >= 75:
        summary = f"{candidate_name} performed strongly across video questions, demonstrating clear communication and relevant experience.{manual_note}"
    elif overall >= 50:
        summary = f"{candidate_name} gave adequate video responses. Some answers lacked depth — recommend follow-up interview.{manual_note}"
    else:
        summary = f"{candidate_name}'s video performance was below expectations. Consider carefully before proceeding.{manual_note}"

    return {
        "candidate": candidate_name,
        "overall_score": overall,
        "responses": responses,
        "summary": summary,
        "manual_reviews": manual_count,
        "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }