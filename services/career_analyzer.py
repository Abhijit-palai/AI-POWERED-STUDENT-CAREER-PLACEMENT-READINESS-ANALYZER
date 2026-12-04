"""
raw form data
      |
      v
prepare_profile()  -> 12 clean variables
      |
      +--------------------------------+
      |                                |
      v                                v
CHAIN 1: recommend_careers      CHAIN 2: assess_readiness
CAREER_RECOMMENDATION_PROMPT    READINESS_SCORE_PROMPT
  + format_instructions           + format_instructions
      |                                |
      v                                v
Gemini model                    Gemini model
      |                                |
      v                                v
JSON text (a string)            JSON text (a string)
      |                                |
      v                                v
career_parser                   readiness_parser
(checks the rules)              (checks the rules)
      |                                |
      v                                v
CareerRecommendation object     ReadinessAssessment object
                                       |
                                       v
                                compute_score(weights)   <- Python maths
                                       |
                                       v
                                (56, "The score is based on 85%...")
"""

from models.model_settings import model
from parsers.parsers import career_parser , readiness_parser , CareerRecommendation , ReadinessAssessment , build_structured_chain , invoke_with_retry 
from prompts.career_prompt import CAREER_RECOMMENDATION_PROMPT , READINESS_SCORE_PROMPT , READINESS_WEIGHTS
from prompts.common import prepare_profile
from typing import Optional , Tuple

career_chain = build_structured_chain(CAREER_RECOMMENDATION_PROMPT , model , career_parser)
readiness_chain = build_structured_chain(READINESS_SCORE_PROMPT , model , readiness_parser)

def recommend_careers(raw_profile:dict) -> CareerRecommendation:
    """Suggest 1 to 3 job role """
    
    inputs = prepare_profile(raw_profile)
    return invoke_with_retry(career_chain , inputs)

def assess_readiness(raw_profile:dict) -> Tuple[ReadinessAssessment , Optional[int],str]:
    
    """The model scores each category , then python adds up the final score"""
    inputs = prepare_profile(raw_profile)
    assessment = invoke_with_retry(readiness_chain , inputs)
    score , explanation = assessment.compute_score(READINESS_WEIGHTS)
    return assessment , score , explanation


