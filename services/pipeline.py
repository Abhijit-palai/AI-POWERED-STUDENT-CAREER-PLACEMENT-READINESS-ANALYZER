"""
services/pipeline.py
Runs all 7 steps in order and builds the final report.
"""

from typing import Callable, Optional

from parsers.output_schemas import CareerAnalysisReport
from prompts.career_prompt import READINESS_WEIGHTS
from prompts.common import clean_text
from services.career_analyzer import assess_readiness, recommend_careers
from services.profile_analyzer import analyze_skills, find_skill_gaps, generate_profile_summary
from services.roadmap_generator import generate_interview_prep, generate_roadmap

TOTAL_STEPS = 7


def run_full_analysis(
    raw_profile: dict,
    on_step: Optional[Callable[[int, int, str], None]] = None,
) -> CareerAnalysisReport:
    """on_step(step_number, total_steps, message) is called before each step (for a progress bar)."""

    def step(number: int, message: str) -> None:
        if on_step:
            on_step(number, TOTAL_STEPS, message)

    step(1, "Writing the profile summary")
    summary = generate_profile_summary(raw_profile)

    step(2, "Analyzing your skills")
    skills = analyze_skills(raw_profile)

    step(3, "Finding skill gaps")
    gaps = find_skill_gaps(raw_profile)

    step(4, "Recommending job roles")
    careers = recommend_careers(raw_profile)

    step(5, "Scoring placement readiness")
    readiness, _, _ = assess_readiness(raw_profile)  # score is calculated again in from_parts

    step(6, "Building your learning roadmap")
    roadmap = generate_roadmap(raw_profile, gaps)

    step(7, "Preparing interview questions")
    interview = generate_interview_prep(raw_profile)

    return CareerAnalysisReport.from_parts(
        student_summary=summary,
        target_role=clean_text(raw_profile.get("target_role")),
        skills=skills,
        gaps=gaps,
        careers=careers,
        readiness=readiness,
        roadmap=roadmap,
        interview=interview,
        weights=READINESS_WEIGHTS,
    )