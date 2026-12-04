"""
prompts/skill_prompt.py
-----------------------
Prompt template 2: Technical Skill Analysis
Prompt template 3: Skill Gap Analysis
Output type: structured -> PydanticOutputParser.

Variables: the 12 profile variables + format_instructions
(add format_instructions with prompt.partial(...), see the test file).
"""

from prompts.common import STRUCTURED_OUTPUT_RULES, build_prompt

# ---------------------------------------------------------------------
# Skill analysis: sort the student's skills by EVIDENCE
# ---------------------------------------------------------------------
SKILL_ANALYSIS_PROMPT = build_prompt(
    task_instructions="""Evaluate the skills the student listed against the selected target role.

Follow these steps:
1. Read the programming skills and technical skills the student listed.
2. For each listed skill decide the evidence level:
   - Demonstrated: a project, internship or certification in the profile clearly uses this skill.
   - Claimed only: the skill appears only in a skills list, with nothing that shows it.
3. Decide which listed skills are relevant to the selected target role. A skill that is not relevant is simply not relevant; do not treat it as a weakness.
4. Find skills that the target role normally needs but the student has not mentioned (missing or unverified).
5. Find relevant skills that need improvement: the evidence exists but is basic (for example only one small project).
6. Find skills that the projects clearly show, even if they were not listed in the skills list.

Rules for this task:
- Do not give numeric skill levels such as 7 out of 10. Describe the evidence in words.
- When you say a skill is demonstrated, name the project, internship or certification that shows it.
- State clearly any assumption you made about what the target role needs.
- Put anything uncertain or missing into the limitations.""",
    task_request=(
        "Analyze the technical skills of {student_name} for the target role: {target_role}."
    ),
    output_rules=STRUCTURED_OUTPUT_RULES,
)

# ---------------------------------------------------------------------
# Skill gap analysis: what does the ROLE need that the student lacks?
# ---------------------------------------------------------------------
SKILL_GAP_PROMPT = build_prompt(
    task_instructions="""Find the skill gaps of the student for the selected target role.

Follow these steps:
1. Decide the 5 to 8 most important skills for the selected target role, using what that role normally requires. Do NOT reuse a generic list; the list must fit this role.
2. State your assumptions clearly. Example: "For a Data Analyst, SQL and Excel are treated as high importance."
3. For each important skill, check the profile and write the current evidence in plain words, such as:
   - "Used in the Sales Prediction project"
   - "Listed only, no project shows it"
   - "Not mentioned"
4. Give each skill a role importance:
   - High: the role is very hard to do without it.
   - Medium: normally expected and useful.
   - Low: nice to have.
5. Put a skill in the gap list ONLY if it is missing, claimed only, or weakly shown. Skills with strong evidence are not gaps.
6. For every gap give ONE concrete recommendation, such as a practice activity or a small project. Do not name specific paid courses, websites or books.
7. Sort the gaps with High importance first.

If the profile shows strong evidence for every key skill, list the one or two skills with the weakest evidence and say clearly that the gaps are minor.
If the profile has too little information, say so in the limitations instead of guessing.""",
    task_request=(
        "Find the skill gaps of {student_name} for the target role: {target_role}."
    ),
    output_rules=STRUCTURED_OUTPUT_RULES,
)
