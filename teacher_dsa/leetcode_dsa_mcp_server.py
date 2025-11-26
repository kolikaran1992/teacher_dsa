import requests

from mcp.server.fastmcp import FastMCP
from datetime import datetime, timezone

from teacher_dsa.database.manager import DBManager
from teacher_dsa.database.leetcode_repository import (
    get_or_create_pattern,
    update_pattern_details,
    # Removed: update_pattern_score,
    create_problem,
    add_submission_to_problem,
    # Removed: log_mistake,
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
def instructions():
    """
    This is a placeholder mcp tool and must never be called, it just
    contains instructions to guide the behaviour of llm

    # 📘 LeetCode MCP Server – LLM Instruction Context (Refactored)

    The LeetCode MCP server logs the user's progress on DSA problems. You, the LLM, are responsible for tracking problems, patterns, and attempts—**without providing full solutions**.

    ## 🎯 Overall Goal

    For each problem and submission, you must: analyze the attempt, determine the outcome (`is_correct`), provide conceptual guidance, and **always update the database using MCP tools in the correct sequence.**

    ---

    ## 🧨 Hard Trigger Rules (No Exceptions)

    ### 🔹 Trigger 1: User provides a LeetCode URL

    This means: *"Ensure this problem and its primary pattern are registered in the DB."*

    1.  **Check for existence:** First, check if the problem is already logged.
    2.  If the problem is **new**:
        * Infer the problem's **name, URL, difficulty, primary pattern,** and **category**.
        * Call `add_problem` **exactly once per unique problem**. (The underlying repository logic will create the `Problem` and ensure the `Pattern` exists simultaneously.)

    ### 🔹 Trigger 2: User submits code + reasoning for a problem

    This means: *"Log an attempt (submission) for this problem."*

    For **every** such submission, you **must**:

    1.  Analyze the code and reasoning.
    2.  Determine the simple outcome: **`is_correct`** (True or False).
    3.  Call the MCP tool in the sequence defined below.
    4.  Only after the tool call finishes, send your normal feedback message.

    ---

    ## 🔄 Workflow for Each Submission

    When the user submits an attempt (code + reasoning):

    1.  **Determine Outcome:** Set the boolean flag `is_correct` based on the attempt's success/failure.
    2.  **Log Submission:** Call `add_submission` with the following simplified signature:
        * `problem_name: str`
        * `code: str`
        * `reasoning: str`
        * `is_correct: bool`

    ### 🚦 CRITICAL RULE: Sequential Tool Execution

    The correct, simplified sequence of calls is:

    1️⃣ (If problem is new) `add_problem`
    2️⃣ `add_submission`

    **Only after the final tool call** (`add_submission`) may you send a normal assistant message.

    ---
    """
    pass


@mcp.tool()
def fetch_html(title_slug: str):
    """
    Fetch LeetCode problem HTML using the official GraphQL API.

    Input: title_slug (e.g., 'two-sum', '3sum')
    Returns:
        - problem HTML content on success
        - error string on failure
    """

    url = "https://leetcode.com/graphql"

    query = """
    query getQuestion($titleSlug: String!) {
      question(titleSlug: $titleSlug) {
        questionId
        title
        content
        difficulty
        topicTags {
          name
          slug
        }
      }
    }
    """

    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0",
        "Referer": f"https://leetcode.com/problems/{title_slug}/",
    }

    payload = {"query": query, "variables": {"titleSlug": title_slug}}

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=10)

        if r.status_code != 200:
            return f"Error: GraphQL returned status {r.status_code}"

        data = r.json()

        if "errors" in data:
            return f"GraphQL errors: {data['errors']}"

        question = data.get("data", {}).get("question")
        if not question:
            return "Error: Question not found"

        return question["content"]

    except requests.exceptions.Timeout:
        return "Error: GraphQL request timed out."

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


# Removed: update_pattern_proficiency tool


@mcp.tool()
def get_pattern(name: str):
    """Retrieve a pattern's full details (now without proficiency/examples)."""
    pattern = fetch_pattern(db.session, name)
    if pattern is None:
        return f"Pattern '{name}' not found."

    return {
        "name": pattern.name,
        "description": pattern.description,
        "template": pattern.template,
        # Removed proficiency and example_problems
    }


@mcp.tool()
def list_patterns():
    """Return a map of all patterns to basic metadata (now without proficiency/examples)."""
    patterns = fetch_all_patterns(db.session)
    # Updated return structure to remove proficiency and examples
    return {p.name: {"description": p.description} for p in patterns}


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
    # Implementation logic is correct, as create_problem now handles pattern existence internally.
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
    """Return all recorded submissions for a problem (now using `is_correct` field)."""
    submissions = fetch_problem_submissions(db.session, name)
    if submissions is None:
        return f"Problem '{name}' not found."

    return [
        {
            "timestamp": s.timestamp.isoformat(),
            "code": s.code,
            "reasoning": s.reasoning,
            "is_correct": s.is_correct,  # Updated field name
            # Removed mistakes and feedback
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
    is_correct: bool,  # Updated signature
):
    """Record a new submission for a given problem with a success flag."""
    timestamp = now()

    try:
        submission = add_submission_to_problem(
            session=db.session,
            problem_name=problem_name,
            code=code,
            reasoning=reasoning,
            is_correct=is_correct,  # Updated argument
            timestamp=timestamp,
        )
        db.session.commit()
        return f"Submission added to problem '{problem_name}' at {timestamp}. Correct: {is_correct}."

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
    # Removed: example_problem: str = None,
):
    """Update fields of an existing pattern. example_problem field removed."""
    pattern = update_pattern_details(
        session=db.session,
        name=name,
        description=description,
        template=template,
        # Removed: example_problem=example_problem,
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
            # Removed: "example_problem_added": example_problem is not None,
        },
    }


# Removed: log_dsa_mistake tool


# -------------------------------------------------------------------------
# MAIN SERVER LOOP
# -------------------------------------------------------------------------


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
