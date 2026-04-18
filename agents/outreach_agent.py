"""
Outreach Agent
--------------
Generates personalised recruiter outreach emails based on
candidate score and verdict.
"""

from datetime import datetime


# Templates keyed by verdict tier
_TEMPLATES = {
    "strong": """\
Subject: Exciting Opportunity — You're a Great Fit!

Hi {name},

I came across your profile and was genuinely impressed. After reviewing your background, \
you came out as a *Strong Match* (score: {score}/100) for a role we're actively hiring for.

We'd love to connect and share more details about the position. Would you be open to a \
quick 20-minute call this week or next?

Looking forward to hearing from you.

Best regards,
{recruiter}
Talent Acquisition Team""",

    "good": """\
Subject: We Think You Could Be a Great Fit

Hi {name},

Thank you for your interest! After reviewing your profile, we're pleased to let you know \
that you scored {score}/100 — a *Good Match* for our open role.

We'd like to invite you to the next stage of our process. Please reply to this email or \
click the link below to schedule a call with our team.

We look forward to speaking with you!

Best,
{recruiter}
Talent Acquisition Team""",

    "fair": """\
Subject: Your Application — Next Steps

Hi {name},

Thank you for applying. We've reviewed your resume and while your profile shows some \
alignment (score: {score}/100), there are a few areas we'd like to explore further.

We'd like to schedule a short screening call to learn more about your background. \
Are you available for a 15-minute chat this week?

Kind regards,
{recruiter}
Talent Acquisition Team""",

    "weak": """\
Subject: Thank You for Your Application

Hi {name},

Thank you for taking the time to apply. After carefully reviewing your profile \
(score: {score}/100), we've decided to move forward with other candidates whose \
experience more closely aligns with our current requirements.

We appreciate your interest and encourage you to apply for future openings that \
may be a better fit.

Wishing you all the best,
{recruiter}
Talent Acquisition Team""",
}


def generate_email(
    candidate_name: str,
    score: float,
    recruiter_name: str = "The Recruiting Team",
) -> str:
    """
    Generate a personalised outreach email for a candidate.

    Args:
        candidate_name: The candidate's first name or full name.
        score:          The candidate's match score (0-100).
        recruiter_name: Name/team signing the email.

    Returns:
        A formatted email string.
    """
    if score >= 80:
        tier = "strong"
    elif score >= 60:
        tier = "good"
    elif score >= 40:
        tier = "fair"
    else:
        tier = "weak"

    template = _TEMPLATES[tier]

    email = template.format(
        name=candidate_name,
        score=round(score, 1),
        recruiter=recruiter_name,
        date=datetime.now().strftime("%B %d, %Y"),
    )

    return email
