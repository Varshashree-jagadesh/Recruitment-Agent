"""
bias_detector.py — Comprehensive JD Bias Detection & Sanitization
------------------------------------------------------------------
Detects biased language across multiple categories:
  - Age bias
  - Gender bias
  - Race / ethnicity bias
  - Disability bias
  - Appearance bias
  - Culture / religion bias

For each biased term found:
  - Identifies the category
  - Explains why it's biased
  - Suggests a neutral replacement

Also provides a sanitize_jd() function that auto-replaces biased
terms with neutral alternatives before scoring candidates.
"""

import re

# ── Bias dictionary ───────────────────────────────────────────────────────────
# Structure: "biased term" -> { category, reason, suggestion }

BIAS_DICT = {

    # ── Age bias ──────────────────────────────────────────────────────────────
    "young": {
        "category": "Age",
        "reason": "Excludes older candidates who may be equally or more qualified.",
        "suggestion": "Remove or replace with the specific skill/quality needed."
    },
    "youthful": {
        "category": "Age",
        "reason": "Implies preference for younger candidates.",
        "suggestion": "Remove entirely."
    },
    "recent graduate": {
        "category": "Age",
        "reason": "Indirectly filters out older or career-change candidates.",
        "suggestion": "Entry-level candidate with a degree in [field]"
    },
    "fresh graduate": {
        "category": "Age",
        "reason": "Indirectly filters out older or career-change candidates.",
        "suggestion": "Entry-level candidate"
    },
    "digital native": {
        "category": "Age",
        "reason": "Implies age-based assumption about tech skills.",
        "suggestion": "Proficient with digital tools and technology"
    },
    "old": {
        "category": "Age",
        "reason": "Directly discriminates based on age.",
        "suggestion": "Remove entirely — age is irrelevant to job performance."
    },
    "older": {
        "category": "Age",
        "reason": "Directly discriminates based on age.",
        "suggestion": "Remove entirely."
    },
    "senior citizen": {
        "category": "Age",
        "reason": "Age-based discrimination.",
        "suggestion": "Remove entirely."
    },
    "age": {
        "category": "Age",
        "reason": "Asking for or referencing age is discriminatory in hiring.",
        "suggestion": "Remove entirely — focus on skills and experience."
    },
    "years old": {
        "category": "Age",
        "reason": "Direct age reference is discriminatory.",
        "suggestion": "Remove entirely."
    },
    "mature": {
        "category": "Age",
        "reason": "Can be a coded reference to older age.",
        "suggestion": "Experienced or seasoned professional"
    },
    "energetic": {
        "category": "Age",
        "reason": "Often used as a coded term for 'young' — implies older workers lack energy.",
        "suggestion": "Motivated, results-driven"
    },
    "dynamic": {
        "category": "Age",
        "reason": "Can be used as a coded term implying youth.",
        "suggestion": "Adaptable, proactive"
    },
    "ninja": {
        "category": "Age",
        "reason": "Tech-bro culture language that skews young and male.",
        "suggestion": "Expert or specialist"
    },
    "rockstar": {
        "category": "Age",
        "reason": "Culture language that skews young and male.",
        "suggestion": "High-performing professional"
    },
    "guru": {
        "category": "Age",
        "reason": "Informal culture language that can skew young.",
        "suggestion": "Expert or specialist"
    },

    # ── Gender bias ───────────────────────────────────────────────────────────
    "male": {
        "category": "Gender",
        "reason": "Directly excludes non-male candidates.",
        "suggestion": "Remove — gender is irrelevant to the role."
    },
    "female": {
        "category": "Gender",
        "reason": "Directly excludes non-female candidates.",
        "suggestion": "Remove — gender is irrelevant to the role."
    },
    "man": {
        "category": "Gender",
        "reason": "Implies gender preference.",
        "suggestion": "Person or professional"
    },
    "woman": {
        "category": "Gender",
        "reason": "Implies gender preference.",
        "suggestion": "Person or professional"
    },
    "guys": {
        "category": "Gender",
        "reason": "Gendered informal language that excludes non-male candidates.",
        "suggestion": "Team or everyone"
    },
    "manpower": {
        "category": "Gender",
        "reason": "Gendered term implying male workforce.",
        "suggestion": "Workforce or staffing"
    },
    "chairman": {
        "category": "Gender",
        "reason": "Gendered job title.",
        "suggestion": "Chairperson"
    },
    "salesman": {
        "category": "Gender",
        "reason": "Gendered job title.",
        "suggestion": "Sales representative"
    },
    "businessman": {
        "category": "Gender",
        "reason": "Gendered job title.",
        "suggestion": "Business professional or entrepreneur"
    },
    "aggressive": {
        "category": "Gender",
        "reason": "Coded masculine language that discourages women from applying.",
        "suggestion": "Results-driven, assertive, or goal-oriented"
    },
    "dominant": {
        "category": "Gender",
        "reason": "Masculine-coded language that can deter non-male applicants.",
        "suggestion": "Confident, decisive"
    },
    "competitive": {
        "category": "Gender",
        "reason": "Can skew masculine and deter collaborative-leaning candidates.",
        "suggestion": "High-performing or results-focused"
    },
    "motherhood": {
        "category": "Gender",
        "reason": "Discriminates based on parental status.",
        "suggestion": "Remove entirely."
    },
    "maternity": {
        "category": "Gender",
        "reason": "Implies gender-based assumptions about career gaps.",
        "suggestion": "Parental leave"
    },
    "paternity": {
        "category": "Gender",
        "reason": "Implies gender-based assumptions about parenting.",
        "suggestion": "Parental leave"
    },

    # ── Race / Ethnicity bias ─────────────────────────────────────────────────
    "native speaker": {
        "category": "Race / Ethnicity",
        "reason": "Can discriminate against non-native speakers who are fully fluent.",
        "suggestion": "Fluent in English (or required language)"
    },
    "mother tongue": {
        "category": "Race / Ethnicity",
        "reason": "Implies native-born language preference, which may exclude qualified candidates.",
        "suggestion": "Proficient in [language]"
    },
    "cultural fit": {
        "category": "Race / Ethnicity",
        "reason": "Often used to unconsciously screen out candidates from different backgrounds.",
        "suggestion": "Alignment with company values"
    },
    "culture fit": {
        "category": "Race / Ethnicity",
        "reason": "Can be used to unconsciously exclude candidates from minority backgrounds.",
        "suggestion": "Values alignment or collaborative mindset"
    },
    "westernized": {
        "category": "Race / Ethnicity",
        "reason": "Implies bias toward Western cultural norms.",
        "suggestion": "Remove entirely."
    },
    "articulate": {
        "category": "Race / Ethnicity",
        "reason": "When used selectively, can reflect racial bias — implies surprise at eloquence.",
        "suggestion": "Clear communicator or strong written/verbal communication skills"
    },

    # ── Disability bias ───────────────────────────────────────────────────────
    "able-bodied": {
        "category": "Disability",
        "reason": "Directly excludes candidates with disabilities.",
        "suggestion": "Remove — focus on ability to perform essential job functions."
    },
    "physically fit": {
        "category": "Disability",
        "reason": "May exclude candidates with disabilities unless physical fitness is a genuine requirement.",
        "suggestion": "Able to perform the physical requirements of the role (if applicable)"
    },
    "no disability": {
        "category": "Disability",
        "reason": "Directly discriminatory.",
        "suggestion": "Remove entirely."
    },
    "normal": {
        "category": "Disability",
        "reason": "Implies a standard that may exclude candidates with disabilities.",
        "suggestion": "Remove or be specific about the requirement."
    },

    # ── Appearance bias ───────────────────────────────────────────────────────
    "presentable": {
        "category": "Appearance",
        "reason": "Vague appearance standard that can mask discrimination.",
        "suggestion": "Professional appearance appropriate to the role"
    },
    "attractive": {
        "category": "Appearance",
        "reason": "Directly discriminates based on physical appearance.",
        "suggestion": "Remove entirely."
    },
    "good looking": {
        "category": "Appearance",
        "reason": "Directly discriminates based on physical appearance.",
        "suggestion": "Remove entirely."
    },
    "well-groomed": {
        "category": "Appearance",
        "reason": "Can be used to discriminate based on appearance or cultural grooming norms.",
        "suggestion": "Professional presentation"
    },
    "height": {
        "category": "Appearance",
        "reason": "Physical appearance requirement unrelated to job performance.",
        "suggestion": "Remove unless a genuine occupational requirement."
    },
    "weight": {
        "category": "Appearance",
        "reason": "Physical appearance requirement unrelated to job performance.",
        "suggestion": "Remove entirely."
    },

    # ── Religion / Culture bias ───────────────────────────────────────────────
    "christian": {
        "category": "Religion",
        "reason": "Religious preference in hiring is discriminatory.",
        "suggestion": "Remove — religion is irrelevant to job performance."
    },
    "muslim": {
        "category": "Religion",
        "reason": "Religious preference in hiring is discriminatory.",
        "suggestion": "Remove — religion is irrelevant to job performance."
    },
    "hindu": {
        "category": "Religion",
        "reason": "Religious preference in hiring is discriminatory.",
        "suggestion": "Remove — religion is irrelevant to job performance."
    },
    "sunday": {
        "category": "Religion",
        "reason": "Specifying Sunday as a workday can discriminate against certain religious groups.",
        "suggestion": "Specify working days neutrally or discuss flexibility."
    },
    "local": {
        "category": "Race / Ethnicity",
        "reason": "Can be used to screen out immigrant or foreign-national candidates.",
        "suggestion": "Authorized to work in [country]"
    },

    # ── Socioeconomic bias ────────────────────────────────────────────────────
    "ivy league": {
        "category": "Socioeconomic",
        "reason": "Filters candidates based on socioeconomic background rather than ability.",
        "suggestion": "Degree from an accredited university"
    },
    "top university": {
        "category": "Socioeconomic",
        "reason": "Filters candidates based on educational prestige rather than skills.",
        "suggestion": "Relevant degree or equivalent experience"
    },
    "elite": {
        "category": "Socioeconomic",
        "reason": "Implies preference for candidates from privileged backgrounds.",
        "suggestion": "High-performing or top-tier"
    },
    "unpaid internship": {
        "category": "Socioeconomic",
        "reason": "Excludes candidates who cannot afford to work without pay.",
        "suggestion": "Paid internship"
    },
}


# ── Phrase-level patterns ─────────────────────────────────────────────────────
# These are regex patterns for multi-word or contextual bias that word-matching misses.
# e.g. "motivated males", "females only", "looking for young men"

PHRASE_PATTERNS = [
    # Gender + noun combos  e.g. "motivated males", "talented females"
    {
        "pattern": r'\b(\w+\s+)?(males?|females?|men|women|boys?|girls?)\b(\s+\w+)?',
        "category": "Gender",
        "reason": "Gendered noun used in a job context — excludes candidates of other genders.",
        "replacement": lambda m: _strip_gender_phrase(m),
    },
    # "looking for a man/woman"
    {
        "pattern": r'\b(looking for|seeking|need|require)[a-z\s]+(man|woman|male|female|guy|lady|gentleman)\b',
        "category": "Gender",
        "reason": "Directly seeks a specific gender.",
        "replacement": "looking for a qualified professional",
    },
    # "X years old" or "aged X"
    {
        "pattern": r'\b(aged?\s+\d+|\d+\s+years?\s+old|between\s+\d+\s+and\s+\d+\s+years?)\b',
        "category": "Age",
        "reason": "Direct age specification is discriminatory in hiring.",
        "replacement": "",
    },
    # "freshers only", "only freshers"
    {
        "pattern": r'\b(only\s+freshers?|freshers?\s+only|freshers?\s+preferred)\b',
        "category": "Age",
        "reason": "Restricts applicants to recent graduates, excluding career changers and older candidates.",
        "replacement": "entry-level candidates welcome",
    },
    # "males preferred", "females preferred"
    {
        "pattern": r'\b(males?|females?|men|women)\s+(preferred|only|required|wanted|needed)\b',
        "category": "Gender",
        "reason": "Explicit gender preference in hiring.",
        "replacement": "all qualified candidates encouraged to apply",
    },
    # "preferred age", "age limit", "age bar"
    {
        "pattern": r'\b(preferred\s+age|age\s+limit|age\s+bar|maximum\s+age|minimum\s+age)\b',
        "category": "Age",
        "reason": "Age limits in job postings are discriminatory.",
        "replacement": "",
    },
]


def _strip_gender_phrase(match) -> str:
    """Remove the gendered noun from a phrase, keeping surrounding descriptors."""
    full = match.group(0)
    # Remove the gendered word and clean up
    cleaned = re.sub(
        r'\b(males?|females?|men|women|boys?|girls?)\b', 'professionals', full, flags=re.IGNORECASE
    )
    return cleaned.strip()


def detect_bias(text: str) -> list[dict]:
    """
    Scan text for biased terms and phrases.

    Returns a list of dicts, each with:
      - term: the biased word/phrase found
      - category: type of bias
      - reason: why it's biased
      - suggestion: neutral replacement
    """
    text_lower = text.lower()
    found = []
    seen = set()

    # Word/phrase dictionary matches
    for term, info in BIAS_DICT.items():
        pattern = r'\b' + re.escape(term) + r'\b'
        if re.search(pattern, text_lower) and term not in seen:
            found.append({
                "term": term,
                "category": info["category"],
                "reason": info["reason"],
                "suggestion": info["suggestion"],
            })
            seen.add(term)

    # Phrase-level pattern matches
    for p in PHRASE_PATTERNS:
        matches = re.findall(p["pattern"], text_lower, flags=re.IGNORECASE)
        if matches:
            # Reconstruct matched string for display
            raw_matches = re.findall(p["pattern"], text, flags=re.IGNORECASE)
            for m in raw_matches:
                matched_str = m if isinstance(m, str) else " ".join(m).strip()
                if matched_str and matched_str.lower() not in seen:
                    found.append({
                        "term": matched_str,
                        "category": p["category"],
                        "reason": p["reason"],
                        "suggestion": p["replacement"] if isinstance(p["replacement"], str)
                                      else "Rephrase to focus on skills and qualifications",
                    })
                    seen.add(matched_str.lower())

    return found


def get_bias_summary(findings: list[dict]) -> dict:
    """
    Summarise bias findings by category.

    Returns dict: { category -> list of terms }
    """
    summary = {}
    for f in findings:
        cat = f["category"]
        if cat not in summary:
            summary[cat] = []
        summary[cat].append(f["term"])
    return summary


def sanitize_jd(text: str) -> tuple[str, list[dict]]:
    """
    Auto-replace biased terms and phrases in a JD with neutral alternatives.

    Applies phrase-level patterns first (e.g. "motivated males" → "motivated professionals"),
    then word-level replacements.

    Returns:
      - sanitized_text: JD with biased content replaced
      - changes: list of { term, replacement } dicts showing what was changed
    """
    sanitized = text
    changes = []

    # Step 1 — apply phrase-level patterns first (handles "males", "females for roles" etc.)
    for p in PHRASE_PATTERNS:
        replacement = p["replacement"]
        if callable(replacement):
            new_text = re.sub(p["pattern"], replacement, sanitized, flags=re.IGNORECASE)
        else:
            new_text = re.sub(p["pattern"], replacement, sanitized, flags=re.IGNORECASE)

        if new_text != sanitized:
            # Find what changed for the changelog
            original_matches = re.findall(p["pattern"], sanitized, flags=re.IGNORECASE)
            for m in original_matches:
                matched_str = m if isinstance(m, str) else " ".join(m).strip()
                if matched_str:
                    repl = replacement if isinstance(replacement, str) else "professionals"
                    changes.append({"term": matched_str, "replacement": repl or "[removed]"})
            sanitized = new_text

    # Step 2 — apply word/phrase dictionary replacements
    findings = detect_bias(sanitized)  # re-detect on already partially sanitized text
    for f in findings:
        term = f["term"]
        suggestion = f["suggestion"]

        if suggestion.lower().startswith("remove"):
            pattern = r'\b' + re.escape(term) + r'\b'
            sanitized = re.sub(pattern, "", sanitized, flags=re.IGNORECASE)
            changes.append({"term": term, "replacement": "[removed]"})
        else:
            pattern = r'\b' + re.escape(term) + r'\b'
            sanitized = re.sub(pattern, suggestion, sanitized, flags=re.IGNORECASE)
            changes.append({"term": term, "replacement": suggestion})

    # Clean up extra whitespace and punctuation artifacts
    sanitized = re.sub(r'  +', ' ', sanitized)
    sanitized = re.sub(r'\s+([,.])', r'\1', sanitized)
    sanitized = sanitized.strip()

    return sanitized, changes


def bias_score(text: str) -> int:
    """
    Return a bias risk score from 0 (clean) to 100 (heavily biased).
    Based on number and severity of findings.
    """
    findings = detect_bias(text)
    if not findings:
        return 0
    # Each finding adds points; cap at 100
    score = min(len(findings) * 12, 100)
    return score