"""
Ranking Agent
-------------
Combines semantic similarity and skill match ratio to produce
a final candidate score with human-readable explanation.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from matcher import match_score
from skill_extractor import extract_skills
from ranking_engine import compute_score, explain_score


def rank_candidate(resume_text: str, jd_text: str, resume_skills: list[str]) -> tuple[float, list[str]]:
    """
    Score a candidate against a job description.

    Args:
        resume_text:   Full text of the candidate's resume.
        jd_text:       Full text of the job description.
        resume_skills: Skills already extracted from the resume.

    Returns:
        Tuple of (score: float 0-100, explanation: list[str])
    """
    # --- Semantic similarity ---
    semantic_score = match_score(resume_text, jd_text)   # 0.0 – 1.0

    # --- Skill overlap ---
    jd_skills = extract_skills(jd_text)

    if jd_skills:
        matched = set(resume_skills) & set(jd_skills)
        skill_match = len(matched) / len(jd_skills)      # 0.0 – 1.0
    else:
        skill_match = 0.0
        matched = set()

    # --- Final score ---
    final_score = compute_score(skill_match, semantic_score)

    # --- Explanation ---
    explanation = explain_score(skill_match, semantic_score)

    # Add matched / missing skill details
    if matched:
        explanation.append(f"Matched skills: {', '.join(sorted(matched))}")

    if jd_skills:
        missing = set(jd_skills) - set(resume_skills)
        if missing:
            explanation.append(f"Missing skills: {', '.join(sorted(missing))}")

    return final_score, explanation


def get_verdict(score: float) -> str:
    """Return a human-readable verdict based on score."""
    if score >= 80:
        return "Strong Match ✅"
    elif score >= 60:
        return "Good Match 👍"
    elif score >= 40:
        return "Fair Match ⚠️"
    else:
        return "Weak Match ❌"
