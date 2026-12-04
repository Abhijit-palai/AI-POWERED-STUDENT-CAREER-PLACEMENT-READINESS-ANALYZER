"""
prompts/profile_prompt.py
-------------------------
Prompt template 1: Student Profile Summary.
Output type: plain text  -> use StrOutputParser (no format_instructions needed).

Variables: the 12 profile variables (see prompts/common.py).
"""

from prompts.common import PLAIN_TEXT_RULES, build_prompt

PROFILE_SUMMARY_PROMPT = build_prompt(
    task_instructions="""Write a short profile summary of the student in ONE paragraph of 80 to 120 words.
Cover these points, in this order:
1. Educational background (qualification, branch, graduation year, academic score).
2. Technical background (programming and technical skills).
3. Project experience (name the projects that were provided).
4. Career interest and selected target role.
5. Overall observations: state one clear strength and one clear area where evidence is missing.

Write in the third person and use the student's name.
Mention only facts from the profile. If a part is "Not provided", say plainly that it was not provided.
Do not give scores, advice or job predictions in this task.""",
    task_request="Write the profile summary for {student_name} now.",
    output_rules=PLAIN_TEXT_RULES,
)
