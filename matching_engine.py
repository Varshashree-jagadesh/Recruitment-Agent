"""
Matching Engine
---------------
Orchestrates screening + ranking for a batch of resumes
and returns results sorted by score (descending).
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.screening_agent import screen_resume, screen_resume_from_text
from agents.ranking_agent import rank_candidate, get_verdict
from bias_detector import detect_bias


def process_batch(resume_files: list, jd_text: str) -> list[dict]:
    """
    Screen and rank a list of uploaded resume files against a JD.

    Args:
        resume_files: List of Streamlit UploadedFile objects.
        jd_text:      Job description text.

    Returns:
        List of result dicts sorted by score descending.
    """
    results = []

    for f in resume_files:
        try:
            resume_text, skills = screen_resume(f)
            score, explanation = rank_candidate(resume_text, jd_text, skills)
            verdict = get_verdict(score)

            results.append({
                "filename": f.name,
                "score": score,
                "verdict": verdict,
                "skills": skills,
                "explanation": explanation,
                "resume_text": resume_text,
            })
        except Exception as e:
            results.append({
                "filename": getattr(f, "name", "unknown"),
                "score": 0.0,
                "verdict": "Error ⚠️",
                "skills": [],
                "explanation": [f"Failed to process: {e}"],
                "resume_text": "",
            })

    # Sort best first
    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def process_single(resume_file, jd_text: str) -> dict:
    """
    Screen and rank a single resume against a JD.
    """
    batch = process_batch([resume_file], jd_text)
    return batch[0] if batch else {}