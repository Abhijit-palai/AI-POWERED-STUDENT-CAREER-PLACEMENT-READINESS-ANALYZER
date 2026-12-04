from models.model_settings import model
from prompts.profile_prompt import PROFILE_SUMMARY_PROMPT
from parsers.parsers import profile_summary_parser
from prompts.common import prepare_profile

profile_summary_chain = PROFILE_SUMMARY_PROMPT | model | profile_summary_parser

def generate_profile_summary(raw_profile:dict) -> str:
    inputs = prepare_profile(raw_profile)
    return profile_summary_chain.invoke(inputs)