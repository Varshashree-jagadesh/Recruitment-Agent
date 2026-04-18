"""
Screening Agent
---------------
Orchestrates resume parsing and skill extraction.
Returns structured resume text and extracted skills.
"""

import sys
import os

# Allow imports from parent directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from resume_parser import extract_text
from skill_extractor import extract_skills


def screen_resume(file) -> tuple[str, list[str]]:
    """
    Parse a resume file and extract skills from it.

    Args:
        file: A file-like object (PDF) uploaded via Streamlit.

    Returns:
        Tuple of (resume_text: str, skills: list[str])
    """
    resume_text = extract_text(file)

    if not resume_text or not resume_text.strip():
        return "", []

    skills = extract_skills(resume_text)

    return resume_text, skills


def screen_resume_from_text(text: str) -> tuple[str, list[str]]:
    """
    Extract skills directly from pre-parsed resume text.

    Args:
        text: Plain-text resume content.

    Returns:
        Tuple of (text: str, skills: list[str])
    """
    if not text or not text.strip():
        return "", []

    skills = extract_skills(text)
    return text, skills
