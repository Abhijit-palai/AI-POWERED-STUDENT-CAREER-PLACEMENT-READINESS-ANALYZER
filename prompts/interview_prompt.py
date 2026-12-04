"""
prompts/interview_prompt.py
---------------------------
Prompt template 7: Interview Preparation
Output type: structured -> PydanticOutputParser.

Variables: the 12 profile variables + format_instructions.
"""

from prompts.common import STRUCTURED_OUTPUT_RULES, build_prompt

INTERVIEW_PROMPT = build_prompt(
    task_instructions="""Prepare interview practice material for the student, for the selected target role.

Create these question groups:
1. Technical questions: 3 questions.
2. Programming exercises: 2 exercises. Each one must be solvable in about 15 to 20 minutes, in a programming language the student listed. If no language was listed, use Python.
3. Project explanation questions: 2 questions.
4. HR questions: 2 questions.
5. Revision topics: 4 to 6 topics the student should revise.

Rules for the questions:
- Base the technical questions and exercises mainly on the skills the student claims and on the core skills of the target role. You may include at most 2 questions on core role skills the student did NOT list, and make that clear in the question.
- Project questions must name the student's real projects from the profile. If no projects were provided, ask general questions about how the student would build a project for this role, and say in the limitations that no projects were given.
- Match the difficulty to the evidence in the profile. For a fresher with basic evidence, ask fresher-level questions.
- Write only the questions and exercises. Do NOT write the answers.
- HR questions must be professional and about work, learning and goals. Never ask about age, marital status, religion, caste, family background, health or other personal matters.
- Do not ask about tools or topics that have nothing to do with the target role.""",
    task_request=(
        "Prepare the interview practice material for {student_name} for the target role: {target_role}."
    ),
    output_rules=STRUCTURED_OUTPUT_RULES,
)
