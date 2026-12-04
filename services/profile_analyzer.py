"""
raw form data (Python dict)
        |
        v
prepare_profile()          cleans text, fills empty fields with "Not provided"
        |
        v
12 clean variables
        |
        v
PROFILE_SUMMARY_PROMPT     guardrail rules + task + student data
        |
        v
Gemini model               writes the summary
        |
        v
StrOutputParser            takes the text out of the model's message
        |
        v
one plain string           "Rahul is a B.Tech ..."
"""

from models.model_settings import model
from prompts.profile_prompt import PROFILE_SUMMARY_PROMPT
from parsers.parsers import profile_summary_parser
from prompts.common import prepare_profile

profile_summary_chain = PROFILE_SUMMARY_PROMPT | model | profile_summary_parser

def generate_profile_summary(raw_profile:dict) -> str:
    inputs = prepare_profile(raw_profile)
    return profile_summary_chain.invoke(inputs)