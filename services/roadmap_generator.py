from typing import Optional

from models.model_settings import model
from prompts.common import clean_text, prepare_profile
from prompts.roadmap_prompt import ROADMAP_PROMPT
from prompts.interview_prompt import INTERVIEW_PROMPT
from parsers.parsers import (
    InterviewPreparation,
    LearningRoadmap,
    SkillGapAnalysis,
    build_structured_chain,
    interview_parser,
    invoke_with_retry,
    roadmap_parser,
)

roadmap_chain = build_structured_chain(ROADMAP_PROMPT, model, roadmap_parser)
interview_chain = build_structured_chain(INTERVIEW_PROMPT, model, interview_parser)


def format_skill_gaps(gaps: Optional[SkillGapAnalysis]) -> str:
    """Turn the skill gap result into simple text for the {skill_gaps} slot."""
    if gaps is None:
        return "Not available"   # the prompt then finds the gaps from the profile itself
    lines = [
        f"- {g.skill} (importance: {g.role_importance}; current evidence: {g.current_evidence})"
        for g in gaps.skill_gaps
    ]
    return clean_text("\n".join(lines))


def generate_roadmap(raw_profile: dict, gaps: Optional[SkillGapAnalysis] = None) -> LearningRoadmap:
    """Step: build the learning roadmap from the profile and the skill gaps."""
    inputs = prepare_profile(raw_profile)
    inputs["skill_gaps"] = format_skill_gaps(gaps)
    return invoke_with_retry(roadmap_chain, inputs)


def generate_interview_prep(raw_profile: dict) -> InterviewPreparation:
    """Step: build the interview questions and revision topics."""
    inputs = prepare_profile(raw_profile)
    return invoke_with_retry(interview_chain, inputs)