"""
prompts/career_prompt.py
------------------------
Prompt template 4: Career (Job Role) Recommendation
Prompt template 5: Placement Readiness Score
Output type: structured -> PydanticOutputParser.

IMPORTANT DESIGN CHOICE
The model only gives a score (0 to 1, or null) for EACH category.
Your Python code calculates the final weighted score, because language
models are not reliable at arithmetic.

Variables: the 12 profile variables + format_instructions.
"""

from prompts.common import STRUCTURED_OUTPUT_RULES, build_prompt

# Only these roles may be recommended (the 8 domains from the project PDF).
ALLOWED_ROLES = [
    "Data Analyst",
    "Data Scientist",
    "Machine Learning Engineer",
    "AI Engineer",
    "Generative AI Engineer",
    "Python Developer",
    "Business Intelligence Analyst",
    "Data Engineer",
]

# Weights for the final score. Used by your Python code, not by the model.
READINESS_WEIGHTS = {
    "Technical Skills": 0.30,
    "Project Experience": 0.25,
    "Problem-Solving Skills": 0.15,
    "Communication and Interview Preparation": 0.15,
    "Resume and Portfolio Evidence": 0.15,
}

_ROLE_LIST = ", ".join(ALLOWED_ROLES)

CAREER_RECOMMENDATION_PROMPT = build_prompt(
    task_instructions=(
        "Recommend suitable job roles for the student. You may recommend ONLY roles "
        "from this list: " + _ROLE_LIST + ".\n"
        """
Follow these steps:
1. First evaluate the selected target role honestly. Always include it as the FIRST recommendation, even if the fit is low. In the reason, say whether the fit is strong, moderate or early-stage.
2. Add up to 2 more roles from the list, but ONLY if the profile contains real evidence for them. If there is no evidence for another role, do not add one.
3. For every role give:
   - the job title (exactly as written in the list),
   - the reason: it must name at least one specific skill, project, internship or certification from the profile,
   - relevant existing skills (only skills that are in the profile),
   - missing skills (what this role normally needs but the profile does not show),
   - suggested preparation: one or two concrete actions.
4. The skills for each role must be different where the roles are different. Do not copy the same skills into every role.
5. Do not recommend a role because it is popular or well paid.
6. Order the roles from the best fit to the weakest fit.
7. If the profile is too thin to support a recommendation, say so in the limitations and keep the answer short."""
    ),
    task_request=(
        "Recommend job roles for {student_name}. The selected target role is: {target_role}."
    ),
    output_rules=STRUCTURED_OUTPUT_RULES,
)

READINESS_SCORE_PROMPT = build_prompt(
    task_instructions="""Assess the placement readiness of the student in 5 categories. Judge the student as an entry-level candidate preparing for placements, not as an experienced professional. Judge against the selected target role.

Give a score between 0.0 and 1.0 for each category, using these exact category names:
1. Technical Skills (weight 30 percent)
2. Project Experience (weight 25 percent)
3. Problem-Solving Skills (weight 15 percent)
4. Communication and Interview Preparation (weight 15 percent)
5. Resume and Portfolio Evidence (weight 15 percent)

Scoring guide (use the same guide for every student):
- Technical Skills: 0.0 to 0.2 = no relevant skills. 0.3 to 0.4 = a few relevant skills, none shown in projects. 0.5 to 0.6 = several relevant skills, some shown in projects. 0.7 to 0.8 = most core skills for the role are shown in projects or internship. 0.9 to 1.0 = nearly all core skills shown in depth, with advanced work.
- Project Experience: 0.0 to 0.1 = the student clearly has no projects. 0.2 to 0.4 = one basic project. 0.5 to 0.6 = two or more relevant projects. 0.7 to 0.8 = relevant projects with a full workflow (data, model or app, evaluation). 0.9 to 1.0 = strong end-to-end projects, plus internship or deployment.
- Problem-Solving Skills: base it on evidence such as coding practice, algorithm work, competitive programming, hackathons or problem-heavy projects. If there is no evidence at all, use null (not a low score).
- Communication and Interview Preparation: base it on evidence such as internship teamwork, presentations, mock interviews or communication certifications. If there is no evidence, use null.
- Resume and Portfolio Evidence: base it on how clearly projects are described (tools, steps, results), plus certifications, internships and any mention of GitHub or a portfolio. If almost nothing is described, use a low score; if the profile is empty, use null.

Missing evidence rule (very important):
- If the profile gives NO information to judge a category, the score must be null. Do not use 0.0 and do not use a perfect score.
- Use 0.0 to 0.1 only when the profile clearly shows there is nothing (for example, the student states "no projects").

For every category also give:
- the evidence you used (quote or describe the exact part of the profile),
- a short reason in simple words.

Do NOT calculate a total score. The application will calculate it.
Remember: this is an educational self-assessment, not a prediction of getting a job.""",
    task_request=(
        "Score the placement readiness of {student_name} for the target role: {target_role}."
    ),
    output_rules=STRUCTURED_OUTPUT_RULES,
)
