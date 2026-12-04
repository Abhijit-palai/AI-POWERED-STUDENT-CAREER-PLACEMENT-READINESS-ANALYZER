"""
app.py - Streamlit interface.   Run with:  streamlit run app.py

Screens: Home -> Profile Form -> Dashboard -> Learning Roadmap -> Interview Prep
"""

from datetime import date

import streamlit as st

from parsers.parsers import AnalysisParseError
from prompts.career_prompt import ALLOWED_ROLES
from utils.validators import finalize_profile, validate_profile

st.set_page_config(page_title="Student Career Analyzer", page_icon="🎓", layout="wide")

PAGES = ["Home", "Profile Form", "Dashboard", "Learning Roadmap", "Interview Prep"]
QUALIFICATIONS = ["B.Tech", "B.E", "B.Sc", "BCA", "MCA", "M.Tech", "M.Sc", "Other"]
BRANCHES = ["CSE", "IT", "ECE", "EEE", "Mechanical", "Civil", "Data Science", "Other"]
SCORE_TYPES = ["CGPA", "Percentage"]
SCALES = [10, 4, 5]
PRIORITY_ICON = {"High": "🔴 High", "Medium": "🟠 Medium", "Low": "🟢 Low"}
DISCLAIMER = (
    "These results are advisory and educational. The readiness score is a self-assessment "
    "based only on the information you entered. It does not predict whether you will get a job "
    "and must not be used as the only basis for any hiring decision."
)


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------
def go_to(page: str) -> None:
    st.session_state.current_page = page
    st.rerun()


def option_index(options: list, value) -> int:
    return options.index(value) if value in options else 0


def friendly_error(error: Exception) -> str:
    """Turn a technical error into a safe message (never shows keys or raw details)."""
    text = str(error).lower()
    if any(w in text for w in ("api key", "api_key", "permission", "unauthenticated", "401", "403")):
        return "The AI service rejected the API key. Check GOOGLE_API_KEY in your .env file."
    if any(w in text for w in ("429", "quota", "rate limit", "resource exhausted", "resource_exhausted")):
        return "The AI service is busy or the free quota is used up. Wait a minute and try again."
    if any(w in text for w in ("connect", "timeout", "timed out", "network", "dns")):
        return "Could not reach the AI service. Check your internet connection and try again."
    return "Something went wrong while contacting the AI service. Please try again."


def run_analysis(profile: dict):
    """Run the 7 steps with a progress bar. Returns the report, or None if it failed."""
    progress = st.progress(0.0, text="Starting...")

    def on_step(step: int, total: int, message: str) -> None:
        progress.progress((step - 1) / total, text=f"Step {step} of {total}: {message}")

    try:
        # Imported here so a missing API key shows a friendly message instead of a crash.
        from services.pipeline import run_full_analysis

        report = run_full_analysis(profile, on_step=on_step)
    except AnalysisParseError as error:
        progress.empty()
        st.error(str(error))
        return None
    except Exception as error:  # API, network, key problems
        progress.empty()
        st.error(friendly_error(error))
        st.caption(f"Technical detail: {type(error).__name__}")
        return None

    progress.empty()
    return report


# ----------------------------------------------------------------------
# Screen 1: Home
# ----------------------------------------------------------------------
def page_home() -> None:
    st.title("🎓 AI-Powered Student Career & Placement Readiness Analyzer")
    st.write(
        "Enter your education, skills and projects. The app analyzes your profile with AI and "
        "gives you a structured career report."
    )
    st.subheader("What you get")
    st.markdown(
        "- A short profile summary\n"
        "- Strengths backed by evidence from your profile\n"
        "- Skill gaps for your chosen job role\n"
        "- Suitable job role recommendations\n"
        "- A placement readiness score with an explanation\n"
        "- A personalized learning roadmap\n"
        "- Interview questions and revision topics"
    )
    st.caption(DISCLAIMER)
    if st.button("Start Analysis", type="primary"):
        go_to("Profile Form")


# ----------------------------------------------------------------------
# Screen 2: Student profile form
# ----------------------------------------------------------------------
def page_form() -> None:
    st.header("Student Profile")
    saved = st.session_state.get("profile", {})

    with st.form("profile_form"):
        st.subheader("1. Personal and academic details")
        c1, c2 = st.columns(2)
        name = c1.text_input("Student name *", value=saved.get("student_name", ""))
        email = c2.text_input("Email (optional, never sent to the AI)", value=saved.get("email", ""))
        qualification = c1.selectbox(
            "Qualification", QUALIFICATIONS, index=option_index(QUALIFICATIONS, saved.get("qualification"))
        )
        branch = c2.selectbox("Branch", BRANCHES, index=option_index(BRANCHES, saved.get("branch")))
        graduation_year = c1.number_input(
            "Graduation year (expected or completed)",
            min_value=1990, max_value=2040, step=1,
            value=int(saved.get("graduation_year", date.today().year)),
        )
        score = c2.text_input("Academic score (optional)", value=saved.get("academic_score", ""))
        score_type = c1.selectbox(
            "Score type", SCORE_TYPES, index=option_index(SCORE_TYPES, saved.get("score_type"))
        )
        score_scale = c2.selectbox(
            "CGPA scale (ignored for percentage)", SCALES, index=option_index(SCALES, saved.get("score_scale"))
        )

        st.subheader("2. Technical skills")
        programming = st.text_input(
            "Programming skills * (separate with commas)", value=saved.get("programming_skills", ""),
            placeholder="Python, Java",
        )
        technical = st.text_input(
            "Technical skills * (separate with commas)", value=saved.get("technical_skills", ""),
            placeholder="SQL, Pandas, Machine Learning, Power BI",
        )

        st.subheader("3. Project and experience")
        projects = st.text_area(
            "Projects (what you built and what you did)", value=saved.get("projects", ""), height=120
        )
        internship = st.text_area(
            "Internship experience (if any)", value=saved.get("internship_experience", ""), height=80
        )
        certifications = st.text_area(
            "Certifications", value=saved.get("certifications", ""), height=80
        )

        st.subheader("4. Career preferences")
        career_interest = st.selectbox(
            "Career interest", ALLOWED_ROLES, index=option_index(ALLOWED_ROLES, saved.get("career_interest"))
        )
        target_role = st.selectbox(
            "Preferred job role *", ALLOWED_ROLES, index=option_index(ALLOWED_ROLES, saved.get("target_role"))
        )

        submitted = st.form_submit_button("Analyze my profile", type="primary")

    if not submitted:
        return

    raw = {
        "student_name": name, "email": email, "qualification": qualification, "branch": branch,
        "graduation_year": int(graduation_year), "academic_score": score,
        "score_type": score_type, "score_scale": score_scale,
        "programming_skills": programming, "technical_skills": technical,
        "projects": projects, "internship_experience": internship,
        "certifications": certifications, "career_interest": career_interest,
        "target_role": target_role,
    }
    st.session_state.profile = raw  # remember what the user typed

    result = validate_profile(raw)
    if not result.is_valid:
        for message in result.errors:
            st.error(message)
        return

    report = run_analysis(finalize_profile(raw))
    if report is not None:
        st.session_state.report = report
        st.session_state.warnings = result.warnings
        go_to("Dashboard")


# ----------------------------------------------------------------------
# Screen 3: Analysis dashboard
# ----------------------------------------------------------------------
def page_dashboard() -> None:
    report = st.session_state.get("report")
    if report is None:
        st.info("No report yet. Fill in the Profile Form first.")
        return

    name = st.session_state.get("profile", {}).get("student_name", "Student")
    st.header(f"Career Readiness Report: {name}")
    st.write(f"**Target role:** {report.target_role}")

    for message in st.session_state.get("warnings", []):
        st.warning(message)

    left, right = st.columns([1, 3])
    if report.readiness_score is None:
        left.metric("Readiness score", "N/A")
        right.info("There is not enough evidence in the profile to calculate a score.")
    else:
        left.metric("Readiness score", f"{report.readiness_score:.0f} / 100")
        right.progress(min(max(report.readiness_score / 100, 0.0), 1.0))
    with st.expander("How was this score calculated?"):
        st.write(report.score_explanation)

    st.subheader("Profile summary")
    st.write(report.student_summary)

    st.subheader("Strengths")
    for item in report.strengths:
        st.markdown(f"- {item}")

    st.subheader("Skill gaps")
    st.table([
        {
            "Skill": g.skill,
            "Current evidence": g.current_evidence,
            "Importance": PRIORITY_ICON[g.role_importance],
            "Recommendation": g.recommendation,
        }
        for g in report.skill_gaps
    ])

    st.subheader("Career recommendations")
    for role in report.recommended_roles:
        with st.expander(role.job_title, expanded=True):
            st.write(role.reason)
            st.markdown("**Relevant skills:** " + ", ".join(role.relevant_skills))
            st.markdown("**Missing skills:** " + ", ".join(role.missing_skills))
            st.markdown("**Suggested preparation:** " + role.suggested_preparation)

    st.subheader("Limitations")
    for item in report.limitations:
        st.markdown(f"- {item}")
    st.caption(DISCLAIMER)


# ----------------------------------------------------------------------
# Screen 4: Learning roadmap
# ----------------------------------------------------------------------
def page_roadmap() -> None:
    report = st.session_state.get("report")
    if report is None:
        st.info("No report yet. Fill in the Profile Form first.")
        return

    st.header("Your Learning Roadmap")
    st.table([
        {
            "Priority": PRIORITY_ICON[item.priority],
            "Skill": item.skill,
            "Why it matters": item.why_important,
            "Activity": item.activity,
            "Expected outcome": item.expected_outcome,
            "Duration": item.duration,
        }
        for item in report.learning_roadmap
    ])
    st.caption(DISCLAIMER)


# ----------------------------------------------------------------------
# Screen 5: Interview preparation
# ----------------------------------------------------------------------
def page_interview() -> None:
    report = st.session_state.get("report")
    if report is None:
        st.info("No report yet. Fill in the Profile Form first.")
        return

    prep = report.interview_preparation
    st.header("Interview Preparation")
    sections = [
        ("Technical interview questions", prep.technical_questions),
        ("Coding practice", prep.programming_exercises),
        ("Project explanation questions", prep.project_questions),
        ("HR interview questions", prep.hr_questions),
    ]
    for title, questions in sections:
        st.subheader(title)
        for q in questions:
            st.markdown(f"- {q.question}  \n  *Tests: {q.focus}*")

    st.subheader("Topics to revise")
    for topic in prep.revision_topics:
        st.markdown(f"- {topic}")
    st.caption(DISCLAIMER)


# ----------------------------------------------------------------------
# Navigation
# ----------------------------------------------------------------------
if "current_page" not in st.session_state:
    st.session_state.current_page = "Home"

choice = st.sidebar.radio("Go to", PAGES, index=PAGES.index(st.session_state.current_page))
if choice != st.session_state.current_page:
    go_to(choice)
st.sidebar.caption("Your data is used only to build this report.")

{
    "Home": page_home,
    "Profile Form": page_form,
    "Dashboard": page_dashboard,
    "Learning Roadmap": page_roadmap,
    "Interview Prep": page_interview,
}[st.session_state.current_page]()