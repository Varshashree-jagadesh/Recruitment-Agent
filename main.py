"""
RecruitIQ — AI Recruitment Agent
Run with:  streamlit run main.py

All API keys are configured in config.py — no UI inputs needed.
"""

import re
import streamlit as st
import pandas as pd

from agents.screening_agent import screen_resume
from agents.ranking_agent import rank_candidate, get_verdict
from agents.outreach_agent import generate_email
from agents.ats_agent import push_batch, fetch_candidates
from agents.chat_agent import get_opening_message, chat_reply, summarise_chat
from agents.body_language_agent import analyse_body_language
from agents.video_agent import (
    get_video_questions, save_video,
    transcribe_with_whisper, assess_video_response, generate_video_report,
)
from bias_detector import detect_bias, get_bias_summary, sanitize_jd, bias_score
from config import RECRUITER_NAME, APP_TITLE

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title=f"{APP_TITLE} Agent", page_icon="🎯", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .block-container { padding-top: 1.5rem; }
    h1 { color: #7c6aff; }
    .stProgress > div > div { background: #7c6aff; }

    /* ── Role selector cards ── */
    .role-card {
        background: linear-gradient(135deg, #1e1e2e 0%, #2a2a3e 100%);
        border: 1px solid #3a3a5c;
        border-radius: 20px;
        padding: 2.5rem 2rem;
        text-align: center;
        cursor: pointer;
        transition: all 0.3s ease;
        box-shadow: 0 4px 24px rgba(124,106,255,0.08);
    }
    .role-card:hover {
        border-color: #7c6aff;
        box-shadow: 0 8px 40px rgba(124,106,255,0.25);
        transform: translateY(-4px);
    }
    .role-card-hr {
        border-color: #7c6aff;
        background: linear-gradient(135deg, #1e1e2e 0%, #2a1e3e 100%);
    }
    .role-card-emp {
        border-color: #00cfb4;
        background: linear-gradient(135deg, #1e1e2e 0%, #1e2e2e 100%);
    }
    .role-icon { font-size: 4rem; margin-bottom: 1rem; }
    .role-title { font-size: 1.6rem; font-weight: 700; color: #ffffff; margin-bottom: 0.5rem; }
    .role-desc { font-size: 0.95rem; color: #8888aa; line-height: 1.6; }

    /* ── Landing hero ── */
    .hero-title {
        font-size: 3rem;
        font-weight: 800;
        background: linear-gradient(135deg, #7c6aff, #00cfb4);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .hero-subtitle {
        text-align: center;
        color: #8888aa;
        font-size: 1.1rem;
        margin-bottom: 2.5rem;
    }

    /* ── Role badge in header ── */
    .role-badge-hr {
        display: inline-block;
        background: linear-gradient(135deg, #7c6aff, #9c7aff);
        color: white;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .role-badge-emp {
        display: inline-block;
        background: linear-gradient(135deg, #00cfb4, #00a896);
        color: white;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
    }

    /* ── Autofill pill ── */
    .autofill-badge {
        display: inline-block;
        background: rgba(0, 207, 180, 0.15);
        border: 1px solid #00cfb4;
        color: #00cfb4;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 500;
        margin-left: 6px;
    }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

def extract_email_from_text(text: str) -> str:
    """Extract first email address found in resume text."""
    if not text:
        return ""
    pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    match = re.search(pattern, text)
    return match.group(0) if match else ""


def extract_name_from_text(text: str, fallback: str = "") -> str:
    """Best-effort: return the first non-blank line as the candidate name."""
    if not text:
        return fallback
    for line in text.splitlines():
        line = line.strip()
        if line and len(line) < 60 and not re.search(r"[@\d]", line):
            return line.title()
    return fallback


# ── Session state defaults ─────────────────────────────────────────────────────
for key, default in {
    "role": None,
    "results": [], "chat_history": [], "chat_started": False,
    "chat_done": False, "chat_summary": "",
    "video_responses": [], "video_report": None,
    "body_language_results": {}, "body_language_running": False,
    "airtable_push_done": False,
    "active_tab": None,
    "interviews": [],
    "employee_name": "",
    "employee_email": "",
    "employee_resume_text": "",
    "employee_submissions": [],
    "jd_version": 0,
    "sanitized_jd": None,
    "use_sanitized": False,
    "bias_dismissed": False,
    "last_jd": "",
    "email_sent": False,
    "show_email_form": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ══════════════════════════════════════════════════════════════════════════════
# LANDING PAGE — Role Selector
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.role is None:
    st.markdown('<div class="hero-title">🎯 RecruitIQ</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-subtitle">AI-Powered Recruitment Platform &nbsp;·&nbsp; '
        'Groq / LLaMA 3 &nbsp;·&nbsp; Video Interviews &nbsp;·&nbsp; Airtable ATS</div>',
        unsafe_allow_html=True,
    )

    col_l, col_hr, col_gap, col_emp, col_r = st.columns([1, 3, 0.5, 3, 1])

    with col_hr:
        st.markdown("""
        <div class="role-card role-card-hr">
            <div class="role-icon">👔</div>
            <div class="role-title">I'm HR</div>
            <div class="role-desc">
                Full access — resume screening, AI interviews,<br>
                video reports, body language analysis,<br>
                Airtable ATS & interview calendar.
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        if st.button("Enter as HR →", key="btn_hr", type="primary", use_container_width=True):
            st.session_state.role = "HR"
            st.session_state.active_tab = "📊 Screening Results"
            st.rerun()

    with col_emp:
        st.markdown("""
        <div class="role-card role-card-emp">
            <div class="role-icon">🧑‍💼</div>
            <div class="role-title">I'm an Employee</div>
            <div class="role-desc">
                Upload your resume to auto-fill your details,<br>
                then jump straight into the AI Chat Interview<br>
                or Async Video Screening.
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        if st.button("Enter as Employee →", key="btn_emp", use_container_width=True):
            st.session_state.role = "Employee"
            st.session_state.active_tab = "💬 AI Chat Interview"
            st.rerun()

    st.stop()  # Don't render anything else on the landing page


# ══════════════════════════════════════════════════════════════════════════════
# MAIN APP — After role is chosen
# ══════════════════════════════════════════════════════════════════════════════
role = st.session_state.role  # "HR" or "Employee"

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title(f"🎯 {APP_TITLE}")
    st.caption("AI-powered recruitment platform")

    # Role badge
    if role == "HR":
        st.markdown('<span class="role-badge-hr">👔 HR Mode</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="role-badge-emp">🧑‍💼 Employee Mode</span>', unsafe_allow_html=True)

    st.divider()

    if role == "HR":
        # ─── HR Sidebar ───────────────────────────────────────────────────────
        st.subheader("⚙️ Job Setup")

        jd_default = st.session_state.get("sanitized_jd") or ""
        jd = st.text_area(
            "Job Description",
            height=240,
            placeholder="Paste the full job description here…",
            value=jd_default,
            key=f"jd_input_{st.session_state.jd_version}",
        )
        job_title = st.text_input("Job Title", placeholder="e.g. Senior Python Developer")

        st.divider()
        st.subheader("📄 Resumes")
        resumes = st.file_uploader("Upload PDFs", type=["pdf"], accept_multiple_files=True)
        run_btn = st.button("🚀 Screen Candidates", type="primary",
                            disabled=not (jd and resumes))

    else:
        # ─── Employee Sidebar ─────────────────────────────────────────────────
        st.subheader("📄 Your Resume")
        st.caption("Upload your resume — your name & email will be auto-filled in the interview forms.")

        emp_resume = st.file_uploader("Upload Your Resume (PDF)", type=["pdf"], accept_multiple_files=False)

        if emp_resume is not None:
            import pdfplumber, io
            try:
                emp_resume.seek(0)
                raw_bytes = emp_resume.read()
                with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
                    resume_text = ""
                    for page in pdf.pages:
                        t = page.extract_text()
                        if t:
                            resume_text += t

                # Auto-extract name & email
                extracted_email = extract_email_from_text(resume_text)
                fallback_name = emp_resume.name.replace(".pdf", "").replace("_", " ").replace("-", " ").title()
                extracted_name = extract_name_from_text(resume_text, fallback_name)

                st.session_state.employee_resume_text = resume_text
                st.session_state.employee_email = extracted_email
                st.session_state.employee_name = extracted_name

                st.success(f"✅ Resume loaded!")
                st.markdown(f"**👤 Name detected:** {extracted_name}")
                if extracted_email:
                    st.markdown(f"**📧 Email detected:** `{extracted_email}`")
                else:
                    st.warning("No email found in resume — please fill it manually in the form.")

            except Exception as e:
                st.error(f"Could not read resume: {e}")

        # Allow manual override
        st.divider()
        st.subheader("✏️ Your Details")
        st.session_state.employee_name = st.text_input(
            "Your Name", value=st.session_state.employee_name, placeholder="e.g. Priya Sharma"
        )
        st.session_state.employee_email = st.text_input(
            "Your Email", value=st.session_state.employee_email, placeholder="priya@example.com"
        )

        # These are not used by employee view but need defaults
        jd = ""
        job_title = ""
        resumes = []
        run_btn = False

# ── Header ────────────────────────────────────────────────────────────────────
hcol1, hcol2 = st.columns([6, 1])
with hcol1:
    st.title(f"🎯 {APP_TITLE} — AI Recruitment Agent")

    if role == "HR":
        st.caption("Resume screening · Conversational AI (Groq/LLaMA 3) · Video interviews · Airtable ATS")
    else:
        st.caption(f"Welcome, **{st.session_state.employee_name or 'Candidate'}** 👋 &nbsp;·&nbsp; AI Chat Interview · Video Screening")

with hcol2:
    st.write("")
    if st.button("🔄 Switch Role", help="Return to role selector"):
        st.session_state.role = None
        st.session_state.active_tab = None
        st.session_state.employee_name = ""
        st.session_state.employee_email = ""
        st.session_state.employee_resume_text = ""
        st.rerun()

# ── Bias Control Panel (HR only) ──────────────────────────────────────────────
if role == "HR":
    if jd != st.session_state.last_jd:
        st.session_state.bias_dismissed = False
        st.session_state.sanitized_jd = None
        st.session_state.use_sanitized = False
        st.session_state.last_jd = jd

    if jd and not st.session_state.bias_dismissed:
        findings = detect_bias(jd)
        score    = bias_score(jd)

        if findings:
            summary = get_bias_summary(findings)

            if score >= 60:
                risk_color, risk_label = "🔴", "High Risk"
            elif score >= 30:
                risk_color, risk_label = "🟠", "Medium Risk"
            else:
                risk_color, risk_label = "🟡", "Low Risk"

            with st.expander(
                f"🚨 Bias Detected in Job Description — {risk_color} {risk_label} "
                f"({len(findings)} issue{'s' if len(findings)>1 else ''} across "
                f"{len(summary)} category/ies) — Click to review & fix",
                expanded=True
            ):
                st.caption(
                    "The following terms may introduce unconscious bias into your hiring process. "
                    "Candidates will be scored on **skills only** if you apply the sanitized JD below."
                )

                cat_cols = st.columns(min(len(summary), 4))
                cat_icons = {
                    "Age": "🎂", "Gender": "⚧️", "Race / Ethnicity": "🌍",
                    "Disability": "♿", "Appearance": "👁️", "Religion": "🕌",
                    "Socioeconomic": "💰",
                }
                for col, (cat, terms) in zip(cat_cols, summary.items()):
                    with col:
                        icon = cat_icons.get(cat, "⚠️")
                        st.metric(f"{icon} {cat}", f"{len(terms)} term{'s' if len(terms)>1 else ''}")

                st.divider()
                st.markdown("**📋 Detailed Findings:**")
                for f in findings:
                    icon = cat_icons.get(f["category"], "⚠️")
                    with st.container():
                        c1, c2, c3 = st.columns([1, 2, 2])
                        with c1:
                            st.markdown(f"**`{f['term']}`**")
                            st.caption(f"{icon} {f['category']}")
                        with c2:
                            st.markdown(f"**Why it's biased:** {f['reason']}")
                        with c3:
                            st.markdown(f"**✅ Suggested fix:** _{f['suggestion']}_")
                    st.divider()

                bcol1, bcol2, bcol3 = st.columns([1, 1, 1])
                with bcol1:
                    if st.button("🧹 Auto-Sanitize & Continue", type="primary"):
                        sanitized, changes = sanitize_jd(jd)
                        st.session_state.sanitized_jd = sanitized
                        st.session_state.jd_version = st.session_state.get("jd_version", 0) + 1
                        st.session_state.last_jd = sanitized
                        st.session_state.use_sanitized = True
                        st.session_state.bias_dismissed = True
                        st.rerun()
                with bcol2:
                    if st.button("⏭️ Skip — Proceed Anyway"):
                        st.session_state.bias_dismissed = True
                        st.rerun()
                with bcol3:
                    st.caption("Skipping keeps the original JD unchanged.")
        else:
            st.success("✅ No bias detected in your Job Description — good to go!", icon="✅")
            st.session_state.bias_dismissed = True

# Use sanitized JD for scoring if enabled (HR only)
active_jd = (
    st.session_state.get("sanitized_jd") or jd
    if st.session_state.get("use_sanitized") and st.session_state.get("sanitized_jd")
    else jd
)

# ── Run screening (HR only) ───────────────────────────────────────────────────
if role == "HR" and run_btn and jd and resumes:
    st.session_state.results = []
    st.session_state.airtable_push_done = False
    progress = st.progress(0, text="Starting…")

    for i, f in enumerate(resumes):
        progress.progress(i / len(resumes), text=f"Processing {f.name}…")
        resume_text, skills = screen_resume(f)
        score, explanation  = rank_candidate(resume_text, active_jd, skills)
        verdict             = get_verdict(score)
        cand_name = f.name.replace(".pdf","").replace("_"," ").title()
        email = generate_email(cand_name, score, RECRUITER_NAME)
        st.session_state.results.append({
            "name": cand_name, "filename": f.name, "score": score,
            "verdict": verdict, "skills": skills,
            "explanation": explanation, "email": email, "job_title": job_title,
        })

    st.session_state.results.sort(key=lambda r: r["score"], reverse=True)
    progress.progress(1.0, text="✅ Done!")

# ── Navigation tabs ───────────────────────────────────────────────────────────
HR_TABS = [
    "📊 Screening Results",
    "📋 Employee Reports",
    "🗂️ Airtable ATS",
    "📅 Interview Calendar",
]
EMPLOYEE_TABS = [
    "💬 AI Chat Interview",
    "🎥 Video Screening",
]

TAB_NAMES = HR_TABS if role == "HR" else EMPLOYEE_TABS

# Ensure active_tab is valid for the current role
if st.session_state.active_tab not in TAB_NAMES:
    st.session_state.active_tab = TAB_NAMES[0]

nav_cols = st.columns(len(TAB_NAMES))
for col, name in zip(nav_cols, TAB_NAMES):
    with col:
        is_active = st.session_state.active_tab == name
        if st.button(
            name,
            use_container_width=True,
            type="primary" if is_active else "secondary",
            key=f"nav_{name}"
        ):
            st.session_state.active_tab = name
            st.rerun()

active = st.session_state.active_tab
st.divider()

# ══════════════════════════════════════════════════════
# PAGE 1 — SCREENING RESULTS  (HR only)
# ══════════════════════════════════════════════════════
if active == "📊 Screening Results":
    if not st.session_state.results:
        st.info("👈 Paste a Job Description, upload resumes, then click **Screen Candidates**.")
    else:
        results = st.session_state.results

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Screened",    len(results))
        c2.metric("Strong Matches ✅", sum(1 for r in results if r["score"] >= 80))
        c3.metric("Good Matches 👍",   sum(1 for r in results if 60 <= r["score"] < 80))
        c4.metric("Avg Score",         f"{sum(r['score'] for r in results)/len(results):.1f}")

        st.divider()
        st.subheader("🏆 Candidate Rankings")
        df = pd.DataFrame([{
            "Rank": i+1, "Candidate": r["name"],
            "Score": f"{r['score']:.1f}", "Verdict": r["verdict"],
            "Skills Found": len(r["skills"]),
        } for i, r in enumerate(results)])
        st.dataframe(df, use_container_width=True, hide_index=True)

        # ── Next Round Email ────────────────────────────────────────────────
        st.divider()
        st.subheader("📨 Advance Top Candidate to Next Round")

        top = results[0]
        st.info(
            f"🥇 Top candidate: **{top['name']}** — "
            f"Score: **{top['score']:.1f}/100** — "
            f"Skills matched: **{len(top['skills'])}**"
        )

        if st.session_state.email_sent:
            st.success(f"✅ Next-round invitation already sent to **{top['name']}**.")
            if st.button("📨 Send to Another Candidate"):
                st.session_state.email_sent = False
                st.session_state.show_email_form = False
                st.rerun()
        else:
            if not st.session_state.show_email_form:
                hcol1, hcol2 = st.columns([1, 3])
                with hcol1:
                    if st.button("✅ Confirm & Send Invitation", type="primary"):
                        st.session_state.show_email_form = True
                        st.rerun()
                with hcol2:
                    st.caption("HR confirmation required before any email is sent.")
            else:
                import datetime as dt
                with st.form("next_round_form"):
                    st.markdown(f"**📨 Interview Invitation for: {top['name']}**")
                    st.caption("Details below are auto-filled from screening. Only set the date, time and your email.")
                    st.divider()

                    st.markdown("**👤 Candidate Details** *(auto-filled)*")
                    af1, af2, af3 = st.columns(3)
                    af1.info(f"🥇 **{top['name']}**")
                    af2.info(f"🎯 Score: **{top['score']:.1f}/100**")
                    af3.info(f"💼 {top.get('job_title','N/A')}")

                    candidate_email = st.text_input(
                        "Candidate Email Address *",
                        placeholder="candidate@email.com"
                    )

                    st.divider()
                    st.markdown("**📅 Schedule the Interview** *(HR to decide)*")
                    dc1, dc2, dc3 = st.columns(3)
                    with dc1:
                        interview_date = st.date_input(
                            "Interview Date *",
                            min_value=dt.date.today(),
                            value=dt.date.today() + dt.timedelta(days=3)
                        )
                    with dc2:
                        interview_time = st.time_input(
                            "Interview Time *",
                            value=dt.time(10, 0)
                        )
                    with dc3:
                        interview_type = st.selectbox(
                            "Interview Type",
                            ["Video Call", "In-Person", "Phone", "Technical Round", "HR Round", "Final Round"]
                        )

                    custom_msg = st.text_area(
                        "Personal message (optional)",
                        placeholder="e.g. We were particularly impressed by your Python experience...",
                        height=70,
                    )

                    st.divider()
                    st.markdown("**🔐 Your Gmail Credentials** *(not saved)*")
                    st.caption("Use a Gmail App Password — myaccount.google.com → Security → App Passwords")
                    sc1, sc2 = st.columns(2)
                    with sc1:
                        smtp_email = st.text_input("Your Gmail Address *", placeholder="yourname@gmail.com")
                    with sc2:
                        smtp_password = st.text_input(
                            "Gmail App Password *",
                            placeholder="xxxx xxxx xxxx xxxx",
                            type="password"
                        )

                    st.divider()
                    st.markdown("**📧 What the candidate will receive:**")
                    try:
                        date_str = interview_date.strftime("%A, %B %d, %Y")
                        time_str = interview_time.strftime("%I:%M %p")
                    except:
                        date_str = str(interview_date)
                        time_str = str(interview_time)

                    preview_lines = [
                        f"To: {candidate_email or '[candidate email]'}",
                        f"Subject: Interview Invitation — {top.get('job_title','the role')} | {date_str} at {time_str}",
                        "",
                        f"Hi {top['name']},",
                        "",
                        f"📅 Date:  {date_str}",
                        f"🕐 Time:  {time_str}",
                        f"📋 Type:  {interview_type}",
                        f"🎯 Score: {top['score']:.1f}/100",
                        f"🧠 Skills: {', '.join(top['skills'][:5]) if top['skills'] else 'N/A'}",
                        "",
                        "📹 Google Meet link will be included in the email" if "video" in interview_type.lower() or "call" in interview_type.lower() else "📍 In-person interview — location details to be shared",
                    ]
                    if custom_msg:
                        preview_lines += ["", f"Note: {custom_msg}"]
                    preview_lines += ["", f"-- {RECRUITER_NAME}"]
                    st.code("\n".join(preview_lines), language="text")

                    sub1, sub2 = st.columns([1, 1])
                    with sub1:
                        send_btn = st.form_submit_button("🚀 Send Invitation & Schedule", type="primary")
                    with sub2:
                        cancel_btn = st.form_submit_button("✖ Cancel")

                if cancel_btn:
                    st.session_state.show_email_form = False
                    st.rerun()

                if send_btn:
                    if not candidate_email or "@" not in candidate_email:
                        st.error("Please enter a valid candidate email address.")
                    elif not smtp_email or "@" not in smtp_email:
                        st.error("Please enter your Gmail address.")
                    elif not smtp_password:
                        st.error("Please enter your Gmail App Password.")
                    else:
                        from agents.email_sender import send_interview_invitation
                        with st.spinner("Sending invitation..."):
                            result = send_interview_invitation(
                                candidate_name=top["name"],
                                candidate_email=candidate_email,
                                job_title=top.get("job_title", "the role"),
                                score=top["score"],
                                skills=top["skills"],
                                interview_date=interview_date.strftime("%Y-%m-%d"),
                                interview_time=interview_time.strftime("%H:%M"),
                                interview_type=interview_type,
                                recruiter_name=RECRUITER_NAME,
                                sender_email=smtp_email,
                                sender_password=smtp_password,
                                custom_message=custom_msg,
                            )
                        if result["success"]:
                            st.session_state.interviews.append({
                                "candidate":  top["name"],
                                "date":       interview_date.strftime("%Y-%m-%d"),
                                "time":       interview_time.strftime("%H:%M"),
                                "type":       interview_type,
                                "notes":      custom_msg,
                                "score":      top["score"],
                                "job_title":  top.get("job_title", ""),
                                "status":     "Scheduled",
                                "meet_link":  result.get("meet_link", ""),
                                "email":      candidate_email,
                            })
                            st.session_state.email_sent = True
                            st.success(result["message"])
                            if result.get("meet_link"):
                                st.info(f"📹 Meet link sent: {result['meet_link']}")
                            st.info("📅 Interview auto-added to the **Interview Calendar** tab!")
                            st.balloons()
                            st.rerun()
                        else:
                            st.error(result["message"])
                            st.info(
                                "💡 **How to get an App Password:** "
                                "myaccount.google.com → Security → App Passwords → "
                                "Create → Select Mail → Copy the 16-character password"
                            )

        st.divider()
        st.subheader("📋 Candidate Details")
        for i, r in enumerate(results):
            emoji = ["🥇","🥈","🥉"][i] if i < 3 else f"#{i+1}"
            with st.expander(f"{emoji} {r['name']}  —  {r['score']:.1f}  |  {r['verdict']}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**🛠️ Extracted Skills**")
                    st.markdown(" ".join(f"`{s}`" for s in sorted(r["skills"])) or "_None detected_")
                    st.markdown("**📝 Score Breakdown**")
                    for exp in r["explanation"]:
                        st.markdown(f"- {exp}")
                    st.progress(min(r["score"] / 100, 1.0))
                with col2:
                    st.markdown("**✉️ Outreach Email**")
                    st.code(r["email"], language="text")

# ══════════════════════════════════════════════════════
# PAGE 2 — AI CHAT INTERVIEW  (Employee only)
# ══════════════════════════════════════════════════════
elif active == "💬 AI Chat Interview":
    st.subheader("💬 AI Pre-Screening — Olivia")
    st.caption("Powered by Groq + LLaMA 3 (free). Olivia conducts an 8-question structured interview.")

    st.info(
        f"👋 Hi **{st.session_state.employee_name or 'there'}**! "
        "Olivia will conduct your AI pre-screening interview. "
        "Answer naturally — your responses are summarised and submitted to HR at the end."
    )

    autofill_label = "Your Name"
    if st.session_state.employee_name:
        autofill_label = "Your Name 🟢 *(auto-filled from resume)*"

    candidate_name = st.text_input(
        autofill_label,
        value=st.session_state.employee_name,
        placeholder="e.g. Priya Sharma",
        key="chat_cand_emp"
    )

    col1, col2 = st.columns([1,1])
    with col1:
        if st.button("▶️ Start Interview", disabled=st.session_state.chat_started):
            st.session_state.chat_started = True
            st.session_state.chat_done    = False
            st.session_state.chat_summary = ""
            st.session_state.chat_history = [
                {"role": "assistant", "content": get_opening_message(candidate_name)}
            ]
            st.rerun()
    with col2:
        if st.button("🔄 Reset Chat"):
            st.session_state.chat_started = False
            st.session_state.chat_done    = False
            st.session_state.chat_history = []
            st.session_state.chat_summary = ""
            st.rerun()

    if st.session_state.chat_history:
        st.divider()
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"], avatar="🤖" if msg["role"]=="assistant" else "👤"):
                st.markdown(msg["content"])

        if not st.session_state.chat_done:
            user_input = st.chat_input("Type your answer…")
            if user_input:
                st.session_state.chat_history.append({"role":"user","content":user_input})
                with st.spinner("Olivia is typing…"):
                    reply = chat_reply(st.session_state.chat_history, "", candidate_name)
                st.session_state.chat_history.append({"role":"assistant","content":reply})
                if any(p in reply.lower() for p in ["thank you for","recruiter will","best of luck","follow up"]):
                    st.session_state.chat_done = True
                st.rerun()

        if st.session_state.chat_done:
            st.success("✅ Interview complete!")
            if st.button("📝 Generate Summary"):
                with st.spinner("Summarising with Groq…"):
                    st.session_state.chat_summary = summarise_chat(st.session_state.chat_history)
                st.rerun()

    if st.session_state.chat_summary:
        st.subheader("📋 Your Interview Summary")
        st.info(st.session_state.chat_summary)

        st.divider()
        st.markdown("### 📤 Submit to HR")
        st.caption("Send your interview summary to the HR team for review.")

        # Check if already submitted
        already_submitted_chat = any(
            s.get("name") == (candidate_name or st.session_state.employee_name)
            and s.get("type") == "chat"
            for s in st.session_state.employee_submissions
        )

        if already_submitted_chat:
            st.success("✅ Chat interview already submitted to HR!")
        else:
            if st.button("🚀 Submit Chat Interview to HR", type="primary"):
                st.session_state.employee_submissions.append({
                    "type":    "chat",
                    "name":    candidate_name or st.session_state.employee_name,
                    "email":   st.session_state.employee_email,
                    "summary": st.session_state.chat_summary,
                    "history_len": len(st.session_state.chat_history),
                })
                st.success("✅ Chat interview summary submitted to HR!")
                st.balloons()
                st.rerun()

# ══════════════════════════════════════════════════════
# PAGE 3 — VIDEO SCREENING  (Employee only)
# ══════════════════════════════════════════════════════
elif active == "🎥 Video Screening":
    st.subheader("🎥 Async Video Interview")
    st.caption("Upload video answers. Transcribed locally using OpenAI Whisper (free, no API needed).")

    if not st.session_state.video_responses:
        st.session_state.video_responses = [None] * len(get_video_questions())

    vi_col1, vi_col2 = st.columns(2)

    with vi_col1:
        if st.session_state.employee_name:
            st.markdown(
                f"**👤 Candidate Name** &nbsp; "
                f'<span class="autofill-badge">✨ Auto-filled</span>',
                unsafe_allow_html=True,
            )
            video_candidate = st.text_input(
                "Candidate Name",
                value=st.session_state.employee_name,
                key="vc",
                label_visibility="collapsed",
            )
        else:
            video_candidate = st.text_input(
                "Candidate Name", placeholder="e.g. Alex Kumar", key="vc"
            )

    with vi_col2:
        if role == "Employee" and st.session_state.employee_email:
            st.markdown(
                f"**📧 Candidate Email** &nbsp; "
                f'<span class="autofill-badge">✨ Auto-filled from resume</span>',
                unsafe_allow_html=True,
            )
            video_email = st.text_input(
                "Candidate Email",
                value=st.session_state.employee_email,
                key="ve",
                label_visibility="collapsed",
            )
        else:
            video_email = st.text_input(
                "Candidate Email",
                placeholder="candidate@email.com",
                value=st.session_state.employee_email if role == "Employee" else "",
                key="ve",
            )

    st.divider()

    for i, question in enumerate(get_video_questions()):
        with st.expander(f"Q{i+1}: {question}", expanded=(i==0)):
            uploaded = st.file_uploader(
                f"Upload video answer", type=["mp4","webm","mov","avi"], key=f"vid_{i}"
            )
            if uploaded:
                st.video(uploaded)
                if st.button(f"🔍 Transcribe & Score", key=f"btn_{i}"):
                    with st.spinner("Transcribing with Whisper (may take ~30s)…"):
                        path = save_video(uploaded, video_candidate or f"candidate_{i}")
                        transcript = transcribe_with_whisper(path)
                    assessment = assess_video_response(transcript, jd or "", question)
                    st.session_state.video_responses[i] = {
                        "question": question, "transcript": transcript, "assessment": assessment
                    }
                    st.rerun()

            resp = st.session_state.video_responses[i]
            if resp:
                st.markdown("**📝 Transcript:**")
                st.info(resp["transcript"])
                a = resp["assessment"]
                m1, m2 = st.columns(2)
                m1.metric("Score", f"{a['score']}/100")
                m2.markdown(f"**Feedback:** {a['feedback']}")
                if a["flags"]:
                    st.warning(f"Flags: {', '.join(a['flags'])}")
                st.progress(a["score"] / 100)

                # ── Accent / Transcription Override ───────────────────
                st.divider()
                st.markdown("**🗣️ Accent / Transcription Review**")
                st.caption(
                    "AI transcription may misrepresent candidates with strong accents. "
                    "If the transcript looks inaccurate, enable manual override below."
                )

                override_key     = f"override_enabled_{i}"
                manual_score_key = f"manual_score_{i}"
                manual_notes_key = f"manual_notes_{i}"

                if override_key not in st.session_state:
                    st.session_state[override_key] = False

                col_a, col_b = st.columns([1, 2])
                with col_a:
                    override_on = st.toggle(
                        "Enable Manual Override",
                        value=st.session_state[override_key],
                        key=f"toggle_{i}",
                        help="Turn on if the transcript looks wrong due to accent or audio quality"
                    )
                    st.session_state[override_key] = override_on

                if override_on:
                    with col_b:
                        st.info("✋ Manual review active — AI score will be replaced by your score below.")

                    st.markdown("**Corrected Transcript (optional):**")
                    corrected = st.text_area(
                        "Edit transcript if needed",
                        value=resp["transcript"],
                        key=f"corrected_transcript_{i}",
                        height=120,
                        label_visibility="collapsed"
                    )

                    sc1, sc2 = st.columns(2)
                    with sc1:
                        manual_score = st.slider(
                            "Your Score for this answer",
                            min_value=0, max_value=100,
                            value=st.session_state.get(manual_score_key, a["score"]),
                            key=f"slider_{i}"
                        )
                        st.session_state[manual_score_key] = manual_score
                    with sc2:
                        manual_notes = st.text_area(
                            "Recruiter Notes",
                            placeholder="e.g. Strong answer despite transcription errors — accent affected AI scoring",
                            value=st.session_state.get(manual_notes_key, ""),
                            key=f"notes_{i}",
                            height=100
                        )
                        st.session_state[manual_notes_key] = manual_notes

                    if st.button(f"✅ Apply Manual Override", key=f"apply_override_{i}"):
                        st.session_state.video_responses[i]["assessment"]["score"] = manual_score
                        st.session_state.video_responses[i]["assessment"]["feedback"] = (
                            f"[Manual Review] {manual_notes}" if manual_notes
                            else "[Manual Review] Score set by recruiter."
                        )
                        st.session_state.video_responses[i]["transcript"] = corrected
                        st.session_state.video_responses[i]["manual_override"] = True
                        st.session_state.video_responses[i]["recruiter_notes"] = manual_notes
                        st.success(f"✅ Override applied — score updated to {manual_score}/100")
                        st.rerun()

                if resp.get("manual_override"):
                    st.success("✋ This answer has been manually reviewed by a recruiter.")

    st.divider()
    completed = sum(1 for r in st.session_state.video_responses if r)
    st.markdown(f"**{completed}/{len(get_video_questions())} questions answered**")

    if completed > 0 and st.button("📊 Generate Video Report"):
        st.session_state.video_report = generate_video_report(
            [r for r in st.session_state.video_responses if r],
            video_candidate or "Candidate"
        )
        st.rerun()

    if st.session_state.video_report:
        r = st.session_state.video_report
        st.subheader("🎬 Video Assessment Report")
        st.metric("Overall Video Score", f"{r['overall_score']}/100")
        st.info(r["summary"])
        if st.button("🔄 Reset Videos"):
            st.session_state.video_responses = [None] * len(get_video_questions())
            st.session_state.video_report = None
            st.rerun()

    # ── Body Language Analysis — HR only ──────────────────────────────────
    if role == "HR":
        st.divider()
        st.subheader("🧍 Body Language Analysis")
        st.caption("Powered by MediaPipe — analyses eye contact, posture, hand gestures & facial expression locally.")

        analysed_videos = [
            (i, r) for i, r in enumerate(st.session_state.video_responses) if r
        ]

        if not analysed_videos:
            st.info("Transcribe at least one video above first, then run body language analysis here.")
        else:
            options = {f"Q{i+1}: {r['question'][:55]}...": i for i, r in analysed_videos}
            selected_label = st.selectbox("Select video to analyse", list(options.keys()))
            selected_idx   = options[selected_label]

            col1, col2 = st.columns([1, 1])
            with col1:
                if st.button("🔍 Analyse Body Language", type="primary"):
                    safe_name = "".join(
                        c if c.isalnum() else "_"
                        for c in (video_candidate or "candidate")
                    )
                    import glob, os
                    matches = glob.glob(f"video_submissions/{safe_name}_*.mp4") + \
                              glob.glob(f"video_submissions/{safe_name}_*.webm") + \
                              glob.glob(f"video_submissions/{safe_name}_*.mov")

                    if not matches:
                        st.error("Video file not found in video_submissions/ folder. Please re-upload.")
                    else:
                        video_path = sorted(matches)[-1]
                        with st.spinner("Analysing body language… (30–60 seconds)"):
                            result = analyse_body_language(video_path)
                        st.session_state.body_language_results[selected_idx] = result
                        st.rerun()

            with col2:
                if st.button("🗑️ Clear Results"):
                    st.session_state.body_language_results = {}
                    st.rerun()

            bl = st.session_state.body_language_results.get(selected_idx)
            if bl:
                if "error" in bl:
                    st.error(f"⚠️ {bl['error']}")
                else:
                    from agents.body_language_agent import format_body_language_report
                    report  = format_body_language_report(bl, video_candidate or "Candidate")
                    overall = report["overall_score"]
                    verdict = report["verdict"]
                    color   = bl.get("verdict_color", "green")

                    st.divider()

                    oc1, oc2 = st.columns([1, 2])
                    with oc1:
                        st.metric("Overall Body Language Score", f"{overall}/100")
                        st.markdown(f"**Rating:** :{color}[{verdict}]")
                    with oc2:
                        st.progress(overall / 100)
                        st.info(report["summary"])

                    st.divider()
                    st.markdown("**📊 Breakdown**")

                    breakdown = report.get("breakdown", {})
                    icons = {
                        "Eye Contact":       "👁️",
                        "Posture":           "🧍",
                        "Hand Gestures":     "🤲",
                        "Facial Expression": "😊",
                    }

                    cols = st.columns(4)
                    for col, (name, data) in zip(cols, breakdown.items()):
                        with col:
                            st.markdown(f"**{icons.get(name,'')} {name}**")
                            st.metric("Score", f"{data['score']}/100")
                            st.caption(f"**{data['label']}**")
                            st.caption(data["detail"])
                            st.progress(data["score"] / 100)

                    st.caption(f"Analysed {bl.get('frames_analysed', 0)} frames · {bl.get('duration_sec', 0)}s video")

# ══════════════════════════════════════════════════════
# PAGE 4 — AIRTABLE ATS  (HR only)
# ══════════════════════════════════════════════════════
elif active == "🗂️ Airtable ATS":
    st.subheader("🗂️ Airtable ATS")
    st.caption("Candidates are pushed to Airtable automatically using keys set in config.py.")

    with st.expander("📖 First-time Airtable Setup", expanded=False):
        st.markdown("""
**1.** Sign up free at [airtable.com](https://airtable.com)

**2.** Create a Base → name it `RecruitIQ ATS`

**3.** Create a `Candidates` table with these fields:

| Field | Type |
|---|---|
| Name | Single line text |
| Resume File | Single line text |
| Score | Number |
| Verdict | Single line text |
| Stage | Single select: New / Screening / Interview / Offer / Rejected |
| Skills | Long text |
| Explanation | Long text |
| Job Title | Single line text |
| Applied At | Date |
| Video Link | URL |
| Chat Summary | Long text |

**4.** Get API token → [airtable.com/create/tokens](https://airtable.com/create/tokens)
Scopes: `data.records:read`, `data.records:write`, `schema.bases:read`

**5.** Get Base ID from URL: `airtable.com/appXXXXXXXX/...`

**6.** Open `config.py` and paste both values:
```python
AIRTABLE_API_KEY = "patXXXXXXXX..."
AIRTABLE_BASE_ID = "appXXXXXXXX"
```
        """)

    st.divider()

    if not st.session_state.results:
        st.info("📄 Screen candidates in the Screening Results page first.")
    else:
        results = st.session_state.results
        enriched = [{**r, "chat_summary": st.session_state.chat_summary or "", "video_link": ""} for r in results]

        st.success(f"✅ {len(results)} candidates ready to push.")
        df = pd.DataFrame([{
            "Candidate": r["name"], "Score": f"{r['score']:.1f}",
            "Verdict": r["verdict"],
            "Chat Summary": "✅" if r.get("chat_summary") else "—",
        } for r in enriched])
        st.dataframe(df, use_container_width=True, hide_index=True)

        if not st.session_state.airtable_push_done:
            if st.button("🚀 Push All to Airtable", type="primary"):
                with st.spinner("Pushing to Airtable…"):
                    push_results = push_batch(enriched)
                ok  = sum(1 for r in push_results if r.get("success"))
                bad = len(push_results) - ok
                if ok:
                    st.success(f"✅ {ok} candidate(s) pushed successfully!")
                    st.session_state.airtable_push_done = True
                if bad:
                    st.error(f"❌ {bad} failed. Check AIRTABLE_API_KEY and AIRTABLE_BASE_ID in config.py")
        else:
            st.success("✅ Already pushed to Airtable.")
            if st.button("🔄 Push Again"):
                st.session_state.airtable_push_done = False
                st.rerun()

        st.divider()
        st.subheader("📋 Live Pipeline View")
        if st.button("🔃 Fetch from Airtable"):
            with st.spinner("Fetching records…"):
                records = fetch_candidates()
            if records:
                st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)
            else:
                st.warning("No records found. Check config.py credentials.")

# ══════════════════════════════════════════════════════
# PAGE 5 — INTERVIEW CALENDAR  (HR only)
# ══════════════════════════════════════════════════════
elif active == "📅 Interview Calendar":
    import datetime as dt

    st.subheader("📅 Interview Calendar")
    st.caption("Schedule interviews for shortlisted candidates and view them in a calendar.")

    st.markdown("### ➕ Schedule an Interview")

    shortlisted = [r for r in st.session_state.results if r.get("score", 0) >= 60] \
                  if st.session_state.results else []

    with st.form("schedule_form"):
        col1, col2 = st.columns(2)

        with col1:
            if shortlisted:
                candidate_options = [r["name"] for r in shortlisted]
                selected_candidate = st.selectbox(
                    "Select Candidate *",
                    options=candidate_options,
                    help="Only candidates with score ≥ 60 are shown"
                )
            else:
                selected_candidate = st.text_input(
                    "Candidate Name *",
                    placeholder="e.g. John Doe"
                )

            interview_date = st.date_input(
                "Interview Date *",
                min_value=dt.date.today(),
                value=dt.date.today()
            )

        with col2:
            interview_time = st.time_input(
                "Interview Time *",
                value=dt.time(10, 0)
            )

            interview_type = st.selectbox(
                "Interview Type",
                ["Video Call", "In-Person", "Phone", "Technical Round", "HR Round", "Final Round"]
            )

        interview_notes = st.text_area(
            "Notes (optional)",
            placeholder="e.g. Focus on Python and system design. Send Zoom link before interview.",
            height=80
        )

        submit = st.form_submit_button("📅 Add to Calendar", type="primary")

    if submit:
        name = selected_candidate if selected_candidate else ""
        if not name:
            st.error("Please select or enter a candidate name.")
        else:
            candidate_data = next((r for r in st.session_state.results if r["name"] == name), {})
            st.session_state.interviews.append({
                "candidate":  name,
                "date":       interview_date.strftime("%Y-%m-%d"),
                "time":       interview_time.strftime("%H:%M"),
                "type":       interview_type,
                "notes":      interview_notes,
                "score":      candidate_data.get("score", 0),
                "job_title":  candidate_data.get("job_title", ""),
                "status":     "Scheduled",
            })
            st.success(f"✅ Interview scheduled for **{name}** on **{interview_date.strftime('%B %d, %Y')}** at **{interview_time.strftime('%I:%M %p')}**")
            st.rerun()

    st.divider()
    st.markdown("### 📆 Scheduled Interviews")

    if not st.session_state.interviews:
        st.info("No interviews scheduled yet. Use the form above to add one.")
    else:
        interviews = sorted(
            st.session_state.interviews,
            key=lambda x: (x["date"], x["time"])
        )

        from itertools import groupby
        grouped = {}
        for iv in interviews:
            grouped.setdefault(iv["date"], []).append(iv)

        today    = dt.date.today().strftime("%Y-%m-%d")
        tomorrow = (dt.date.today() + dt.timedelta(days=1)).strftime("%Y-%m-%d")

        for date_str, day_interviews in sorted(grouped.items()):
            if date_str == today:
                date_label = f"📌 Today — {dt.datetime.strptime(date_str, '%Y-%m-%d').strftime('%B %d, %Y')}"
            elif date_str == tomorrow:
                date_label = f"🔜 Tomorrow — {dt.datetime.strptime(date_str, '%Y-%m-%d').strftime('%B %d, %Y')}"
            else:
                parsed = dt.datetime.strptime(date_str, "%Y-%m-%d")
                is_past = parsed.date() < dt.date.today()
                prefix = "✅" if is_past else "📅"
                date_label = f"{prefix} {parsed.strftime('%A, %B %d, %Y')}"

            st.markdown(f"#### {date_label}")

            for idx, iv in enumerate(day_interviews):
                status_colors = {
                    "Scheduled": "🟡",
                    "Completed": "🟢",
                    "Cancelled": "🔴",
                    "Rescheduled": "🟠",
                }
                status_icon = status_colors.get(iv["status"], "🟡")

                with st.container():
                    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])

                    with c1:
                        st.markdown(f"**👤 {iv['candidate']}**")
                        if iv.get("job_title"):
                            st.caption(f"🎯 {iv['job_title']}")
                        if iv.get("score"):
                            st.caption(f"Score: {iv['score']:.1f}/100")

                    with c2:
                        st.markdown(f"🕐 **{iv['time']}**")
                        st.caption(iv["type"])

                    with c3:
                        st.markdown(f"{status_icon} **{iv['status']}**")
                        if iv.get("notes"):
                            st.caption(iv["notes"][:60] + ("..." if len(iv["notes"]) > 60 else ""))

                    with c4:
                        global_idx = st.session_state.interviews.index(iv)

                        new_status = st.selectbox(
                            "Update",
                            ["Scheduled", "Completed", "Cancelled", "Rescheduled"],
                            index=["Scheduled", "Completed", "Cancelled", "Rescheduled"].index(iv["status"]),
                            key=f"status_{global_idx}",
                            label_visibility="collapsed"
                        )
                        if new_status != iv["status"]:
                            st.session_state.interviews[global_idx]["status"] = new_status
                            st.rerun()

                        if st.button("🗑️", key=f"del_{global_idx}", help="Remove"):
                            st.session_state.interviews.pop(global_idx)
                            st.rerun()

                st.markdown("---")

        st.divider()
        st.markdown("### 📊 Calendar Summary")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Scheduled",  len(interviews))
        m2.metric("Upcoming",         sum(1 for iv in interviews if iv["status"] == "Scheduled" and iv["date"] >= today))
        m3.metric("Completed",        sum(1 for iv in interviews if iv["status"] == "Completed"))
        m4.metric("Cancelled",        sum(1 for iv in interviews if iv["status"] == "Cancelled"))

        st.divider()
        if st.button("🗑️ Clear All Interviews", type="secondary"):
            st.session_state.interviews = []
            st.rerun()