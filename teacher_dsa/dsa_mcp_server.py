import requests

from mcp.server.fastmcp import FastMCP
from datetime import datetime, timezone

from teacher_dsa.database.manager import DBManager
from teacher_dsa.database.codewars_repository import (
    get_or_create_pattern,
    update_pattern_details,
    update_pattern_score,
    create_kata,
    add_attempt_to_kata,
    log_mistake,
    fetch_pattern,
    fetch_kata,
    fetch_all_patterns,
    fetch_kata_attempts,
)

# -------------------------------------------------------------------------
# MCP Server Initialization
# -------------------------------------------------------------------------

mcp = FastMCP("dsa_brain")


def now():
    return datetime.now(timezone.utc).isoformat()


# Create a single shared DBManager instance
db = DBManager()
db.create_db()


@mcp.tool()
def fetch_html(url: str):
    """
    Fetch the raw HTML content of a given URL using the requests module.

    Intended for extracting kata metadata from Codewars pages.

    Returns:
        - HTML string on success
        - Error message on failure
    """
    try:
        response = requests.get(url, timeout=10)

        if response.status_code != 200:
            return f"Error: Received status code {response.status_code} from {url}"

        return response.text

    except requests.exceptions.Timeout:
        return f"Error: Request to {url} timed out."

    except requests.exceptions.RequestException as e:
        return f"Request error: {e}"


# -------------------------------------------------------------------------
# PATTERN OPERATIONS
# -------------------------------------------------------------------------


@mcp.tool()
def add_pattern(name: str, description: str = "", template: str = "") -> str:
    """
    Adds a new pattern or retrieves an existing one.
    """
    pattern = get_or_create_pattern(
        session=db.session,
        name=name,
        description=description,
        template=template,
    )
    db.session.commit()
    return f"Pattern '{pattern.name}' stored successfully."


@mcp.tool()
def update_pattern_proficiency(name: str, delta: float):
    """
    Adjust proficiency score of a pattern by delta.
    Example: +1 for good performance, -1 for incorrect pattern usage.
    """
    new_score = update_pattern_score(
        session=db.session,
        pattern_name=name,
        delta=delta,
    )
    db.session.commit()

    if new_score is None:
        return f"Pattern '{name}' not found."

    return {
        "pattern": name,
        "new_proficiency": new_score,
    }


@mcp.tool()
def get_pattern(name: str):
    """
    Retrieve full pattern info.
    """
    pattern = fetch_pattern(db.session, name)
    if pattern is None:
        return f"Pattern '{name}' not found."

    return {
        "name": pattern.name,
        "description": pattern.description,
        "template": pattern.template,
        "proficiency": pattern.proficiency,
        "example_katas": pattern.example_katas,
    }


@mcp.tool()
def list_patterns():
    """
    Returns all patterns with proficiency and example links.
    """
    patterns = fetch_all_patterns(db.session)
    return {
        p.name: {
            "proficiency": p.proficiency,
            "examples": p.example_katas,
        }
        for p in patterns
    }


# -------------------------------------------------------------------------
# KATA OPERATIONS
# -------------------------------------------------------------------------


@mcp.tool()
def add_kata(
    name: str,
    url: str,
    difficulty: str,
    primary_pattern: str,
    category: list,
):
    """
    Create/update a Kata record with metadata from the LLM.
    """
    kata = create_kata(
        session=db.session,
        name=name,
        url=url,
        difficulty=difficulty,
        primary_pattern=primary_pattern,
        category=category,
    )
    db.session.commit()
    return f"Kata '{kata.name}' stored successfully."


@mcp.tool()
def get_kata(name: str):
    """
    Retrieve metadata for a specific kata.
    """
    kata = fetch_kata(db.session, name)
    if kata is None:
        return f"Kata '{name}' not found."

    return {
        "name": kata.name,
        "url": kata.url,
        "difficulty": kata.difficulty,
        "category": kata.category,
        "primary_pattern": kata.primary_pattern,
        "status": kata.status,
    }


@mcp.tool()
def get_kata_attempts(name: str):
    """
    Returns all recorded attempts for a kata.
    """
    attempts = fetch_kata_attempts(db.session, name)
    if attempts is None:
        return f"Kata '{name}' not found."

    return [
        {
            "timestamp": a.timestamp.isoformat(),
            "code": a.code,
            "reasoning": a.reasoning,
            "mistakes": a.mistakes,
            "feedback": a.llm_feedback,
        }
        for a in attempts
    ]


# -------------------------------------------------------------------------
# ATTEMPTS
# -------------------------------------------------------------------------


@mcp.tool()
def add_attempt(
    kata_name: str,
    code: str,
    reasoning: str,
    mistakes: list,
    llm_feedback: str,
):
    """
    Add a new attempt for a given kata.
    """
    timestamp = now()

    try:
        attempt = add_attempt_to_kata(
            session=db.session,
            kata_name=kata_name,
            code=code,
            reasoning=reasoning,
            mistakes=mistakes,
            llm_feedback=llm_feedback,
            timestamp=timestamp,
        )
        db.session.commit()

        return f"Attempt added to kata '{kata_name}' at {timestamp}"

    except Exception as e:
        db.session.rollback()
        return f"Error: {e}"


@mcp.tool()
def update_pattern(
    name: str,
    description: str = None,
    template: str = None,
    example_kata: str = None,
):
    """
    Update fields of an existing pattern using the domain helper.

    This MCP tool is just a thin interface:
    actual logic lives in dsa_repository.update_pattern_details().
    """

    pattern = update_pattern_details(
        session=db.session,
        name=name,
        description=description,
        template=template,
        example_kata=example_kata,
    )

    if pattern is None:
        return {
            "status": "error",
            "message": f"Pattern '{name}' does not exist.",
        }

    db.session.commit()

    return {
        "status": "success",
        "message": f"Pattern '{name}' updated.",
        "updated": {
            "description_updated": description is not None,
            "template_updated": template is not None,
            "example_kata_added": example_kata is not None,
        },
    }


# -------------------------------------------------------------------------
# MISTAKES
# -------------------------------------------------------------------------


@mcp.tool()
def log_dsa_mistake(name: str, description: str, related_patterns: list):
    """
    Log a conceptual mistake (if repeated, increments counter).
    """
    mist = log_mistake(
        session=db.session,
        name=name,
        description=description,
        related_patterns=related_patterns,
    )
    db.session.commit()

    return {
        "name": mist.name,
        "times": mist.times,
        "related_patterns": mist.related_patterns,
    }


# -------------------------------------------------------------------------
# MAIN SERVER LOOP
# -------------------------------------------------------------------------


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
