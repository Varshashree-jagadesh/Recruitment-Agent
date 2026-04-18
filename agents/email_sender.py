"""
email_sender.py — Real Email Delivery via Gmail SMTP
-----------------------------------------------------
Sends interview invitation emails with Google Meet link
and auto-schedules to the Interview Calendar.
"""

import smtplib
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime


def generate_meet_link() -> str:
    """Generate a unique Google Meet-style link."""
    import random, string
    def seg(n): return ''.join(random.choices(string.ascii_lowercase, k=n))
    return f"https://meet.google.com/{seg(3)}-{seg(4)}-{seg(3)}"


def send_interview_invitation(
    candidate_name: str,
    candidate_email: str,
    job_title: str,
    score: float,
    skills: list,
    interview_date: str,
    interview_time: str,
    interview_type: str,
    recruiter_name: str,
    sender_email: str,
    sender_password: str,
    custom_message: str = "",
) -> dict:
    """
    Send an interview invitation email with date, time, and Meet link.
    Returns: { success: bool, message: str, meet_link: str }
    """
    if not sender_email or not sender_password:
        return {"success": False, "message": "SMTP credentials not configured.", "meet_link": ""}

    if not candidate_email or "@" not in candidate_email:
        return {"success": False, "message": "Invalid candidate email address.", "meet_link": ""}

    # Generate Meet link for video interviews
    is_video = "video" in interview_type.lower() or "call" in interview_type.lower()
    meet_link = generate_meet_link() if is_video else ""

    # Format date and time
    try:
        date_display = datetime.strptime(interview_date, "%Y-%m-%d").strftime("%A, %B %d, %Y")
    except:
        date_display = interview_date

    try:
        time_display = datetime.strptime(interview_time, "%H:%M").strftime("%I:%M %p")
    except:
        time_display = interview_time

    skills_str = ", ".join(skills[:6]) if skills else "your relevant skills"
    subject    = f"Interview Invitation — {job_title} | {date_display} at {time_display}"

    meet_section = f"""
    <div style="background:#e8f5e9;border-left:4px solid #4CAF50;padding:16px;border-radius:8px;margin:20px 0;">
      <p style="margin:0 0 8px 0;font-weight:bold;color:#2e7d32;">🎥 Google Meet Link</p>
      <a href="{meet_link}" style="color:#1a73e8;font-size:16px;font-weight:bold;">{meet_link}</a>
      <p style="margin:8px 0 0 0;font-size:13px;color:#555;">Click the link at the scheduled time to join.</p>
    </div>""" if meet_link else ""

    custom_section = f"""
    <div style="background:#f9f9f9;padding:14px;border-radius:8px;margin:16px 0;">
      <p style="margin:0;font-style:italic;">📝 {custom_message}</p>
    </div>""" if custom_message else ""

    body = f"""<!DOCTYPE html>
<html>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;color:#333;">
  <div style="background:linear-gradient(135deg,#7c6aff,#5a4fcf);padding:30px;border-radius:12px 12px 0 0;text-align:center;">
    <h1 style="color:white;margin:0;font-size:24px;">🎯 RecruitIQ</h1>
    <p style="color:rgba(255,255,255,0.85);margin:8px 0 0 0;">Interview Invitation</p>
  </div>
  <div style="background:#fff;padding:32px;border:1px solid #e0e0e0;border-top:none;">
    <h2 style="color:#7c6aff;">You're Invited for an Interview! 🎉</h2>
    <p>Dear <strong>{candidate_name}</strong>,</p>
    <p>Congratulations! We are pleased to invite you for an interview for the
    <strong>{job_title}</strong> position. Your profile stood out with a match score of
    <strong>{round(score,1)}/100</strong> and strong skills in <em>{skills_str}</em>.</p>

    <div style="background:#f0eeff;border-left:4px solid #7c6aff;padding:16px;border-radius:8px;margin:20px 0;">
      <p style="margin:0;font-size:15px;line-height:1.8;">
        <strong>📅 Date:</strong> {date_display}<br>
        <strong>🕐 Time:</strong> {time_display}<br>
        <strong>📋 Type:</strong> {interview_type}<br>
        <strong>💼 Role:</strong> {job_title}
      </p>
    </div>
    {meet_section}
    {custom_section}

    <p><strong>Please confirm your availability</strong> by replying to this email.</p>
    <p><strong>What to prepare:</strong></p>
    <ul style="line-height:1.8;">
      <li>Review your experience related to: {skills_str}</li>
      <li>Prepare examples of past projects and achievements</li>
      <li>Have your questions ready for us</li>
      {"<li>Test your camera and microphone before the call</li>" if meet_link else ""}
    </ul>
    <p>We look forward to speaking with you!</p>
    <hr style="border:none;border-top:1px solid #eee;margin:24px 0;">
    <p style="margin:0;">Best regards,<br>
    <strong>{recruiter_name}</strong><br>
    <span style="color:#888;font-size:13px;">Talent Acquisition · RecruitIQ</span></p>
  </div>
  <div style="background:#f5f5f5;padding:16px;text-align:center;border-radius:0 0 12px 12px;font-size:12px;color:#999;">
    Sent via RecruitIQ · {datetime.now().strftime("%B %d, %Y")}
  </div>
</body>
</html>"""

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = sender_email
        msg["To"]      = candidate_email
        msg.attach(MIMEText(body, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, candidate_email, msg.as_string())

        return {"success": True, "message": f"✅ Interview invitation sent to {candidate_email}", "meet_link": meet_link}

    except smtplib.SMTPAuthenticationError:
        return {"success": False, "message": "Authentication failed. Check your Gmail address and App Password.", "meet_link": ""}
    except Exception as e:
        return {"success": False, "message": f"Failed to send email: {e}", "meet_link": ""}


def validate_email(email: str) -> bool:
    return bool(re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', email))