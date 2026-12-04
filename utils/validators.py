"""
utils/validators.py
-------------------
Checks the student's form input BEFORE any AI is called.

  validate_profile(raw)  -> ValidationResult(errors, warnings)
  finalize_profile(raw)  -> cleaned copy of the profile, ready for the services

Errors   = the input is wrong or missing something required -> stop, ask the user to fix it.
Warnings = the analysis can still run, but evidence is missing -> tell the user.

(The Pydantic schemas check the AI's OUTPUT. This file checks the user's INPUT.)
"""

import math
import re
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional, Tuple

from prompts.career_prompt import ALLOWED_ROLES

MAX_NAME_LENGTH = 100
MAX_SKILL_LENGTH = 50
MAX_SKILLS = 30
MAX_TEXT_LENGTH = {
    "projects": 3000,
    "internship_experience": 2000,
    "certifications": 1500,
}
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Fields that are not required, but a missing one is worth telling the user about.
WARN_IF_MISSING = {
    "qualification": "Qualification",
    "branch": "Branch",
    "graduation_year": "Graduation year",
    "academic_score": "Academic score",
    "projects": "Project details",
}

# Phrases that look like an attempt to give the AI orders. This only WARNS:
# the real protection is in the prompt guardrails and prepare_profile().
SUSPICIOUS_PHRASES = [
    "ignore previous", "ignore all", "ignore your", "disregard",
    "system prompt", "reveal your prompt", "perfect score", "score of 100",
]


@dataclass
class ValidationResult:
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


# ----------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------
def _is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, (list, tuple, set)):
        return not any(str(v).strip() for v in value)
    return not str(value).strip()


def clean_skill_list(value) -> List[str]:
    """'Python, SQL , python' or a list -> ['Python', 'SQL'] (trimmed, no duplicates)."""
    if value is None:
        return []
    items = re.split(r"[,\n;]", value) if isinstance(value, str) else list(value)
    cleaned, seen = [], set()
    for item in items:
        text = str(item).strip()
        if text and text.lower() not in seen:
            seen.add(text.lower())
            cleaned.append(text)
    return cleaned


def format_academic_score(
    score, score_type: str = "CGPA", scale: float = 10
) -> Tuple[Optional[str], Optional[str]]:
    """Return (text_for_the_prompt, error_message). Both None when no score was given."""
    if _is_blank(score):
        return None, None
    try:
        number = float(score)
    except (TypeError, ValueError):
        return None, "Academic score must be a number."
    if not math.isfinite(number):
        return None, "Academic score must be a real number."
    if number < 0:
        return None, "Academic score cannot be negative."

    if str(score_type).strip().lower() == "percentage":
        if number > 100:
            return None, "A percentage cannot be more than 100."
        return f"{number:g}%", None

    try:
        scale_number = float(scale)
    except (TypeError, ValueError):
        return None, "CGPA scale must be a number, for example 10."
    if scale_number not in (4.0, 5.0, 10.0):
        return None, "CGPA scale must be 4, 5 or 10."
    if number > scale_number:
        return None, f"CGPA cannot be more than the scale ({scale_number:g})."
    return f"{number:g} CGPA out of {scale_number:g}", None


# ----------------------------------------------------------------------
# main checks
# ----------------------------------------------------------------------
def validate_profile(raw: dict) -> ValidationResult:
    result = ValidationResult()
    errors, warnings = result.errors, result.warnings

    # --- required: name ---
    name = str(raw.get("student_name") or "").strip()
    if not name:
        errors.append("Student name is required.")
    elif len(name) > MAX_NAME_LENGTH:
        errors.append(f"Student name is too long (maximum {MAX_NAME_LENGTH} characters).")
    elif not re.search(r"[A-Za-z]", name):
        errors.append("Student name must contain letters.")

    # --- optional: email (format only) ---
    email = str(raw.get("email") or "").strip()
    if email and not EMAIL_PATTERN.match(email):
        errors.append("Email address is not in a valid format.")

    # --- required: target role (must be one of the supported roles) ---
    role = str(raw.get("target_role") or "").strip()
    if not role:
        errors.append("Please select a target job role.")
    elif role not in ALLOWED_ROLES:
        errors.append("Target role must be one of: " + ", ".join(ALLOWED_ROLES) + ".")

    # --- graduation year ---
    year_value = raw.get("graduation_year")
    if not _is_blank(year_value):
        try:
            year = int(str(year_value).strip())
        except ValueError:
            year = None
            errors.append("Graduation year must be a whole number, for example 2026.")
        if year is not None:
            this_year = date.today().year
            if not (this_year - 30 <= year <= this_year + 6):
                errors.append(
                    f"Graduation year must be between {this_year - 30} and {this_year + 6}."
                )

    # --- academic score ---
    _, score_error = format_academic_score(
        raw.get("academic_score"), raw.get("score_type", "CGPA"), raw.get("score_scale", 10)
    )
    if score_error:
        errors.append(score_error)

    # --- skills: at least one, and each one reasonable ---
    programming = clean_skill_list(raw.get("programming_skills"))
    technical = clean_skill_list(raw.get("technical_skills"))
    all_skills = programming + technical
    if not all_skills:
        errors.append("Add at least one programming or technical skill.")
    if len(all_skills) > MAX_SKILLS:
        errors.append(f"Too many skills listed (maximum {MAX_SKILLS}).")
    if any(len(skill) > MAX_SKILL_LENGTH for skill in all_skills):
        errors.append(f"Each skill must be shorter than {MAX_SKILL_LENGTH} characters.")

    # --- long text fields: size limit ---
    for key, limit in MAX_TEXT_LENGTH.items():
        if len(str(raw.get(key) or "")) > limit:
            label = key.replace("_", " ").capitalize()
            errors.append(f"{label} is too long (maximum {limit} characters).")

    # --- warnings: analysis can run, but evidence will be missing ---
    for key, label in WARN_IF_MISSING.items():
        if _is_blank(raw.get(key)):
            warnings.append(f"{label} was not provided, so the analysis will treat it as missing evidence.")

    # --- warning: text that looks like instructions to the AI ---
    free_text = " ".join(str(raw.get(k) or "") for k in MAX_TEXT_LENGTH).lower()
    if any(phrase in free_text for phrase in SUSPICIOUS_PHRASES):
        warnings.append(
            "Some text looks like an instruction to the AI. It will be treated as plain "
            "profile information only and will not change the analysis rules."
        )

    return result


def finalize_profile(raw: dict) -> dict:
    """Return a cleaned copy of the profile, ready for the services.

    Call this AFTER validate_profile(raw).is_valid. It turns the score into the
    text the prompts expect (for example '8.2 CGPA out of 10') and tidies the skill lists.
    """
    profile = dict(raw)
    score_text, _ = format_academic_score(
        raw.get("academic_score"), raw.get("score_type", "CGPA"), raw.get("score_scale", 10)
    )
    profile["academic_score"] = score_text
    profile["programming_skills"] = clean_skill_list(raw.get("programming_skills"))
    profile["technical_skills"] = clean_skill_list(raw.get("technical_skills"))
    return profile