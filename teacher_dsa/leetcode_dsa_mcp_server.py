import requests

from mcp.server.fastmcp import FastMCP
from datetime import datetime, timezone

from teacher_dsa.database.manager import DBManager
from teacher_dsa.database.leetcode_repository import (
    get_or_create_pattern,
    update_pattern_details,
    update_pattern_score,
    create_problem,
    add_submission_to_problem,
    log_mistake,
    fetch_pattern,
    fetch_problem,
    fetch_all_patterns,
    fetch_problem_submissions,
)

# -------------------------------------------------------------------------
# MCP Server Initialization
# -------------------------------------------------------------------------

# Use a distinct brain name for the LeetCode assistant
mcp = FastMCP("leetcode_dsa_brain")


def now():
    return datetime.now(timezone.utc).isoformat()


# Create a single shared DBManager instance
db = DBManager()
db.create_db()


@mcp.tool()
def fetch_html(url: str):
    """
    Fetch raw HTML for a given URL (used to scrape LeetCode problem metadata).

    Returns HTML text on success or an error message string on failure.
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
# PATTERN TOOLS
# -------------------------------------------------------------------------


@mcp.tool()
def add_pattern(name: str, description: str = "", template: str = "") -> str:
    """Create or return an existing pattern (LeetCode-specific)."""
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
    """Adjust a pattern's proficiency score by `delta`."""
    new_score = update_pattern_score(
        session=db.session,
        pattern_name=name,
        delta=delta,
    )
    db.session.commit()

    if new_score is None:
        return f"Pattern '{name}' not found."

    return {"pattern": name, "new_proficiency": new_score}


@mcp.tool()
def get_pattern(name: str):
    """Retrieve a pattern's full details."""
    pattern = fetch_pattern(db.session, name)
    if pattern is None:
        return f"Pattern '{name}' not found."

    return {
        "name": pattern.name,
        "description": pattern.description,
        "template": pattern.template,
        "proficiency": pattern.proficiency,
        "example_problems": pattern.example_problems,
    }


@mcp.tool()
def list_patterns():
    """Return a map of all patterns to basic metadata."""
    patterns = fetch_all_patterns(db.session)
    return {
        p.name: {"proficiency": p.proficiency, "examples": p.example_problems}
        for p in patterns
    }


# -------------------------------------------------------------------------
# PROBLEM / SUBMISSION TOOLS
# -------------------------------------------------------------------------


@mcp.tool()
def add_problem(
    name: str,
    url: str,
    difficulty: str,
    primary_pattern: str,
    category: list,
):
    """Create or update a LeetCode Problem record."""
    problem = create_problem(
        session=db.session,
        name=name,
        url=url,
        difficulty=difficulty,
        primary_pattern=primary_pattern,
        category=category,
    )
    db.session.commit()
    return f"Problem '{problem.name}' stored successfully."


@mcp.tool()
def get_problem(name: str):
    """Retrieve metadata for a specific LeetCode problem."""
    problem = fetch_problem(db.session, name)
    if problem is None:
        return f"Problem '{name}' not found."

    return {
        "name": problem.name,
        "url": problem.url,
        "difficulty": problem.difficulty,
        "category": problem.category,
        "primary_pattern": problem.primary_pattern,
        "status": problem.status,
    }


@mcp.tool()
def get_problem_submissions(name: str):
    """Return all recorded submissions for a problem."""
    submissions = fetch_problem_submissions(db.session, name)
    if submissions is None:
        return f"Problem '{name}' not found."

    return [
        {
            "timestamp": s.timestamp.isoformat(),
            "code": s.code,
            "reasoning": s.reasoning,
            "mistakes": s.mistakes,
            "feedback": s.llm_feedback,
        }
        for s in submissions
    ]


# -------------------------------------------------------------------------
# ADD SUBMISSION
# -------------------------------------------------------------------------


@mcp.tool()
def add_submission(
    problem_name: str,
    code: str,
    reasoning: str,
    mistakes: list,
    llm_feedback: str,
):
    """Record a new submission for a given problem."""
    timestamp = now()

    try:
        submission = add_submission_to_problem(
            session=db.session,
            problem_name=problem_name,
            code=code,
            reasoning=reasoning,
            mistakes=mistakes,
            llm_feedback=llm_feedback,
            timestamp=timestamp,
        )
        db.session.commit()
        return f"Submission added to problem '{problem_name}' at {timestamp}"

    except Exception as e:
        db.session.rollback()
        return f"Error: {e}"


# -------------------------------------------------------------------------
# PATTERN UPDATE (DETAILS)
# -------------------------------------------------------------------------


@mcp.tool()
def update_pattern(
    name: str,
    description: str = None,
    template: str = None,
    example_problem: str = None,
):
    """Update fields of an existing pattern."""
    pattern = update_pattern_details(
        session=db.session,
        name=name,
        description=description,
        template=template,
        example_problem=example_problem,
    )

    if pattern is None:
        return {"status": "error", "message": f"Pattern '{name}' does not exist."}

    db.session.commit()

    return {
        "status": "success",
        "message": f"Pattern '{name}' updated.",
        "updated": {
            "description_updated": description is not None,
            "template_updated": template is not None,
            "example_problem_added": example_problem is not None,
        },
    }


# -------------------------------------------------------------------------
# MISTAKES
# -------------------------------------------------------------------------


@mcp.tool()
def log_dsa_mistake(name: str, description: str, related_patterns: list):
    """Log a conceptual mistake (increments times if existing)."""
    mist = log_mistake(
        session=db.session,
        name=name,
        description=description,
        related_patterns=related_patterns,
    )
    db.session.commit()

    return {"name": mist.name, "times": mist.times, "related_patterns": mist.related_patterns}


# -------------------------------------------------------------------------
# MAIN SERVER LOOP
# -------------------------------------------------------------------------


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
