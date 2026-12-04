"""
parsers/output_schemas.py
-------------------------
Pydantic schemas (the SHAPE of every AI answer) + the output parsers.

How it connects to the prompts:
    prompt  --asks for-->  fields written here  --checked by-->  Pydantic
    The PydanticOutputParser turns these classes into "format instructions"
    that go into {format_instructions} in every structured prompt.

Needs pydantic v2 (comes with current LangChain):  pip install pydantic
"""

from typing import Annotated, Dict, List, Literal, Optional, Tuple, get_args

from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from pydantic import BaseModel, Field, StringConstraints, model_validator

# ======================================================================
# 0. Small building blocks used everywhere
# ======================================================================

# A string that is trimmed and can never be empty.
NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

# Only these three priority / importance values are allowed.
Priority = Literal["High", "Medium", "Low"]

# Only these 8 roles may be recommended (same list as prompts/career_prompt.py).
JobRole = Literal[
    "Data Analyst",
    "Data Scientist",
    "Machine Learning Engineer",
    "AI Engineer",
    "Generative AI Engineer",
    "Python Developer",
    "Business Intelligence Analyst",
    "Data Engineer",
]

# The 5 scoring categories (same names as the readiness prompt).
ReadinessCategory = Literal[
    "Technical Skills",
    "Project Experience",
    "Problem-Solving Skills",
    "Communication and Interview Preparation",
    "Resume and Portfolio Evidence",
]
READINESS_CATEGORIES = list(get_args(ReadinessCategory))


# ======================================================================
# 1. Skill analysis   (prompt: SKILL_ANALYSIS_PROMPT)
# ======================================================================
class SkillEvidence(BaseModel):
    skill: NonEmptyStr = Field(..., description="Name of the skill, for example SQL.")
    evidence_level: Literal["Demonstrated", "Claimed only"] = Field(
        ...,
        description=(
            "Demonstrated = a project, internship or certification clearly shows it. "
            "Claimed only = it appears only in a skills list."
        ),
    )
    evidence: NonEmptyStr = Field(
        ...,
        description="Where the profile shows it (name the project), or 'Listed only, no project shows it'.",
    )


class SkillAnalysis(BaseModel):
    relevant_skills: List[SkillEvidence] = Field(
        ..., min_length=1, description="Listed skills that matter for the target role, each with its evidence level."
    )
    missing_or_unverified_skills: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Skills the role needs that the student did not mention or cannot prove."
    )
    skills_needing_improvement: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Relevant skills where the evidence is only basic."
    )
    skills_supported_by_projects: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Skills that the projects clearly show."
    )
    assumptions: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Assumptions made about what the target role needs."
    )
    limitations: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Missing or uncertain information in the profile."
    )


# ======================================================================
# 2. Skill gap analysis   (prompt: SKILL_GAP_PROMPT)
# ======================================================================
class SkillGapItem(BaseModel):
    skill: NonEmptyStr = Field(..., description="The missing or weak skill.")
    current_evidence: NonEmptyStr = Field(
        ..., description="What the profile shows now, for example 'Not mentioned'."
    )
    role_importance: Priority = Field(
        ..., description="How important the skill is for the target role: High, Medium or Low."
    )
    recommendation: NonEmptyStr = Field(..., description="One concrete action to close the gap.")


class SkillGapAnalysis(BaseModel):
    assumptions: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Clear assumptions about which skills the role needs."
    )
    skill_gaps: List[SkillGapItem] = Field(
        ..., min_length=1, max_length=10, description="Gaps, with High importance first."
    )
    limitations: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Missing or uncertain information in the profile."
    )


# ======================================================================
# 3. Career recommendation   (prompt: CAREER_RECOMMENDATION_PROMPT)
# ======================================================================
class RoleRecommendation(BaseModel):
    job_title: JobRole = Field(..., description="Exactly one role from the allowed list.")
    reason: NonEmptyStr = Field(
        ..., description="Why this role fits. Must name a real skill, project or internship from the profile."
    )
    relevant_skills: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Skills from the profile that fit this role."
    )
    missing_skills: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Skills this role needs that the profile does not show."
    )
    suggested_preparation: NonEmptyStr = Field(
        ..., description="One or two concrete preparation actions."
    )


class CareerRecommendation(BaseModel):
    recommended_roles: List[RoleRecommendation] = Field(
        ..., min_length=1, max_length=3, description="1 to 3 roles, best fit first. The target role comes first."
    )
    limitations: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Missing or uncertain information in the profile."
    )


# ======================================================================
# 4. Readiness score   (prompt: READINESS_SCORE_PROMPT)
#    The model gives scores per category. PYTHON adds them up.
# ======================================================================
class CategoryScore(BaseModel):
    category: ReadinessCategory = Field(..., description="Exactly one of the five category names.")
    score: Optional[float] = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="A number from 0.0 to 1.0, or null when the profile has no evidence for this category.",
    )
    evidence_used: NonEmptyStr = Field(
        ..., description="The part of the profile used for this score, or 'No evidence provided'."
    )
    reason: NonEmptyStr = Field(..., description="A short reason in simple words.")


class ReadinessAssessment(BaseModel):
    category_scores: List[CategoryScore] = Field(
        ..., min_length=5, max_length=5, description="One entry for each of the 5 categories."
    )

    @model_validator(mode="after")
    def each_category_exactly_once(self):
        names = sorted(item.category for item in self.category_scores)
        if names != sorted(READINESS_CATEGORIES):
            raise ValueError("Each of the 5 readiness categories must appear exactly once.")
        return self

    def unscored_categories(self) -> List[str]:
        """Categories with score = null (not enough evidence)."""
        return [item.category for item in self.category_scores if item.score is None]

    def compute_score(self, weights: Dict[str, float]) -> Tuple[Optional[int], str]:
        """Weighted score out of 100:  R = sum(Wi * Si), using only scored categories.

        Categories with score = null are LEFT OUT and the weights that remain
        are scaled back up to 100 percent. Nothing is silently set to 0 or 1.
        Returns (score_or_None, explanation_text).
        """
        scored = [item for item in self.category_scores if item.score is not None]
        covered = sum(weights[item.category] for item in scored)

        if covered == 0:
            return None, (
                "A readiness score is not available because the profile has too little "
                "evidence to score any category."
            )

        weighted_total = sum(weights[item.category] * item.score for item in scored)
        normalized = weighted_total / covered
        score = round(100 * normalized)

        parts = ", ".join(f"{item.category} {item.score:.2f}" for item in scored)
        skipped = self.unscored_categories()
        text = (
            f"The score is based on {covered * 100:.0f}% of the rubric. "
            f"Category scores: {parts}. "
            f"Weighted total {weighted_total:.2f} divided by {covered:.2f} = {normalized:.2f}, "
            f"so {score}/100."
        )
        if skipped:
            text += (
                " Not scored because of insufficient evidence: " + ", ".join(skipped) + "."
            )
        text += " This is an educational self-assessment, not a prediction of getting a job."
        return score, text


# ======================================================================
# 5. Learning roadmap   (prompt: ROADMAP_PROMPT)
# ======================================================================
class RoadmapItem(BaseModel):
    skill: NonEmptyStr = Field(..., description="Skill to learn.")
    why_important: NonEmptyStr = Field(..., description="Why it matters for the target role.")
    activity: NonEmptyStr = Field(..., description="One concrete learning activity.")
    expected_outcome: NonEmptyStr = Field(..., description="What the student can show or explain afterwards.")
    priority: Priority = Field(..., description="High, Medium or Low.")
    duration: NonEmptyStr = Field(..., description="For example '2 weeks'.")


class LearningRoadmap(BaseModel):
    roadmap_items: List[RoadmapItem] = Field(
        ..., min_length=1, max_length=8, description="4 to 8 items in learning order (fewer only if the profile is very thin)."
    )
    limitations: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Missing or uncertain information in the profile."
    )


# ======================================================================
# 6. Interview preparation   (prompt: INTERVIEW_PROMPT)
# ======================================================================
class InterviewQuestion(BaseModel):
    question: NonEmptyStr = Field(..., description="The question or exercise. Do not write the answer.")
    focus: NonEmptyStr = Field(..., description="The skill or topic this question tests.")


class InterviewPreparation(BaseModel):
    technical_questions: List[InterviewQuestion] = Field(..., min_length=1, max_length=5)
    programming_exercises: List[InterviewQuestion] = Field(..., min_length=1, max_length=4)
    project_questions: List[InterviewQuestion] = Field(..., min_length=1, max_length=4)
    hr_questions: List[InterviewQuestion] = Field(..., min_length=1, max_length=4)
    revision_topics: List[NonEmptyStr] = Field(..., min_length=1, max_length=8)
    limitations: List[NonEmptyStr] = Field(
        ..., min_length=1, description="Missing or uncertain information in the profile."
    )


# ======================================================================
# 7. The FINAL report (built by your Python code, NOT written by the model)
# ======================================================================
class CareerAnalysisReport(BaseModel):
    student_summary: NonEmptyStr
    target_role: NonEmptyStr
    strengths: List[NonEmptyStr] = Field(..., min_length=1)
    skill_gaps: List[SkillGapItem] = Field(..., min_length=1)
    recommended_roles: List[RoleRecommendation] = Field(..., min_length=1)
    readiness_score: Optional[float] = Field(
        ..., ge=0, le=100, description="0 to 100, or null when there is not enough evidence."
    )
    score_explanation: NonEmptyStr
    learning_roadmap: List[RoadmapItem] = Field(..., min_length=1)
    interview_preparation: InterviewPreparation
    limitations: List[NonEmptyStr] = Field(..., min_length=1)

    @classmethod
    def from_parts(
        cls,
        *,
        student_summary: str,
        target_role: str,
        skills: SkillAnalysis,
        gaps: SkillGapAnalysis,
        careers: CareerRecommendation,
        readiness: ReadinessAssessment,
        roadmap: LearningRoadmap,
        interview: InterviewPreparation,
        weights: Dict[str, float],
    ) -> "CareerAnalysisReport":
        """Join the results of the separate steps into one report."""
        # Strengths = skills that are really DEMONSTRATED (not just claimed).
        strengths = [
            f"{item.skill}: {item.evidence}"
            for item in skills.relevant_skills
            if item.evidence_level == "Demonstrated"
        ]
        if not strengths:
            strengths = [
                "No skill is clearly demonstrated in the profile yet, so strengths cannot be confirmed."
            ]

        score, explanation = readiness.compute_score(weights)

        # Merge limitations from every step (no duplicates).
        limitations: List[str] = []
        groups = [
            skills.limitations,
            gaps.limitations,
            careers.limitations,
            roadmap.limitations,
            interview.limitations,
        ]
        for group in groups:
            for item in group:
                if item not in limitations:
                    limitations.append(item)
        skipped = readiness.unscored_categories()
        if skipped:
            limitations.append("Not enough evidence to score: " + ", ".join(skipped) + ".")

        return cls(
            student_summary=student_summary,
            target_role=target_role,
            strengths=strengths,
            skill_gaps=gaps.skill_gaps,
            recommended_roles=careers.recommended_roles,
            readiness_score=score,
            score_explanation=explanation,
            learning_roadmap=roadmap.roadmap_items,
            interview_preparation=interview,
            limitations=limitations,
        )


# ======================================================================
# 8. The parsers (one per prompt)
# ======================================================================
profile_summary_parser = StrOutputParser()  # plain text
skill_analysis_parser = PydanticOutputParser(pydantic_object=SkillAnalysis)
skill_gap_parser = PydanticOutputParser(pydantic_object=SkillGapAnalysis)
career_parser = PydanticOutputParser(pydantic_object=CareerRecommendation)
readiness_parser = PydanticOutputParser(pydantic_object=ReadinessAssessment)
roadmap_parser = PydanticOutputParser(pydantic_object=LearningRoadmap)
interview_parser = PydanticOutputParser(pydantic_object=InterviewPreparation)


# ======================================================================
# 9. Helpers: build a chain, and handle invalid output
# ======================================================================
def build_structured_chain(prompt, llm, parser):
    """prompt -> chat model -> parser, with the format instructions filled in."""
    prompt = prompt.partial(format_instructions=parser.get_format_instructions())
    return prompt | llm | parser


class AnalysisParseError(Exception):
    """The model answered, but not in the expected structure (even after retries)."""


def invoke_with_retry(chain, inputs: dict, max_attempts: int = 2):
    """Run the chain. If the answer cannot be parsed, ask the model again.

    Only PARSING problems are retried. Other errors (API key, network, provider)
    are not caught here: handle them in your service / app code.
    """
    last_error = None
    for _ in range(max_attempts):
        try:
            return chain.invoke(inputs)
        except OutputParserException as error:
            last_error = error
    raise AnalysisParseError(
        "The AI answer could not be read in the expected format. Please try again."
    ) from last_error