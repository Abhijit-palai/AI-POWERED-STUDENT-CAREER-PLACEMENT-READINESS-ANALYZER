"""
setup_project.py
----------------
Creates ONLY the folders for the
AI-Powered Student Career & Placement Readiness Analyzer.
(No files are created. You will add the files yourself.)

How to run (from the folder where you want the project):
    python setup_project.py

Safe to run twice: existing folders are left as they are.
"""

from pathlib import Path

PROJECT_NAME = "student-career-analyzer"

FOLDERS = [
    "config",     # settings (API key, model name, temperature)
    "models",     # chat model setup
    "prompts",    # prompt templates
    "parsers",    # Pydantic schemas + output parsers
    "services",   # analysis logic
    "utils",      # validators and helpers
]


def main() -> None:
    base_dir = Path.cwd() / PROJECT_NAME
    base_dir.mkdir(exist_ok=True)
    print(f"created/found: {PROJECT_NAME}/")

    for folder in FOLDERS:
        (base_dir / folder).mkdir(parents=True, exist_ok=True)
        print(f"created/found: {PROJECT_NAME}/{folder}/")

    print(f"\nDone! Folders are ready at: {base_dir}")


if __name__ == "__main__":
    main()