"""
prompts/roadmap_prompt.py
-------------------------
Prompt template 6: Personalized Learning Roadmap
Output type: structured -> PydanticOutputParser.

Variables: the 12 profile variables + skill_gaps + format_instructions.
  skill_gaps = the skill gap result from the earlier step, as text.
               If you do not have it, pass "Not available" and the model
               will find the gaps from the profile itself.
"""

from prompts.common import STRUCTURED_OUTPUT_RULES, build_prompt

ROADMAP_PROMPT = build_prompt(
    task_instructions="""Create a personalized learning roadmap that helps the student improve for the selected target role.

Follow these steps:
1. Use the <skill_gaps> section as the main input. If it says "Not available", work out the gaps from the profile.
2. Create 4 to 8 roadmap items. Every item must connect to a real gap or weak evidence. Do not add filler topics.
3. For every item give:
   - the skill to learn,
   - why this skill matters for the selected target role,
   - one concrete learning activity (something the student can do and finish),
   - the expected outcome (something the student can show or explain afterwards),
   - the priority: High, Medium or Low,
   - the suggested duration, such as "1 week" or "2 weeks".
4. Put items in a sensible learning order: basics first, then skills that build on them. High priority items come before Low priority items.
5. Keep the whole plan realistic: the total duration must be 12 weeks or less for a student who studies part-time.
6. If the portfolio evidence is weak, include one item that builds a project and puts it on GitHub.
7. Describe kinds of activities (for example "solve practice problems on joins and subqueries"). Do not invent course names, links, books or authors.
8. If the profile is too thin to plan well, make a short general plan for the target role and say in the limitations that it is general.""",
    task_request=(
        "Create the learning roadmap for {student_name} for the target role: {target_role}."
    ),
    output_rules=STRUCTURED_OUTPUT_RULES,
    extra_context="<skill_gaps>\n{skill_gaps}\n</skill_gaps>",
)
